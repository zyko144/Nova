"""Reliability (batch C).

23 Crash recovery: a marker file shows an unclean exit; the next start
   offers to restore the previous tabs one by one.
24 Local error log (Python exceptions, Qt critical messages, tab crashes),
   viewable and clearable from Paramètres > À propos. Never sent anywhere.
25 Pages that refuse the classic engine ("navigateur non pris en charge") get
   an offer to open in the compatible engine.
26 Unfinished downloads are remembered and can be relaunched after a restart.
"""
import sys,time,traceback
from pathlib import Path
from PySide6.QtCore import QUrl,QTimer,qInstallMessageHandler,QtMsgType
from PySide6.QtWidgets import QCheckBox,QPlainTextEdit,QPushButton,QHBoxLayout,QApplication

LOG_LIMIT=512*1024
_log_path=None

UNSUPPORTED_JS=r'''(() => {
  const text=((document.title||'')+' '+((document.body&&document.getElementsByTagName('*').length<1500&&document.body.innerText)||'').slice(0,6000)).toLowerCase();
  const signs=['browser is not supported','browser not supported','unsupported browser','navigateur n’est pas pris en charge',"navigateur n'est pas pris en charge",'navigateur non pris en charge','navigateur non compatible','update your browser','mettez à jour votre navigateur','this browser or app may not be secure','ce navigateur ou cette application ne sont peut-être pas sécurisés'];
  // MediaError 4: a video format this engine cannot decode (H.264/AAC, DRM).
  return signs.some(s=>text.includes(s))||[...document.querySelectorAll('video')].some(v=>v.error&&v.error.code===4);
})()'''


def log_error(message):
    if _log_path is None:return
    try:
        if _log_path.exists() and _log_path.stat().st_size>LOG_LIMIT:
            data=_log_path.read_bytes()[-LOG_LIMIT//2:];_log_path.write_bytes(data)
        with _log_path.open('a',encoding='utf-8') as handle:
            handle.write(time.strftime('%Y-%m-%d %H:%M:%S')+'  '+str(message).rstrip()+'\n')
    except OSError:pass

def install_error_log(root):
    """Hook Python and Qt errors into <root>/logs/errors.log (once per process)."""
    global _log_path
    if _log_path is not None:return _log_path
    folder=Path(root)/'logs'
    try:folder.mkdir(parents=True,exist_ok=True)
    except OSError:return None
    _log_path=folder/'errors.log'
    previous=sys.excepthook
    def hook(kind,value,tb):
        log_error('Erreur Python : '+''.join(traceback.format_exception(kind,value,tb))[-4000:])
        previous(kind,value,tb)
    sys.excepthook=hook
    def qt_handler(mode,context,message):
        if mode in (QtMsgType.QtCriticalMsg,QtMsgType.QtFatalMsg):log_error('Qt : '+message)
        elif mode==QtMsgType.QtWarningMsg and ('crash' in message.lower() or 'failed' in message.lower()):log_error('Qt (avertissement) : '+message[:400])
    if '--smoke-test' not in sys.argv:qInstallMessageHandler(qt_handler)
    return _log_path


class Reliability:
    def init_reliability(self):
        if self.private:return
        install_error_log(self.root)
        self._crash_marker=self.root/'running.flag'
        self.crashed_last_time=self._crash_marker.exists()
        try:self._crash_marker.write_text(str(time.time()),encoding='utf-8')
        except OSError:pass
        self._unsupported_offered=set()

    def clean_exit(self):
        marker=getattr(self,'_crash_marker',None)
        if marker is not None:
            try:marker.unlink(missing_ok=True)
            except OSError:pass

    # ---- 23 ----
    def offer_crash_restore(self):
        tabs=self.previous_session.get('tabs',[])
        if not tabs:return False
        log_error('Fermeture inattendue détectée au démarrage')
        self.updater.notify('Nova s’est fermé de façon inattendue',str(len(tabs))+' onglet(s) de la dernière session peuvent être restaurés.',self.choose_tabs_to_restore,action_text='Choisir les onglets',symbol='reload')
        return True

    def choose_tabs_to_restore(self):
        from ui import NovaDialog
        from import_data import safe_url
        tabs=[t for t in self.previous_session.get('tabs',[])[:100] if safe_url(t.get('url',''))]
        dialog=NovaDialog(self,'Restaurer les onglets','Décochez ceux que vous ne voulez pas rouvrir.',symbol='reload')
        boxes=[]
        for entry in tabs[:30]:
            box=QCheckBox((entry.get('title') or entry['url'])[:70]);box.setChecked(True);box.setToolTip(entry['url']);dialog.body.addWidget(box);boxes.append((box,entry))
        dialog.buttons('Restaurer','Annuler')
        if dialog.exec()!=NovaDialog.DialogCode.Accepted:return
        chosen=[entry for box,entry in boxes if box.isChecked()]
        saved=self.previous_session
        self.previous_session=dict(saved,tabs=chosen,selected=0)
        try:self.restore_session()
        finally:self.previous_session=saved

    def tab_crashed(self,view,status=None,code=None):
        log_error(f'Onglet interrompu ({getattr(status,"name",status)}, code {code}) : {view.url().toString()[:200] if hasattr(view,"url") else ""}')
        if getattr(view,'_closing',False):return
        self.updater.notify('Onglet interrompu','La page a cessé de répondre. Vos autres onglets ne sont pas touchés.',lambda v=view:v.reload(),action_text='Recharger',symbol='reload')

    # ---- 24 ----
    def show_error_log(self):
        from ui import NovaDialog
        dialog=NovaDialog(self,'Journal d’erreurs','Gardé uniquement sur cet ordinateur. Utile pour signaler un problème.',symbol='info')
        view=QPlainTextEdit();view.setReadOnly(True);view.setMinimumSize(620,320)
        try:text=_log_path.read_text(encoding='utf-8')[-60000:] if _log_path and _log_path.exists() else ''
        except OSError:text=''
        view.setPlainText(text or 'Aucune erreur enregistrée.');dialog.body.addWidget(view)
        row=QHBoxLayout();copy=QPushButton('Copier');copy.clicked.connect(lambda:QApplication.clipboard().setText(view.toPlainText()))
        clear=QPushButton('Effacer');clear.clicked.connect(lambda:(self.clear_error_log(),view.setPlainText('Aucune erreur enregistrée.')))
        close=QPushButton('Fermer');close.setObjectName('primary');close.clicked.connect(dialog.accept)
        row.addWidget(copy);row.addWidget(clear);row.addStretch();row.addWidget(close);dialog.body.addLayout(row);dialog.exec()

    def clear_error_log(self):
        try:
            if _log_path:_log_path.write_text('',encoding='utf-8')
        except OSError:pass

    # ---- 25 ----
    def check_unsupported(self,view):
        if self.private or not hasattr(view,'page'):return
        url=view.url()
        if url.scheme()!='https' or url.host() in self._unsupported_offered:return
        def result(found):
            try:
                if found is True and view is self.current() and url.host() not in self._unsupported_offered:
                    self._unsupported_offered.add(url.host())
                    log_error('Page refusant le moteur classique : '+url.host())
                    self.updater.notify('Ce site refuse le moteur classique',url.host()+' a une vidéo ou une page que ce moteur ne sait pas afficher.',lambda:self.open_media(QUrl(url)),action_text='Ouvrir dans le moteur compatible',symbol='extensions')
            except RuntimeError:pass
        try:view.page().runJavaScript(UNSUPPORTED_JS,0,result)
        except (RuntimeError,TypeError):pass

    # ---- 26 ----
    def remember_download(self,item,path):
        if self.private:return
        url=item.url().toString()
        if not url.startswith(('http://','https://')):return
        pending=self.data.setdefault('pending_downloads',[])
        pending[:]=[p for p in pending if p.get('path')!=path][-19:]+[{'url':url,'path':path}]
        self.schedule_save()
        def changed(state):
            name=getattr(state,'name',str(state))
            if name in ('DownloadCompleted','DownloadCancelled'):
                self.data['pending_downloads']=[p for p in self.data.get('pending_downloads',[]) if p.get('path')!=path];self.schedule_save()
        item.stateChanged.connect(changed)

    def offer_pending_downloads(self):
        pending=[p for p in self.data.get('pending_downloads',[]) if p.get('url','').startswith(('http://','https://'))]
        if not pending:return
        names=', '.join(Path(p['path']).name for p in pending[:3])+('…' if len(pending)>3 else '')
        self.updater.notify('Téléchargements interrompus',names,self.relaunch_downloads,action_text='Relancer',symbol='download')

    def relaunch_downloads(self):
        pending=self.data.get('pending_downloads',[]);self.data['pending_downloads']=[];self.save()
        view=self.current()
        page=view.page() if hasattr(view,'page') else None
        if page is None:return
        self._auto_download_paths=getattr(self,'_auto_download_paths',{})
        for entry in pending:
            target=Path(entry['path'])
            if target.exists():target=target.with_name(target.stem+' (reprise)'+target.suffix)
            self._auto_download_paths[entry['url']]=str(target)
            page.download(QUrl(entry['url']),str(target))
