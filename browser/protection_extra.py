"""Privacy and security (batch D, points 31-40)."""
import json,re,secrets,string,time
from functools import lru_cache
from PySide6.QtCore import Qt,QUrl,QTimer
from PySide6.QtWidgets import QComboBox,QHBoxLayout,QLabel,QPushButton,QWidget
from PySide6.QtWebEngineCore import QWebEngineUrlRequestInterceptor,QWebEngineUrlRequestInfo

# Point 33: compact list of ad / tracking hosts blocked in the classic engine
# (the compatible engine keeps uBlock Origin Lite). Suffix match on hostnames.
BLOCKED_HOSTS=frozenset('''
doubleclick.net googlesyndication.com googleadservices.com adservice.google.com pagead2.googlesyndication.com
google-analytics.com analytics.google.com googletagservices.com adnxs.com adsrvr.org advertising.com amazon-adsystem.com
criteo.com criteo.net taboola.com outbrain.com scorecardresearch.com quantserve.com moatads.com rubiconproject.com
pubmatic.com openx.net casalemedia.com smartadserver.com teads.tv yieldmo.com sharethrough.com bidswitch.net
33across.com indexww.com media.net adform.net adition.com zemanta.com mgid.com revcontent.com propellerads.com
popads.net adcash.com exoclick.com hotjar.com hotjar.io mouseflow.com fullstory.com clarity.ms crazyegg.com
mixpanel.com segment.io amplitude.com newrelic.com nr-data.net bat.bing.com ads.linkedin.com px.ads.linkedin.com
ads.twitter.com static.ads-twitter.com analytics.twitter.com ads-api.tiktok.com analytics.tiktok.com ads.yahoo.com
adtechus.com serving-sys.com flashtalking.com 2mdn.net adsafeprotected.com doubleverify.com chartbeat.com
'''.split())

PASSWORD_JS='''(p=>{const e=document.activeElement;if(!e||e.tagName!=='INPUT'||e.type!=='password')return false;
const set=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set;
const fill=x=>{set.call(x,p);x.dispatchEvent(new Event('input',{bubbles:true}));x.dispatchEvent(new Event('change',{bubbles:true}));};
fill(e);const form=e.form||document;form.querySelectorAll('input[type=password]').forEach(x=>{if(x!==e&&!x.value)fill(x);});return true;})(%s)'''

PROXY_PATTERN=r'(http|https|socks4|socks5)://[A-Za-z0-9.\-]{1,253}:\d{1,5}'


@lru_cache(maxsize=4096)
def blocked_host(host):
    host=(host or '').lower()
    while host:
        if host in BLOCKED_HOSTS:return True
        if '.' not in host:return False
        host=host.split('.',1)[1]
    return False

def generate_password(length=20):
    alphabet=string.ascii_letters+string.digits+'-_.!?@#%+='
    while True:
        value=''.join(secrets.choice(alphabet) for _ in range(length))
        if any(c.islower() for c in value) and any(c.isupper() for c in value) and any(c.isdigit() for c in value) and any(not c.isalnum() for c in value):return value

def week_key(stamp=None):
    year,week,_=time.localtime(stamp).tm_year,int(time.strftime('%V',time.localtime(stamp))),0
    return f'{year}-S{week:02d}'


class AdInterceptor(QWebEngineUrlRequestInterceptor):
    def __init__(self,browser):
        super().__init__(browser);self.browser=browser
    def interceptRequest(self,info):
        try:
            prefs=self.browser.data['preferences']
            if not prefs.get('adblock',True):return
            if not blocked_host(info.requestUrl().host()):return
            # Never turn a page the user opens (ad result, partner link) into an error.
            if info.resourceType()==QWebEngineUrlRequestInfo.ResourceType.ResourceTypeMainFrame:return
            first=info.firstPartyUrl().host()
            if blocked_host(first):return
            if first and first.lower().removeprefix('www.') in self.browser.data.get('adblock_allow',[]):return
            info.block(True);self.browser.count_blocked(first)
        except (RuntimeError,AttributeError,KeyError):pass


class Protection:
    def init_protection(self):
        self.blocked_counts={}
        self.ad_interceptor=AdInterceptor(self);self.profile.setUrlRequestInterceptor(self.ad_interceptor)
        if not self.private:
            self.http_exceptions.update(self.data.get('http_exceptions',[]))
            QTimer.singleShot(20000,self.weekly_report)

    # ---- 33 / 39 ----
    def count_blocked(self,first_party):
        key=(first_party or '').lower();self.blocked_counts[key]=self.blocked_counts.get(key,0)+1
        if not self.private:
            stats=self.data.setdefault('privacy_stats',{});week=stats.setdefault(week_key(),{'blocked':0,'https':0})
            week['blocked']=week.get('blocked',0)+1
            if week['blocked']%25==0:self.schedule_save()
    def count_https_upgrade(self):
        if self.private:return
        stats=self.data.setdefault('privacy_stats',{});week=stats.setdefault(week_key(),{'blocked':0,'https':0})
        week['https']=week.get('https',0)+1
    def blocked_on(self,view):
        try:return self.blocked_counts.get(view.url().host().lower(),0)
        except (RuntimeError,AttributeError):return 0
    def weekly_report(self):
        stats=self.data.get('privacy_stats',{});current=week_key()
        previous=sorted(k for k in stats if k<current)
        for old in previous[:-8]:stats.pop(old,None)
        if not previous or self.data.get('privacy_report_shown')==previous[-1]:return
        last=stats[previous[-1]];self.data['privacy_report_shown']=previous[-1];self.schedule_save()
        if last.get('blocked',0) or last.get('https',0):
            self.updater.notify('Votre semaine avec Nova',f"{last.get('blocked',0)} pubs et traqueurs bloqués · {last.get('https',0)} pages passées en HTTPS.",symbol='shield')
    def toggle_site_adblock(self,view):
        host=view.url().host().lower().removeprefix('www.');allowed=self.data.setdefault('adblock_allow',[])
        if host in allowed:allowed.remove(host)
        else:allowed.append(host)
        self.save();view.reload()

    # ---- 31 ----
    def permissions_panel(self,view):
        from urllib.parse import urlsplit
        from ui import NovaDialog
        parsed=urlsplit(view.url().toString());origin=parsed.scheme+'://'+parsed.netloc
        d=NovaDialog(self,'Autorisations',parsed.hostname or 'Page Nova',symbol='shield');d.setMinimumWidth(460)
        choices=self.data.setdefault('site_permissions',{}).setdefault(origin,{})
        names=[('camera','Caméra'),('microphone','Microphone'),('camera_microphone','Caméra et microphone'),('location','Position'),('notifications','Notifications')]
        combos={}
        for key,label in names:
            row=QHBoxLayout();text=QLabel(label);text.setStyleSheet('font-size:14px');row.addWidget(text);row.addStretch()
            combo=QComboBox();combo.addItems(['Demander','Autoriser','Bloquer']);combo.setFixedWidth(150)
            value=choices.get(key);combo.setCurrentIndex(0 if value is None else 1 if value else 2);combos[key]=combo;row.addWidget(combo);d.body.addLayout(row)
        if not parsed.hostname:d.body.addWidget(QLabel('Les pages internes de Nova n’ont pas d’autorisations.'))
        blocked=self.blocked_on(view)
        info=QLabel(f'{blocked} pub(s) et traqueur(s) bloqué(s) sur cette page.' if self.data['preferences'].get('adblock',True) else 'Bloqueur désactivé.');info.setStyleSheet('font-size:12px');d.body.addWidget(info)
        host=(parsed.hostname or '').removeprefix('www.')
        if host:
            toggle=QPushButton('Réactiver le bloqueur sur ce site' if host in self.data.get('adblock_allow',[]) else 'Désactiver le bloqueur sur ce site')
            toggle.clicked.connect(lambda:(d.accept(),self.toggle_site_adblock(view)));d.body.addWidget(toggle)
        if d.buttons('Enregistrer','Annuler') and d.exec()==NovaDialog.DialogCode.Accepted:
            for key,combo in combos.items():
                index=combo.currentIndex()
                if index==0:choices.pop(key,None)
                else:choices[key]=index==1
            if not choices:self.data['site_permissions'].pop(origin,None)
            self.revoke_site(view);self.save()

    # ---- 34 / 35 / 36 ----
    def reused_passwords(self):
        if self.vault is None:return set()
        seen={};
        for record in self.vault.data.get('credentials',[]):seen[record.get('password')]=seen.get(record.get('password'),0)+1
        return {password for password,count in seen.items() if password and count>1}
    def suggest_password(self,view):
        value=generate_password()
        def done(ok):
            if ok:self.updater.notify('Mot de passe fort inséré','20 caractères aléatoires. Nova proposera de l’enregistrer à l’envoi du formulaire.',symbol='key')
            else:self.updater.notify('Aucun champ de mot de passe','Cliquez d’abord dans le champ « mot de passe » de la page.',symbol='key')
        try:view.page().runJavaScript(PASSWORD_JS%json.dumps(value),0,done)
        except (RuntimeError,TypeError):pass
    def vault_unlock_seconds(self):
        return int(self.data['preferences'].get('vault_lock_minutes',2))*60

    # ---- 37 ----
    def https_target(self,url):
        from security import upgrade_http
        if not self.data['preferences'].get('https_only',True):return url
        target=upgrade_http(url,self.http_exceptions)
        if target!=url:self.count_https_upgrade()
        return target
    def secure_url(self,url):
        """HTTPS version of a QUrl; everything except the scheme is untouched."""
        url=QUrl(url)
        if url.scheme()=='http' and self.https_target(url.toString()).startswith('https://'):
            url.setScheme('https')
            if url.port()==80:url.setPort(-1)
        return url
    def offer_http_fallback(self,view,url):
        target=QUrl(url)
        if self.private or target.scheme()!='https' or not target.host() or target.host() in self.http_exceptions:return False
        if target.host() not in getattr(view.page(),'_upgraded_hosts',set()):return False
        def allow():
            self.http_exceptions.add(target.host());self.data['http_exceptions']=sorted(self.http_exceptions)[-200:];self.save()
            plain=QUrl(url);plain.setScheme('http');view.setUrl(plain)
        self.updater.notify('Ce site ne propose pas HTTPS',target.host()+' n’a pas répondu en connexion chiffrée.',allow,action_text='Continuer en HTTP (non chiffré)',symbol='info')
        return True

    def http_failure(self,view,url):
        self.offer_http_fallback(view,url)

    # ---- 40 ----
    def profile_color(self):
        return self.data.get('profile_colors',{}).get(self.data.get('active','default'),'')
    def set_profile_color(self,color):
        self.data.setdefault('profile_colors',{})[self.data.get('active','default')]=color;self.save();self.show_profile_color()
    def show_profile_color(self):
        dot=getattr(self,'profile_dot',None)
        if dot is None:return
        color=self.profile_color() if not self.private else ''
        dot.setVisible(bool(color));dot.setStyleSheet(f'background:{color};border-radius:4px' if color else '')
        dot.setToolTip('Profil : '+self.data.get('profiles',{}).get(self.data.get('active','default'),''))
