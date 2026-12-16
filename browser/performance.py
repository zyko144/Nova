"""Light footprint by default, and an optional "Mode optimisé".

- Inactive background tabs are frozen, then discarded (unloaded) after a delay;
  they reload when you come back. Tabs playing audio, sharing camera/micro,
  in Yoru, floating, or not safe to freeze (Chromium's recommendedState) are
  left alone.
- Mode optimisé: no animations, faster sleep, smaller cache and, from the next
  start, fewer renderer processes.
"""
import os,sys,time
from pathlib import Path
from PySide6.QtCore import QTimer
from PySide6.QtWebEngineCore import QWebEnginePage
from PySide6.QtWebEngineWidgets import QWebEngineView

SLEEP_CHOICES=[(5,'5 minutes'),(15,'15 minutes'),(30,'30 minutes'),(60,'1 heure'),(0,'Jamais')]
State=QWebEnginePage.LifecycleState


def startup_flags():
    """Chromium flags read before Qt starts (from the saved settings)."""
    if '--smoke-test' in sys.argv:return
    try:
        import json
        base=Path(os.environ.get('LOCALAPPDATA',''))/'NovaBrowser'/'NovaBrowser'/'settings.json'
        prefs=json.loads(base.read_text(encoding='utf-8')).get('preferences',{})
    except (OSError,ValueError,TypeError,AttributeError):return
    flags=os.environ.get('QTWEBENGINE_CHROMIUM_FLAGS','').split()
    if prefs.get('optimized_mode'):
        flags+=['--renderer-process-limit=4','--disable-features=BackForwardCache']
    import re
    mode=prefs.get('proxy_mode','system');proxy=str(prefs.get('proxy',''))
    if mode=='none':flags.append('--no-proxy-server')
    elif mode=='tor':flags.append('--proxy-server=socks5://127.0.0.1:9050')
    elif mode=='manual' and re.fullmatch(r'(http|https|socks4|socks5)://[A-Za-z0-9.\-]{1,253}:\d{1,5}',proxy):flags.append('--proxy-server='+proxy)
    flags=[f for i,f in enumerate(flags) if f and f not in flags[:i]]
    if flags:os.environ['QTWEBENGINE_CHROMIUM_FLAGS']=' '.join(flags)


class Performance:
    def init_performance(self):
        self._sleep_timer=QTimer(self);self._sleep_timer.setInterval(30000);self._sleep_timer.timeout.connect(self.sleep_inactive_tabs);self._sleep_timer.start()
        self.apply_optimized_mode(self.data['preferences'].get('optimized_mode',False),initial=True)

    def optimized(self):
        return bool(self.data['preferences'].get('optimized_mode',False))

    def sleep_delays(self):
        """(freeze_after, discard_after) in seconds; None disables."""
        minutes=self.data['preferences'].get('tab_sleep_minutes',5)
        if self.optimized():minutes=min(minutes or 5,5)
        if not minutes:return None,None
        return max(60,minutes*60//3),minutes*60

    def can_sleep(self,view):
        if not isinstance(view,QWebEngineView) or view is self.current() or getattr(view,'_closing',False):return False
        if getattr(view,'_yoru_active',False) or getattr(view,'_floating',False) or getattr(view,'_capture_audio',False) or getattr(view,'_capture_video',False):return False
        if getattr(view,'_lazy_url',None) is not None:return False
        page=view.page()
        try:
            if page.isLoading() or page.recentlyAudible() or view.url().scheme() not in ('http','https'):return False
        except RuntimeError:return False
        return True

    def sleep_inactive_tabs(self):
        if getattr(self,'_private_locked',False):return
        freeze,discard=self.sleep_delays()
        if freeze is None:return
        now=time.monotonic()
        for index in range(self.tabs.count()):
            view=self.tabs.widget(index)
            if not self.can_sleep(view):continue
            idle=now-getattr(view,'_last_active',now)
            page=view.page();state=page.lifecycleState();safe=page.recommendedState()
            if idle>=discard and state!=State.Discarded and safe==State.Discarded and not getattr(view,'_pinned',False):
                page.setLifecycleState(State.Discarded);view._nova_slept=True
            elif idle>=freeze and state==State.Active and safe in (State.Frozen,State.Discarded):
                page.setLifecycleState(State.Frozen);view._nova_slept=True
        self.top_tabs.update()

    def mark_active(self,view):
        if view is not None:view._last_active=time.monotonic();view._nova_slept=False

    def apply_optimized_mode(self,enabled,initial=False):
        prefs=self.data['preferences']
        if enabled:
            if not initial and 'animations_before_opti' not in prefs:prefs['animations_before_opti']=prefs.get('animations',True)
            prefs['animations']=False
            self.profile.setHttpCacheMaximumSize(128*1024*1024)
        else:
            if not initial and 'animations_before_opti' in prefs:prefs['animations']=prefs.pop('animations_before_opti')
            self.profile.setHttpCacheMaximumSize(256*1024*1024)
        try:
            from glow import _motion_cache
            _motion_cache.clear()
        except ImportError:pass
        if not initial:
            self.save();self.preferenceChanged.emit('animations',prefs.get('animations',True));self.sleep_inactive_tabs()
