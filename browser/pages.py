import json
from datetime import datetime
from PySide6.QtCore import Qt,QUrl,QByteArray,Signal,QTimer,QObject,QSize,QRectF,QBuffer,QIODevice
from PySide6.QtGui import QPainter,QColor,QFont,QPixmap,QImageReader,QPainterPath
from PySide6.QtNetwork import QNetworkAccessManager,QNetworkRequest
from ui import ink
from PySide6.QtWidgets import (QWidget,QFrame,QLabel,QPushButton,QLineEdit,QVBoxLayout,QHBoxLayout,
    QGridLayout,QListWidget,QListWidgetItem,QStackedWidget,QScrollArea,QCheckBox,QComboBox)
from ui import generated_icon,ASSETS,NovaMessage
from version import VERSION
from google_flow import GoogleFlow

PAGE_STYLE='''QWidget#novaPage{background:#05060a;color:#eef1f6}QFrame#sidebar{background:#07080c;border-right:1px solid rgba(255,255,255,12)}QFrame#card{background:#0b0d13;border:1px solid rgba(255,255,255,14);border-radius:14px}QLabel{color:#a3abb9;background:transparent;font-size:13px}QLabel#pageTitle{font-size:26px;color:#f4f6fa;font-weight:700}QLabel#cardTitle{font-size:17px;color:#f4f6fa;font-weight:600}QLabel#brand{font-size:16px;color:#f4f6fa;font-weight:700}QListWidget{background:transparent;border:0;outline:0;color:#c3cad6;font-size:14px}QListWidget::item{padding:12px;margin:2px 0;border-radius:10px}QListWidget::item:selected{background:rgba(255,255,255,18);color:white;border:1px solid rgba(255,255,255,22)}QListWidget::item:hover:!selected{background:rgba(255,255,255,8)}QCheckBox{color:#d6dbe4;font-size:13px;spacing:12px}QCheckBox::indicator{width:38px;height:20px;border-radius:10px;border:0}QCheckBox::indicator:checked{background:#5b9cf0;border:1px solid #8cc4ff}QCheckBox::indicator:unchecked{background:#1c2029;border:1px solid rgba(255,255,255,24)}QScrollArea{background:transparent;border:0}QScrollBar:vertical{background:transparent;width:8px;margin:4px 2px}QScrollBar::handle:vertical{background:rgba(255,255,255,30);border-radius:3px;min-height:40px}QScrollBar::handle:vertical:hover{background:rgba(255,255,255,60)}QScrollBar::add-line,QScrollBar::sub-line{height:0}QScrollBar::add-page,QScrollBar::sub-page{background:transparent}QLineEdit,QComboBox{background:#0d1017;color:#f4f6fa;border:1px solid rgba(255,255,255,18);border-radius:10px;padding:9px 12px;font-size:14px}QLineEdit:hover,QComboBox:hover{border-color:rgba(255,255,255,34)}QLineEdit:focus,QComboBox:focus{border-color:#5b9cf0}QComboBox::drop-down{border:0;width:26px}QComboBox QAbstractItemView{background:#0d0f15;color:#e8ebf1;border:1px solid rgba(255,255,255,20);selection-background-color:rgba(255,255,255,22);outline:0}QPushButton{background:rgba(255,255,255,12);color:#e8ebf1;border:1px solid rgba(255,255,255,20);border-radius:15px;padding:8px 18px;font-size:13px;font-weight:500}QPushButton:hover{background:rgba(255,255,255,22);border-color:rgba(255,255,255,34)}QPushButton:pressed{background:rgba(255,255,255,8)}QPushButton#primary{background:#ffffff;color:#05060a;border:0;font-weight:600}QPushButton#primary:hover{background:#dfe6f2}QPushButton:disabled{color:#5b6270;background:rgba(255,255,255,6);border-color:rgba(255,255,255,10)}QPushButton#theme{font-size:14px;border-radius:12px;background:#0d1017;border:1px solid rgba(255,255,255,16)}QPushButton#theme:hover{border-color:rgba(255,255,255,34)}QPushButton#theme:checked{background:rgba(91,156,240,30);border:1px solid #5b9cf0;color:#ffffff}'''

def text(value,style=None):
    label=QLabel(value);label.setTextFormat(Qt.TextFormat.PlainText);label.setWordWrap(True)
    if style:label.setObjectName(style)
    return label

def card(title,subtitle=''):
    frame=QFrame();frame.setObjectName('card');layout=QVBoxLayout(frame);layout.setContentsMargins(24,22,24,22);layout.setSpacing(14)
    if title:layout.addWidget(text(title,'cardTitle'))
    if subtitle:layout.addWidget(text(subtitle))
    return frame,layout

def action(layout,label,callback,primary=False):
    button=QPushButton(label)
    if primary:button.setObjectName('primary')
    button.setMaximumWidth(420)
    button.clicked.connect(callback);layout.addWidget(button,0,Qt.AlignmentFlag.AlignLeft);return button

def setting_action(layout,title,description,button_text,callback,primary=False):
    button=QPushButton(button_text);button.setMinimumWidth(130);button.setMaximumWidth(220)
    if primary:button.setObjectName('primary')
    button.clicked.connect(callback);preference_row(layout,title,description,button);return button

def section(layout,title,description=''):
    block=QWidget();content=QVBoxLayout(block);content.setContentsMargins(0,0,0,0);content.setSpacing(10)
    label=text(title,'sectionTitle');label.setIndent(0);label.setStyleSheet('font-size:19px;font-weight:600;color:#f4f6fa;padding-top:6px');content.addWidget(label)
    if description:
        hint=text(description);hint.setStyleSheet('font-size:13px;color:#8b93a3');content.addWidget(hint)
    frame=QFrame();frame.setObjectName('settingGroup');rows=QVBoxLayout(frame);rows.setContentsMargins(0,0,0,0);rows.setSpacing(0);content.addWidget(frame);layout.addWidget(block);return rows

def preference_row(layout,title,description,control):
    control.setAccessibleName(title);control.setAccessibleDescription(description)
    row=QWidget();row.setObjectName('preferenceRow');h=QHBoxLayout(row);side=0 if layout.contentsMargins().left() else 20;h.setContentsMargins(side,12,side,12);h.setSpacing(22);labels=QVBoxLayout();labels.setSpacing(4);name=text(title);name.setObjectName('rowName');name.setStyleSheet('color:#eef1f6;font-size:15px;font-weight:500');labels.addWidget(name)
    if description:
        hint=text(description);hint.setObjectName('rowHint');hint.setStyleSheet('color:#8b93a3;font-size:13px');labels.addWidget(hint)
    row.setMinimumHeight(56);h.addLayout(labels,1);h.addWidget(control,0,Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignRight);layout.addWidget(row);return row

def connect_owned(signal,callback,owner):
    connection=signal.connect(callback)
    def detach(*args):
        try:
            if connection:QObject.disconnect(connection)
        except (RuntimeError,TypeError):pass
    owner.destroyed.connect(detach)

def bind_preference(browser,control,key,default=False,callback=None):
    control.setProperty('preferenceKey',key);control.setChecked(browser.data['preferences'].get(key,default))
    def changed(value):
        browser.data['preferences'][key]=value;browser.save();browser.preferenceChanged.emit(key,value)
        if callback:callback(value)
    def refresh(name,value):
        if name==key:
            blocked=control.blockSignals(True);control.setChecked(bool(value));control.blockSignals(blocked)
    control.toggled.connect(changed);connect_owned(browser.preferenceChanged,refresh,control)
    if key=='ai_suggestions':
        def available(*args):
            allowed=not browser.private and browser.text_services_allowed();control.setEnabled(allowed);control.setToolTip('Toujours désactivé en navigation privée.' if browser.private else 'Désactivé par le réglage général de confidentialité.' if not allowed else '')
        connect_owned(browser.preferenceChanged,lambda name,value:available() if name=='text_services' else None,control);available()
    return control

# Point 20: one soft colour per settings section (kept readable in light theme).
SECTION_COLORS={k:'#c2ccdc' for k in ('palette','tabs','shield','download','extensions','search','performance','profile','info','key')}

class InternalPage(QWidget):
    def __init__(self,path,title,browser):
        super().__init__();self.path=path;self._title=title;self.browser=browser;self.setObjectName('novaPage');self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground,True);self.setStyleSheet(PAGE_STYLE+'''QLabel{font-size:12px}QLabel#pageTitle{font-size:24px}QLabel#cardTitle{font-size:16px}QPushButton{padding:8px 14px;font-size:12px;border-radius:9px}QLineEdit,QComboBox{padding:9px 12px;font-size:12px}QListWidget::item{padding:6px 10px;margin:2px 0;border-radius:10px}''')
    def url(self):return QUrl('nova://'+self.path)
    def title(self):return self._title
    def back(self):self.browser.home()
    def forward(self):pass
    def reload(self):pass

class Toggle(QCheckBox):
    """Glowing switch with an animated knob."""
    def __init__(self,*args):
        super().__init__(*args)
        from PySide6.QtCore import QVariantAnimation,QEasingCurve
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._pos=1.0 if self.isChecked() else 0.0
        self._anim=QVariantAnimation(self);self._anim.setDuration(180);self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._moved);self.toggled.connect(self._animate)
    def _moved(self,value):self._pos=float(value);self.update()
    def _animate(self,checked):
        from glow import animated,find_browser
        target=1.0 if checked else 0.0
        if not animated(find_browser(self)) or not self.isVisible():self._anim.stop();self._pos=target;self.update();return
        self._anim.stop();self._anim.setStartValue(self._pos);self._anim.setEndValue(target);self._anim.start()
    def setChecked(self,value):
        super().setChecked(value)
        if self._anim.state()!=self._anim.State.Running:self._pos=1.0 if self.isChecked() else 0.0;self.update()
    def sizeHint(self):return QSize(340,34) if self.text() else QSize(48,28)
    def minimumSizeHint(self):return self.sizeHint()  # sinon la case se fait rogner dans une rangée étroite
    def paintEvent(self,event):
        from glow import accent,tint,lighter,find_browser,blob
        from PySide6.QtCore import QPointF
        from PySide6.QtGui import QLinearGradient,QPen
        browser=find_browser(self);private=getattr(browser,'private',False) or getattr(self.window(),'private',False)
        color=ink(browser,'#b8b8bd') if private else accent(browser)
        painter=QPainter(self);painter.setOpacity(1 if self.isEnabled() else .4);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.text():
            font=QFont('Segoe UI');font.setPixelSize(15);painter.setFont(font);painter.setPen(ink(browser,'#eef1f6'))
            painter.drawText(self.rect().adjusted(0,0,-64,0),Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft,self.text())
        w,h=44.0,24.0;x=self.width()-w-2;y=(self.height()-h)/2;p=self._pos
        track=QRectF(x,y,w,h)
        off=ink(browser,'#2a303b' if not private else '#3a3a40')
        on=QLinearGradient(track.topLeft(),track.topRight());on.setColorAt(0,color);on.setColorAt(1,lighter(color,135))
        painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(off);painter.drawRoundedRect(track,h/2,h/2)
        if p>0:
            painter.setOpacity((1 if self.isEnabled() else .4)*p);painter.setBrush(on);painter.drawRoundedRect(track,h/2,h/2)
            painter.setOpacity(1 if self.isEnabled() else .4)
        knob=QPointF(x+12+(w-24)*p,y+h/2)
        painter.setBrush(QColor('#ffffff') if p>.5 else ink(browser,'#b8c0cd'));painter.drawEllipse(knob,8.5,8.5)
        if self.hasFocus():
            painter.setPen(QPen(tint(lighter(color,150),160),1.2));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawRoundedRect(track.adjusted(-3,-3,3,3),h/2+3,h/2+3)
    def hitButton(self,pos):return self.rect().contains(pos)

class SyncClient(QWidget):
    statusChanged=Signal(str)
    signedIn=Signal(str)
    changed=Signal()
    avatarChanged=Signal()
    restored=Signal(object,str,str)
    restoreFailed=Signal(int,str)
    def __init__(self,browser):
        super().__init__(browser);self.browser=browser;self.network=QNetworkAccessManager(self);self.token='';self.email='';self.endpoint='';self.auth_endpoint='';self.revision=0;self.busy=False;self.remote_tabs=[]
        self.timer=QTimer(self);self.timer.setInterval(120000);self.timer.timeout.connect(self.synchronize)
        self.google=GoogleFlow(self)
        self.last_status='';self.statusChanged.connect(lambda message:setattr(self,'last_status',message))
        self.google_profile={};self.avatar=QPixmap();self.identity_generation=0;self.google_refresh='';self._restore_busy=False
        self.google_renew=QTimer(self);self.google_renew.setInterval(45*60*1000);self.google_renew.timeout.connect(self.load_google_identity)
        self.restored.connect(self.restore_identity)
        self.restoreFailed.connect(self.restore_failure)
        if not browser.private:QTimer.singleShot(0,self.load_google_identity)
    def set_google_identity(self,claims,token,nonce,refresh_token=''):
        from google_session import save_session
        if self.google_profile.get('sub')!=claims.get('sub'):self.google_refresh=''
        self.google_refresh=refresh_token or self.google_refresh
        self.identity_generation+=1;self.google_profile={k:str(claims.get(k,''))[:500] for k in ('name','email','picture','sub')};self.email=claims['email'];self.avatar=QPixmap()
        try:
            save_session(self.browser.root,claims,token,nonce,self.google_refresh)
        except OSError:pass
        self.google_renew.start(45*60*1000)
        self.signedIn.emit(self.email);self.avatarChanged.emit();self.load_avatar()
    def load_google_identity(self):
        import threading
        from google_session import read_session,restore_session
        from google_flow import verify_identity,desktop_secret
        if self._restore_busy:return
        try:data=read_session(self.browser.root)
        except (OSError,ValueError):return
        generation=self.identity_generation;secret=desktop_secret(self.browser);self._restore_busy=True
        def verify():
            try:
                claims,token,nonce,refresh=restore_session(data,secret,verify_identity);claims['_restore_generation']=generation;claims['_refresh_token']=refresh;self.restored.emit(claims,token,nonce)
            except Exception as error:self.restoreFailed.emit(generation,str(error))
        threading.Thread(target=verify,daemon=True).start()
    def restore_identity(self,claims,token,nonce):
        self._restore_busy=False
        if claims.pop('_restore_generation',-1)!=self.identity_generation:return
        refresh=claims.pop('_refresh_token','');self.set_google_identity(claims,token,nonce,refresh);self.statusChanged.emit('Compte Google connecté.')
    def restore_failure(self,generation,message):
        self._restore_busy=False
        if generation==self.identity_generation:
            self.statusChanged.emit(message)
            if 'indisponible' in message:self.google_renew.start(5*60*1000)
    def load_avatar(self):
        generation=self.identity_generation;url=QUrl(self.google_profile.get('picture',''));host=url.host().lower()
        if url.scheme()!='https' or not (host=='googleusercontent.com' or host.endswith('.googleusercontent.com')):return
        request=QNetworkRequest(url);request.setTransferTimeout(10000);request.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,QNetworkRequest.RedirectPolicy.ManualRedirectPolicy)
        reply=self.network.get(request);data=bytearray()
        def read():
            data.extend(bytes(reply.readAll()))
            if len(data)>1024*1024:reply.abort()
        def done():
            read()
            if generation==self.identity_generation and len(data)<=1024*1024:
                buffer=QBuffer();buffer.setData(QByteArray(bytes(data)));buffer.open(QIODevice.OpenModeFlag.ReadOnly);reader=QImageReader(buffer);size=reader.size()
                if size.isValid() and max(size.width(),size.height())<=2048:
                    reader.setScaledSize(QSize(96,96));picture=reader.read()
                    if not picture.isNull():
                        self.avatar=QPixmap(96,96);self.avatar.fill(Qt.GlobalColor.transparent);painter=QPainter(self.avatar);painter.setRenderHint(QPainter.RenderHint.Antialiasing);clip=QPainterPath();clip.addEllipse(0,0,96,96);painter.setClipPath(clip);painter.drawImage(0,0,picture);painter.end();self.avatarChanged.emit()
            reply.deleteLater()
        reply.readyRead.connect(read);reply.finished.connect(done)
    def request(self,path,payload,callback,failed=None):
        if self.busy:
            self.statusChanged.emit('Une opération est déjà en cours.')
            if failed:failed()
            return
        url=QUrl(self.endpoint)
        if url.userName() or url.password() or url.hasQuery() or url.hasFragment() or (url.scheme()!='https' and not (url.scheme()=='http' and url.host() in ('127.0.0.1','localhost','::1'))):
            self.statusChanged.emit('Adresse du serveur invalide. Utilisez HTTPS, ou HTTP sur localhost pour un essai.')
            if failed:failed()
            return
        self.busy=True
        req=QNetworkRequest(QUrl(self.endpoint.rstrip('/')+path));req.setHeader(QNetworkRequest.KnownHeaders.ContentTypeHeader,'application/json');req.setTransferTimeout(20000)
        req.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,QNetworkRequest.RedirectPolicy.ManualRedirectPolicy)
        if self.token and self.endpoint==self.auth_endpoint:req.setRawHeader(b'Authorization',('Bearer '+self.token).encode())
        reply=self.network.get(req) if payload is None else self.network.post(req,QByteArray(json.dumps(payload).encode()))
        def done():
            self.busy=False
            status=reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
            try:data=json.loads(bytes(reply.readAll()).decode())
            except (ValueError,UnicodeError):data={}
            if not status or not 200<=int(status)<300:
                self.statusChanged.emit(data.get('error') or 'Connexion impossible. Vérifiez le serveur et son certificat HTTPS.')
                if failed:failed()
            else:callback(data)
            reply.deleteLater()
        reply.finished.connect(done)
    def login(self,endpoint,email,password,register=False):
        self.endpoint=endpoint.strip().rstrip('/');self.statusChanged.emit('Création du compte…' if register else 'Connexion…')
        self.request('/v1/register' if register else '/v1/login',{'email':email,'password':password},self.accept_session)
    def accept_session(self,data):
        self.token=data['token'];self.email=data['email'];self.auth_endpoint=self.endpoint;self.browser.data['sync_endpoint']=self.endpoint;self.browser.save()
        self.signedIn.emit(self.email);self.statusChanged.emit('Connecté. Prêt à synchroniser.');self.timer.start();self.synchronize()
    def synchronize(self):
        if not self.token:self.statusChanged.emit('Connectez-vous d’abord à votre compte Nova.');return
        if self.busy:return
        self.statusChanged.emit('Synchronisation en cours…')
        def pulled(response):
            remote=response.get('data',{});self.revision=response.get('revision',0)
            local=self.browser.sync_snapshot()
            merged={}
            for key,maximum in [('bookmarks',2000),('history',300),('shortcuts',100)]:
                items=[];seen=set()
                for entry in local.get(key,[])+remote.get(key,[]):
                    if not isinstance(entry,dict):continue
                    url=entry.get('url','')
                    if not isinstance(url,str) or not url.startswith(('https://','http://')) or url in seen:continue
                    seen.add(url);items.append({'url':url,'title':str(entry.get('title',''))[:250]})
                merged[key]=items[:maximum]
            hidden=list(set(local.get('hidden_shortcuts',[]))|set(remote.get('hidden_shortcuts',[])))
            merged['hidden_shortcuts']=hidden
            merged['shortcuts']=[entry for entry in merged['shortcuts'] if entry['url'] not in hidden]
            merged['tabs']=local['tabs']
            use_remote=not self.browser.data.get('last_sync') and response.get('revision',0)>0
            merged['preferences']={**local['preferences'],**remote.get('preferences',{})} if use_remote else local['preferences']
            self.remote_tabs=remote.get('tabs',[])
            def pushed(result):
                self.revision=result['revision']
                for key in ('bookmarks','history','shortcuts'):self.browser.data[key]=merged[key]
                self.browser.data['hidden_shortcuts']=hidden
                self.browser.data['preferences'].update({k:v for k,v in merged['preferences'].items() if k!='profileName'})
                self.browser.apply_theme();self.browser.update_tab_style();self.browser.apply_web_preferences()
                self.browser.data['last_sync']=datetime.now().isoformat(timespec='seconds');self.browser.save();self.browser.refresh_home_tabs()
                self.changed.emit();self.statusChanged.emit('Synchronisé à '+datetime.now().strftime('%H:%M')+' · favoris, historique, raccourcis et onglets.');
            self.request('/v1/snapshot',{'revision':self.revision,'data':merged},pushed)
        self.request('/v1/snapshot',None,pulled)
    def logout(self):
        self.google_renew.stop();self.google_refresh=''
        if self.token and self.endpoint==self.auth_endpoint:self.request('/v1/logout',{},lambda data:None)
        self.identity_generation+=1;self.google_profile={};self.avatar=QPixmap()
        try:(self.browser.root/'google-account.dat').unlink(missing_ok=True)
        except OSError:pass
        self.google.cancel();self.token='';self.email='';self.auth_endpoint='';self.timer.stop();self.signedIn.emit('');self.avatarChanged.emit();self.statusChanged.emit('Déconnecté. Les données locales restent disponibles.')
    def restore_tabs(self):
        for entry in self.remote_tabs[:30]:
            url=QUrl(entry.get('url',''))
            if url.scheme() in ('http','https'):self.browser.new_tab(url)
        self.statusChanged.emit('Onglets de la dernière synchronisation restaurés.')

class AccountPage(InternalPage):
    def __init__(self,browser):
        super().__init__('account','Compte Google',browser)
        outer=QVBoxLayout(self);outer.setContentsMargins(40,32,40,32);outer.setSpacing(14)
        outer.addWidget(text('Votre compte','pageTitle'))
        outer.addWidget(text('Retrouvez votre identité Google dans Nova.'))
        frame,body=card('Google');frame.setMaximumWidth(580)
        row=QHBoxLayout();self.avatar=QLabel();self.avatar.setFixedSize(56,56);self.avatar.setAlignment(Qt.AlignmentFlag.AlignCenter);self.avatar.setStyleSheet('background:#101a2b;border-radius:28px;color:#d1afff;font-size:23px');row.addWidget(self.avatar)
        labels=QVBoxLayout();self.identity=text('Non connecté','cardTitle');self.email=text('');labels.addWidget(self.identity);labels.addWidget(self.email);row.addLayout(labels);row.addStretch();body.addLayout(row)
        self.status=text('Connectez-vous avec Google pour afficher votre nom et votre photo.');body.addWidget(self.status)
        self.signin=action(body,'Continuer avec Google',lambda:browser.sync_client.google.start(''),True)
        self.signout=action(body,'Se déconnecter',browser.sync_client.logout)
        body.addWidget(text('Cette connexion identifie votre compte dans Nova. Elle ne connecte pas automatiquement les sites ouverts et n’active pas de synchronisation cloud.'))
        outer.addWidget(frame);outer.addStretch()
        browser.sync_client.statusChanged.connect(self.status.setText);browser.sync_client.signedIn.connect(self.identity_changed);browser.sync_client.avatarChanged.connect(self.refresh_avatar)
        self.identity_changed(browser.sync_client.email)
        if browser.sync_client.last_status:self.status.setText(browser.sync_client.last_status)
    def identity_changed(self,email):
        profile=self.browser.sync_client.google_profile;self.identity.setText(profile.get('name') or email or 'Non connecté');self.email.setText(email)
        self.signin.setText('Changer de compte Google' if email else 'Continuer avec Google');self.signout.setVisible(bool(email));self.refresh_avatar()
    def refresh_avatar(self):
        client=self.browser.sync_client
        if client.avatar.isNull():self.avatar.setPixmap(QPixmap());self.avatar.setText((client.google_profile.get('name') or client.email or 'G')[:1].upper())
        else:self.avatar.setText('');self.avatar.setPixmap(client.avatar.scaled(56,56,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))

SUBTITLES={'Apparence':'Thème, couleur et taille de l’interface.','Onglets':'Comment vos onglets s’affichent et se rangent.','Confidentialité':'Ce que Nova envoie, garde et protège.','Téléchargements':'L’emplacement est demandé pour chaque fichier.','Extensions et publicités':'Blocage des publicités et scripts personnels.','Recherche':'Moteur de recherche et suggestions.','Performances':'Mémoire, onglets en veille et espace disque.','Compte et démarrage':'Ouverture de Nova, profil et téléphone.','À propos':'Version, mises à jour et diagnostic.','Identifiants et saisie':'Un coffre local, protégé par votre session Windows.'}
class SettingsPage(InternalPage):
    sections=[('Apparence','palette'),('Onglets','tabs'),('Confidentialité','shield'),('VPN','shield'),('Téléchargements','download'),('Extensions et publicités','extensions'),('Recherche','search'),('Performances','performance'),('Compte et démarrage','profile'),('À propos','info'),('Identifiants et saisie','key')]
    def __init__(self,browser):
        super().__init__('settings','Paramètres',browser)
        self.setStyleSheet(self.styleSheet()+SETTINGS_STYLE+f'QComboBox::down-arrow{{image:url("{(ASSETS/"import-chevron.svg").as_posix()}");width:14px;height:14px}}')
        root=QHBoxLayout(self);root.setContentsMargins(0,0,0,0);root.setSpacing(0)
        sidebar=QFrame();sidebar.setObjectName('sidebar');sidebar.setFixedWidth(240);side=QVBoxLayout(sidebar);side.setContentsMargins(0,24,0,20);side.setSpacing(0)
        brand=QHBoxLayout();brand.setContentsMargins(22,0,18,0);brand.setSpacing(12);logo=QLabel();logo.setPixmap(browser.windowIcon().pixmap(34,34));brand.addWidget(logo)
        names=QVBoxLayout();names.setSpacing(0);names.addWidget(text('Nova','brand'));names.addWidget(text('Paramètres','brandSub'));brand.addLayout(names,1);side.addLayout(brand);side.addSpacing(26)
        self.nav=QListWidget();self.nav.setIconSize(QSize(22,22));self.nav.setFrameShape(QFrame.Shape.NoFrame);self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        from menus import menu_icon
        from glow import GlowNavDelegate
        private=getattr(browser,'private',False)
        for name,ico in self.sections:
            item=QListWidgetItem(menu_icon(ico,22,'#cfcfd4' if private else ink(browser,SECTION_COLORS.get(ico,'#c2ccdc')).name()),'Compte Google' if name=='Compte et synchronisation' else name);item.setData(Qt.ItemDataRole.UserRole,ico);item.setToolTip(name);item.setSizeHint(QSize(240,GlowNavDelegate.ROW));self.nav.addItem(item)
        self.nav.item(3).setHidden(True)
        self.nav.setStyleSheet('QListWidget{padding:0;margin:0;border:0;background:transparent;outline:0}QListWidget::item{margin:0;padding:0;border:0;background:transparent}')
        self.nav_delegate=GlowNavDelegate(self.nav,browser);self.nav.setItemDelegate(self.nav_delegate)
        side.addWidget(self.nav,1);footer=text('Nova '+VERSION,'sideFooter');footer.setContentsMargins(22,10,18,0);side.addWidget(footer);root.addWidget(sidebar)
        content=QWidget();self.content=content;content.setFixedWidth(min(980,max(0,browser.width()-240)));col=QVBoxLayout(content);col.setContentsMargins(48,36,48,24);col.setSpacing(24)
        from glow import GlowTitle
        header=QHBoxLayout();titles=QVBoxLayout();titles.setSpacing(2);titleLabel=GlowTitle('Paramètres',browser,28);titleLabel.setMinimumWidth(260);titles.addWidget(titleLabel);subtitle=text('','pageSubtitle');subtitle.setMinimumWidth(420);titles.addWidget(subtitle);header.addLayout(titles);header.addStretch()
        search=QLineEdit();search.setObjectName('settingsSearch');search.setPlaceholderText('Rechercher un réglage…');search.setMaximumWidth(320);search.setMinimumWidth(180);search.setFixedHeight(42)
        from menus import menu_icon as _mi
        search.addAction(_mi('search',18,'#8b93a3'),QLineEdit.ActionPosition.LeadingPosition);search.setClearButtonEnabled(True);header.addWidget(search,0,Qt.AlignmentFlag.AlignTop);col.addLayout(header)
        self.stack=QStackedWidget();col.addWidget(self.stack);root.addWidget(content);root.addStretch(1)
        from motion import SectionFade
        self.section_fade=SectionFade(self.stack)
        for index,(name,_) in enumerate(self.sections):
            scroll=QScrollArea();scroll.setWidgetResizable(True);body=QWidget();body.setObjectName('settingsBody');body.setStyleSheet('QWidget#settingsBody{background:transparent}');layout=QVBoxLayout(body);layout.setContentsMargins(0,0,8,8);layout.setSpacing(16 if index==2 else 24)
            self.build_section(index,layout);layout.addStretch();scroll.setWidget(body);self.stack.addWidget(scroll)
        from glow import CardGlow,PageLight,soft_halo
        for frame in self.findChildren(QFrame):
            if frame.objectName() in ('card','settingGroup'):CardGlow(frame,browser)
        for button in self.findChildren(QPushButton):
            pass
        for area in self.findChildren(QScrollArea):
            area.viewport().setAutoFillBackground(False);area.setStyleSheet('QScrollArea{background:transparent;border:0}')
        self.nav.currentRowChanged.connect(lambda i:(titleLabel.setText(self.sections[i][0]),subtitle.setText(SUBTITLES.get(self.sections[i][0],'')),titleLabel.updateGeometry()) if 0<=i<len(self.sections) else None)
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex);self.nav.setCurrentRow(0)
        self.stack.currentChanged.connect(self.animate_section)
        search.textChanged.connect(lambda value:self.filter(value))
    def refresh_icons(self):
        from menus import menu_icon
        for i in range(self.nav.count()):
            item=self.nav.item(i);ico=item.data(Qt.ItemDataRole.UserRole)
            if ico and not self.browser.private:item.setIcon(menu_icon(ico,22,ink(self.browser,SECTION_COLORS.get(ico,'#c2ccdc')).name()))
    def animate_section(self,*_):
        from motion import enabled
        if self.isVisible() and enabled(self.browser):self.section_fade.play()
    def showEvent(self,event):
        super().showEvent(event)
        self.animate_section()
    def filter(self,value):
        """Filter sections by name and individual settings rows by their text."""
        query=value.casefold().strip();first=None
        for i,(name,_) in enumerate(self.sections):
            if i==3:continue
            page=self.stack.widget(i);rows=page.findChildren(QWidget,'preferenceRow');hits=0
            for row in rows:
                texts=' '.join(label.text() for label in row.findChildren(QLabel)).casefold()
                show=not query or query in texts or query in name.casefold();row.setVisible(show);hits+=show
            matches=not query or query in name.casefold() or hits>0
            self.nav.item(i).setHidden(not matches)
            if matches and first is None:first=i
        if first is not None and (self.nav.currentRow()<0 or self.nav.item(self.nav.currentRow()).isHidden()):self.nav.setCurrentRow(first)
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'content'):self.content.setFixedWidth(min(980,max(0,self.width()-240)))
        if hasattr(self,'appearance_preview'):self.appearance_preview.setVisible(self.width()>=1050)
    def toggle(self,layout,label,key,default=False,callback=None):
        button=Toggle();preference_row(layout,label,'',button);return bind_preference(self.browser,button,key,default,callback)
    def build_section(self,index,layout):
        b=self.browser
        if index==0:
            frame,c=card('');layout.addWidget(frame)
            appearance=QHBoxLayout();appearance.setSpacing(28)
            preview=QLabel();self.appearance_preview=preview;preview.setFixedSize(290,155);pixmap=QPixmap(str(ASSETS/'home-preview.png'))
            if not pixmap.isNull():preview.setPixmap(pixmap.scaled(290,155,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
            preview.setStyleSheet('background:#05060a;border:1px solid rgba(255,255,255,20);border-radius:12px');appearance.addWidget(preview)
            controls=QVBoxLayout();controls.addWidget(text('Thème'));row=QHBoxLayout()
            for key,name in [('violet','Sombre'),('black','Noir profond'),('light','Clair')]:
                button=QPushButton(name);button.setObjectName('theme');button.setFixedSize(128,54);button.setCheckable(True);button.setAutoExclusive(True);button.setChecked(b.data.get('preferences',{}).get('theme','violet')==key);button.clicked.connect(lambda checked=False,t=key:b.set_theme(t));row.addWidget(button)
            row.addStretch();controls.addLayout(row);controls.addWidget(text('Couleur d’accent'))
            colors=QHBoxLayout();colors.setSpacing(12);swatches=[]
            def paint_swatches():
                current=str(b.data['preferences'].get('accent','#5b9cf0')).lower()
                for value,button in swatches:button.setStyleSheet(f'QPushButton{{background:{value};border-radius:16px;border:{"3px solid #ffffff" if value==current else "2px solid rgba(255,255,255,20)"};padding:0}}QPushButton:hover{{border:2px solid #ffffff}}')
            def choose(value):b.set_accent(value);paint_swatches()
            for color in ['#5b9cf0','#9338ff','#11b3ec','#e535a4','#f04469','#f29932','#20bd86']:
                btn=QPushButton();btn.setFixedSize(32,32);btn.setProperty('nova_fixed_colors',True);btn.setCursor(Qt.CursorShape.PointingHandCursor);btn.setToolTip(color);btn.clicked.connect(lambda checked=False,v=color:choose(v));colors.addWidget(btn);swatches.append((color,btn))
            paint_swatches()
            colors.addStretch();controls.addLayout(colors);appearance.addLayout(controls,1);c.addLayout(appearance)
            wallpaper=Toggle();bind_preference(b,wallpaper,'dynamic_wallpaper',False,lambda *_:b.refresh_home_tabs())
            preference_row(c,'Lumière d’accueil selon l’heure','Teinte matin, journée, soirée et nuit sur la page d’accueil.',wallpaper)
            scale=QComboBox();scale.setFixedWidth(150)
            for value in (90,100,110,125,150):scale.addItem(f'{value} %',value)
            scale.setCurrentIndex(max(0,scale.findData(int(b.data['preferences'].get('ui_scale',100)))))
            def scale_changed(index):
                b.data['preferences']['ui_scale']=scale.itemData(index);b.save()
                b.updater.notify('Taille d’interface','Appliquée au prochain démarrage de Nova.',symbol='display')
            scale.currentIndexChanged.connect(scale_changed)
            preference_row(c,'Taille de l’interface','Agrandit ou réduit tout Nova. Appliquée au prochain démarrage.',scale)
            self.toggle(c,'Animations discrètes','animations',True)
            self.toggle(c,'Son discret des notifications','notification_sounds',True)
            frame,c=card('Onglets','Gérez votre espace de travail.');layout.addWidget(frame)
            self.toggle(c,'Afficher les icônes des onglets','tab_icons',True,b.update_tab_style)
            self.toggle(c,'Utiliser des onglets compacts','compact_tabs',False,b.update_tab_style)
            frame,c=card('Confidentialité et sécurité','Gardez le contrôle sur vos données.');layout.addWidget(frame)
            action(c,'Ouvrir les options de confidentialité',lambda:self.nav.setCurrentRow(2))
        elif index==1:
            frame,c=card('');layout.addWidget(frame)
            self.toggle(c,'Afficher les icônes des onglets','tab_icons',True,b.update_tab_style)
            self.toggle(c,'Onglets compacts','compact_tabs',False,b.update_tab_style)
            vertical=Toggle();bind_preference(b,vertical,'vertical_tabs',False,b.set_vertical_tabs)
            preference_row(c,'Onglets verticaux','Liste des onglets sur le côté gauche, comme Edge.',vertical)
            if not b.private:
                bookmarks=Toggle();bind_preference(b,bookmarks,'bookmarks_bar',False,lambda on:(b.build_bookmarks_bar() if on else (b.bookmarks_bar.hide() if b.bookmarks_bar else None)))
                preference_row(c,'Barre de favoris','Vos favoris sous la barre d’adresse (Ctrl+Maj+B).',bookmarks)
            c.addWidget(text('Clic droit sur un onglet : dupliquer, grouper, copier en Markdown, fermer les autres. Ctrl+Maj+T rouvre le dernier onglet fermé, Ctrl+K ouvre la palette de commandes.'))
            action(c,'Ouvrir un nouvel onglet',b.new_tab)
            action(c,'Mettre en veille les onglets classiques inactifs',b.sleep_tabs)
        elif index==2:
            rows=section(layout,'Envois de texte','Contrôlez les services facultatifs qui reçoivent votre saisie.')
            def switch(key,default,callback=None):
                t=Toggle('');t.setFixedSize(48,24);return bind_preference(b,t,key,default,callback)
            master=switch('text_services',True,b.set_text_services);ai=switch('ai_suggestions',True,b.set_online_suggestions);translation=switch('online_translation',True)
            preference_row(rows,'Services de texte en ligne','Désactive les suggestions distantes et la traduction de Nova.',master)
            preference_row(rows,'Suggestions en ligne','Le texte saisi est envoyé au service Nova pour proposer des recherches.',ai)
            preference_row(rows,'Traduction en ligne','Le texte ou l’adresse est transmis à Google Traduction uniquement à votre demande.',translation)
            def enabled(*args):ai.setEnabled(master.isChecked() and not b.private);translation.setEnabled(master.isChecked())
            master.toggled.connect(enabled);connect_owned(b.preferenceChanged,lambda name,value:enabled() if name=='text_services' else None,master);enabled()
            hint=text('Ces contrôles concernent les services Nova. Les recherches validées, les connexions et les échanges des sites restent actifs. Les suggestions en ligne sont désactivées en privé.');hint.setStyleSheet('color:#8d8d98;font-size:11px');layout.addWidget(hint)
            rows=section(layout,'Navigation privée','Une session séparée, avec un code d’accès conservé uniquement sur cet appareil.')
            change=QPushButton('Créer / modifier');change.clicked.connect(b.change_private_code);preference_row(rows,'Code d’accès','Création, confirmation et récupération protégée.',change)
            lock=QPushButton('Verrouiller');lock.setEnabled(b.private);lock.clicked.connect(b.lock_private_window);preference_row(rows,'Verrouiller cette fenêtre','Disponible dans une fenêtre privée.',lock)
            rows=section(layout,'Protection et données')
            controls=QPushButton('Ouvrir');controls.clicked.connect(b.site_panel);preference_row(rows,'Protection du site','Autorisations temporaires, données et activité.',controls)
            clear=QPushButton('Effacer…');clear.clicked.connect(b.clear);preference_row(rows,'Historique et cache','Les cookies de connexion sont conservés.',clear)
            cookies=QPushButton('Gérer…');cookies.clicked.connect(b.clear_cookies);preference_row(rows,'Cookies et connexions','Efface les cookies du profil classique avec votre accord.',cookies)
            def forget_apps():
                b.data['external_protocols']=[];b.save();b.updater.notify('Applications oubliées','Nova redemandera avant d’ouvrir une application depuis un site.',symbol='link')
            apps=QPushButton('Oublier');apps.clicked.connect(forget_apps);preference_row(rows,'Liens vers des applications','Sites autorisés à ouvrir Claude, Discord, la messagerie… sans confirmation.',apps)
            self.toggle(layout,'Limiter les adresses réseau exposées par WebRTC','webrtc_public',True,b.apply_web_preferences)
            offer=Toggle();bind_preference(b,offer,'offer_translation',True)
            preference_row(rows,'Proposer de traduire les pages étrangères','Une notification propose la traduction en français (Google Traduction).',offer)
            rows=section(layout,'Connexion et réseau')
            https=Toggle();bind_preference(b,https,'https_only',True)
            preference_row(rows,'HTTPS uniquement','Passe chaque site en connexion chiffrée. Si un site ne la propose pas, Nova vous laisse choisir de continuer en HTTP.',https)
            def manage_http():
                from ui import NovaDialog
                d=NovaDialog(b,'Sites autorisés en HTTP','Ces sites s’ouvrent sans chiffrement.',symbol='info')
                hosts=sorted(b.http_exceptions)
                if not hosts:d.body.addWidget(QLabel('Aucune exception.'))
                for host in hosts:
                    line=QHBoxLayout();line.addWidget(QLabel(host));line.addStretch();remove=QPushButton('Retirer')
                    def drop(checked=False,h=host,button=remove):
                        b.http_exceptions.discard(h);b.data['http_exceptions']=sorted(b.http_exceptions);b.save();button.setEnabled(False);button.setText('Retiré')
                    remove.clicked.connect(drop);line.addWidget(remove);d.body.addLayout(line)
                d.buttons('Fermer','Annuler');d.exec()
            exceptions=QPushButton('Gérer');exceptions.clicked.connect(manage_http)
            preference_row(rows,'Exceptions HTTP','Sites que vous avez choisi d’ouvrir sans chiffrement.',exceptions)
            proxy_mode=QComboBox();proxy_mode.setFixedWidth(190)
            for key,label in [('system','Proxy du système'),('none','Aucun proxy'),('manual','Proxy manuel'),('tor','Tor (logiciel Tor lancé)')]:proxy_mode.addItem(label,key)
            proxy_mode.setCurrentIndex(max(0,proxy_mode.findData(b.data['preferences'].get('proxy_mode','system'))))
            proxy_field=QLineEdit(b.data['preferences'].get('proxy',''));proxy_field.setPlaceholderText('socks5://hôte:port ou http://hôte:port');proxy_field.setFixedWidth(260)
            proxy_field.setVisible(proxy_mode.currentData()=='manual')
            def proxy_changed(*_):
                import re
                b.data['preferences']['proxy_mode']=proxy_mode.currentData();proxy_field.setVisible(proxy_mode.currentData()=='manual')
                value=proxy_field.text().strip()
                if not value or re.fullmatch(r'(http|https|socks4|socks5)://[A-Za-z0-9.\-]{1,253}:\d{1,5}',value):b.data['preferences']['proxy']=value
                b.save();b.updater.notify('Réseau','Le proxy sera appliqué au prochain démarrage de Nova.',symbol='shield')
            proxy_mode.currentIndexChanged.connect(proxy_changed);proxy_field.editingFinished.connect(proxy_changed)
            proxy_box=QWidget();proxy_line=QHBoxLayout(proxy_box);proxy_line.setContentsMargins(0,0,0,0);proxy_line.addWidget(proxy_field);proxy_line.addWidget(proxy_mode)
            preference_row(rows,'Proxy','Pour Tor, lancez d’abord le logiciel Tor (port 9050). Appliqué au prochain démarrage.',proxy_box)
            if not b.private:
                from protection_extra import week_key
                week=b.data.get('privacy_stats',{}).get(week_key(),{})
                frame,c=card('Cette semaine',f"{week.get('blocked',0)} pubs et traqueurs bloqués · {week.get('https',0)} pages passées en HTTPS");layout.addWidget(frame)
                c.addWidget(text('Un bilan est affiché chaque lundi. Les chiffres restent sur cet ordinateur.'))
        elif index==3:
            frame,c=card('VPN','VPN non configuré');layout.addWidget(frame)
            iconlabel=QLabel();iconlabel.setPixmap(generated_icon('vpn',72).pixmap(72,72));c.addWidget(iconlabel)
            c.addWidget(text('Nova ne fournit pas encore de tunnel VPN. Un simple changement d’icône ne protège pas votre trafic. Vous pouvez utiliser le VPN Windows ou celui de votre fournisseur.'))
            action(c,'Ouvrir les paramètres VPN Windows',lambda:__import__('PySide6.QtGui',fromlist=['QDesktopServices']).QDesktopServices.openUrl(QUrl('ms-settings:network-vpn')))
        elif index==4:
            frame,c=card('');layout.addWidget(frame);action(c,'Voir les téléchargements de cette session',b.downloads_menu)
            c.addWidget(text('Le lecteur vidéo utilise le gestionnaire de téléchargements du moteur Edge intégré.'))
        elif index==5:
            frame,c=card('Bloqueur de publicités','uBlock Origin Lite est intégré au moteur vidéo compatible.');layout.addWidget(frame)
            self.toggle(c,'Activer le bloqueur de publicités','adblock',True,b.set_adblock)
            action(c,'Ouvrir le bloqueur et ses réglages',b.open_blocker_settings)
            c.addWidget(text('Moteur classique : pubs et traqueurs connus bloqués par Nova (compteur dans le cadenas). Moteur compatible : uBlock Origin Lite.'))
            if not b.private:
                frame,c=card('Extensions Nova','Vos propres scripts .js, exécutés sur les sites choisis (@match). Uniquement depuis votre dossier.');layout.addWidget(frame)
                for ext in b.nova_extensions():
                    switch=Toggle();switch.setChecked(ext['enabled'])
                    def changed(on,name=ext['file']):
                        disabled=set(b.data.get('disabled_extensions',[]))
                        (disabled.discard if on else disabled.add)(name);b.data['disabled_extensions']=sorted(disabled);b.save();b.load_nova_extensions()
                    switch.toggled.connect(changed)
                    preference_row(c,ext['name'],', '.join(ext['matches']) or 'Tous les sites',switch)
                if not b.nova_extensions():c.addWidget(text('Aucune extension. Déposez un fichier .js dans le dossier puis rechargez.'))
                row=QHBoxLayout();folder=QPushButton('Ouvrir le dossier');folder.clicked.connect(b.open_extensions_folder);row.addWidget(folder)
                reload=QPushButton('Recharger');reload.clicked.connect(lambda:(b.load_nova_extensions(),b.updater.notify('Extensions Nova','Rechargées. Actualisez les pages concernées.',symbol='extensions')));row.addWidget(reload);row.addStretch();c.addLayout(row)
        elif index==6:
            ai_frame,ai_layout=card('Suggestions de recherche','Complétions et corrections avec le service Nova.');layout.addWidget(ai_frame)
            self.toggle(ai_layout,'Suggestions en ligne','ai_suggestions',True,b.set_online_suggestions)
            action(ai_layout,'Contrôler les envois de texte',lambda:self.nav.setCurrentRow(2))
            ai_layout.addWidget(text('Le texte de recherche est envoyé au service Nova puis à Groq après une pause de frappe. Aucun historique, favori, formulaire ni mot de passe. Aucune clé à saisir. Propositions locales si le quota partagé est atteint.'))
            frame,c=card('Moteur de recherche');layout.addWidget(frame);combo=QComboBox();combo.addItems(['Nova Search','Google','DuckDuckGo','Bing']);combo.setCurrentText(b.data.get('preferences',{}).get('search_engine','Nova Search'));combo.currentTextChanged.connect(b.set_search_engine);c.addWidget(combo)
            c.addWidget(text('Nova Search conserve l’interface Nova. Un serveur connecté à Brave API active la recherche Web. Au plafond quotidien ou au quota Brave, Google prend automatiquement le relais. Sans serveur, seul le petit index local est utilisé.'))
            action(c,'Ouvrir Nova Search',lambda:b.new_tab(QUrl(b.search_url())))
            action(c,'Configurer le serveur de recherche Web…',b.configure_search_server)
            action(c,'Ajouter un site à l’index…',b.index_search_site)
            search_status=text(str(b.search.index.stats()['pages'])+' pages dans l’index local.' if b.search else 'Index local au repos : il démarre uniquement lorsque vous l’utilisez.');c.addWidget(search_status);b.searchStatus.connect(search_status.setText)
            c.addWidget(text('L’exploration se fait en arrière-plan, sur le site demandé uniquement, avec respect des exclusions robots.txt.'))
        elif index==7:
            frame,c=card('Optimiser le navigateur','Allégez les onglets et l’espace occupé, sans supprimer vos comptes.');layout.addWidget(frame)
            opti=Toggle();bind_preference(b,opti,'optimized_mode',False,b.apply_optimized_mode)
            preference_row(c,'Mode optimisé','Coupe les animations, endort plus vite les onglets, réduit le cache et la mémoire (processus limités au prochain démarrage).',opti)
            from performance import SLEEP_CHOICES
            sleep=QComboBox();sleep.setFixedWidth(150)
            for minutes,label in SLEEP_CHOICES:sleep.addItem(label,minutes)
            sleep.setCurrentIndex(max(0,sleep.findData(int(b.data['preferences'].get('tab_sleep_minutes',5)))))
            def sleep_changed(index):b.data['preferences']['tab_sleep_minutes']=sleep.itemData(index);b.save()
            sleep.currentIndexChanged.connect(sleep_changed)
            preference_row(c,'Endormir les onglets inactifs après','Les onglets en arrière-plan sont gelés puis libérés de la mémoire ; ils se rechargent quand vous y revenez. Jamais pour un onglet qui joue du son, partage la caméra ou est dans Yoru.',sleep)
            self.toggle(c,'Aperçus des onglets au survol','tab_previews',False)
            self.toggle(c,'Mettre en pause les onglets en arrière-plan','pause_background_tabs',True,b.set_background_pause)
            c.addWidget(text('Les vidéos et l’audio sont mis en pause dès que vous quittez un onglet. Au retour, seule une lecture interrompue par Nova reprend. Désactivez cette option pour écouter un live en arrière-plan.'))
            action(c,'Voir l’activité et la mémoire des onglets',b.resource_panel)
            setting_action(c,'Optimisation rapide','Vider le cache et mettre en veille les onglets classiques inactifs.','Optimiser',b.optimize,True)
            setting_action(c,'Onglets inactifs','Réduire l’activité des onglets classiques en arrière-plan.','Mettre en veille',b.sleep_tabs)
            setting_action(c,'Fichiers temporaires','Conserver les favoris et les connexions.','Vider le cache',b.clear_cache)
            c.addWidget(text('L’optimisation manuelle allège les onglets classiques. La pause des lecteurs vidéo en arrière-plan se règle avec l’option ci-dessus. Le cache disque est plafonné à 256 Mio.'))
        elif index==8:
            from startup import set_startup
            frame,start=card('Démarrage');layout.addWidget(frame)
            self.toggle(start,'Lancer Nova à l’ouverture de Windows','start_with_windows',True,set_startup)
            self.toggle(start,'Ouvrir en plein écran (F11 pour quitter)','start_fullscreen',True)
            if not b.private:
                frame,pc=card('Couleur du profil','Repérez d’un coup d’œil le profil actif (point à côté du logo).');layout.addWidget(frame)
                line=QHBoxLayout();line.setSpacing(10)
                for color in ['','#a66bff','#4f9dff','#2fc4a0','#ff8a4c','#ff5c8a','#e8c547']:
                    swatch=QPushButton('∅' if not color else '');swatch.setFixedSize(30,30);swatch.setProperty('nova_fixed_colors',True);swatch.setCursor(Qt.CursorShape.PointingHandCursor)
                    swatch.setStyleSheet(f'QPushButton{{background:{color or "transparent"};border-radius:15px;border:2px solid #3a2a52;color:#aaa}}');swatch.setToolTip('Aucune' if not color else color)
                    swatch.clicked.connect(lambda checked=False,v=color:b.set_profile_color(v));line.addWidget(swatch)
                line.addStretch();pc.addLayout(line)
            if not b.private:
                from cloud import MOBILE_URL
                frame,cc=card('Nova en ligne · téléphone','Envoyez des liens du téléphone vers ce PC, retrouvez vos onglets sur le téléphone, partagez votre page en direct.');layout.addWidget(frame)
                state=text('Connecté : '+b.cloud_email if b.cloud_connected() else 'Non connecté.');cc.addWidget(state)
                form=QWidget();rows=QVBoxLayout(form);rows.setContentsMargins(0,0,0,0);rows.setSpacing(8)
                mail=QLineEdit(b.data.get('cloud_email',''));mail.setPlaceholderText('E-mail');secret=QLineEdit();secret.setPlaceholderText('Mot de passe (8 caractères min.)');secret.setEchoMode(QLineEdit.EchoMode.Password)
                rows.addWidget(mail);rows.addWidget(secret);buttons=QHBoxLayout();login=QPushButton('Se connecter');login.setObjectName('primary');create=QPushButton('Créer un compte');buttons.addWidget(login);buttons.addWidget(create);buttons.addStretch();rows.addLayout(buttons)
                cc.addWidget(form);form.setVisible(not b.cloud_connected())
                logout=QPushButton('Se déconnecter');logout.setVisible(b.cloud_connected());cc.addWidget(logout,0,Qt.AlignmentFlag.AlignLeft)
                def finished(ok,message):
                    state.setText(message);form.setVisible(not ok);logout.setVisible(ok);secret.clear()
                login.clicked.connect(lambda:b.cloud_sign_in(mail.text(),secret.text(),False,finished))
                create.clicked.connect(lambda:b.cloud_sign_in(mail.text(),secret.text(),True,finished))
                logout.clicked.connect(lambda:(b.cloud_sign_out(),state.setText('Non connecté.'),form.setVisible(True),logout.setVisible(False)))
                name=QLineEdit(b.data['preferences'].get('cloud_device_name','PC Nova'));name.setFixedWidth(220)
                name.editingFinished.connect(lambda:(b.data['preferences'].__setitem__('cloud_device_name',name.text().strip()[:60] or 'PC Nova'),b.save(),b.cloud_push_tabs()))
                preference_row(cc,'Nom de ce PC','Affiché sur le téléphone.',name)
                tabs_switch=Toggle();bind_preference(b,tabs_switch,'cloud_tabs',True,lambda *_:b.cloud_push_tabs())
                preference_row(cc,'Montrer mes onglets sur le téléphone','Liste des pages web ouvertes (titre et adresse), mise à jour quelques secondes après chaque changement.',tabs_switch)
                links_switch=Toggle();bind_preference(b,links_switch,'cloud_links',True,lambda on:b._cloud_poll.start() if on and b.cloud_connected() else b._cloud_poll.stop())
                preference_row(cc,'Recevoir les liens du téléphone','Les liens envoyés depuis l’appli s’ouvrent ici dans un nouvel onglet.',links_switch)
                app=QPushButton('Ouvrir l’appli mobile');app.clicked.connect(lambda:b.new_tab(QUrl(MOBILE_URL)))
                preference_row(cc,'Appli mobile',MOBILE_URL+' · ouvrez-la sur le téléphone puis « Ajouter à l’écran d’accueil ».',app)
            action(layout,'Définir Nova comme navigateur par défaut',b.make_default)
            action(layout,"Importer mes données…",b.open_import)
            frame,c=card('Compte Google','Votre nom, votre photo et votre identité dans Nova.');layout.addWidget(frame);action(c,'Ouvrir mon compte',b.open_account,True);c.addWidget(text('Connexion Google uniquement pour le moment. La synchronisation cloud reste désactivée.'))
        elif index==10:
            frame,c=card('');layout.addWidget(frame)
            self.toggle(c,'Proposer d’enregistrer les mots de passe','save_passwords',True)
            self.toggle(c,'Remplir les identifiants enregistrés sur le même site','autofill',True)
            self.toggle(c,'Retenir les adresses e-mail utilisées dans les formulaires','remember_emails',True)
            self.toggle(c,'Déverrouiller le remplissage avec Windows Hello','hello_vault',False)
            lock=QComboBox();lock.setFixedWidth(150)
            for minutes in (1,2,5,15,30):lock.addItem(f'{minutes} min',minutes)
            lock.setCurrentIndex(max(0,lock.findData(int(b.data['preferences'].get('vault_lock_minutes',2)))))
            lock.currentIndexChanged.connect(lambda i:(b.data['preferences'].__setitem__('vault_lock_minutes',lock.itemData(i)),b.save()))
            preference_row(c,'Reverrouiller le coffre après','Après Windows Hello, le remplissage reste déverrouillé ce temps-là.',lock)
            c.addWidget(text('Clic droit dans un champ de mot de passe : « Suggérer un mot de passe fort ». Le coffre signale les mots de passe réutilisés.'))
            action(c,'Gérer les identifiants',b.open_vault)
            c.addWidget(text('Nova demande votre accord avant chaque nouvel enregistrement de mot de passe. Le remplissage est limité au même site HTTPS. Le coffre n’est jamais envoyé à Nova Sync.'))
        else:
            frame,c=card('Nova '+VERSION,'Qt WebEngine + WebView2');layout.addWidget(frame)
            c.addWidget(text('Interface Nova, moteur vidéo compatible et uBlock Origin Lite. Version de développement non auditée.'))
            frame,c=card('Mises à jour','Les nouvelles versions sont distribuées depuis zyko144/Nova sur GitHub.');layout.addWidget(frame)
            self.update_status=text('Version installée : '+VERSION);c.addWidget(self.update_status)
            action(c,'Rechercher une mise à jour',lambda:b.updater.check(manual=True))
            action(c,'Voir la version disponible',lambda:b.updater.details())
            b.updater.statusChanged.connect(self.update_status.setText)
            auto=Toggle();bind_preference(b,auto,'auto_update',True)
            preference_row(c,'Mises à jour en arrière-plan','Télécharge et vérifie la signature en silence, puis installe à la fermeture de Nova.',auto)
            c.addWidget(text('Vérification au démarrage, au retour dans Nova et toutes les 5 minutes.'))
            if not b.private:
                frame,c=card('Diagnostic','Gardé uniquement sur cet ordinateur.');layout.addWidget(frame)
                log=QPushButton('Ouvrir');log.clicked.connect(b.show_error_log)
                preference_row(c,'Journal d’erreurs','Erreurs de Nova, plantages d’onglets et pages qui refusent le moteur classique.',log)


SETTINGS_STYLE="""QWidget#novaPage{background:#05060a}QFrame#sidebar{background:#07080c;border-right:1px solid rgba(255,255,255,12)}QFrame#card,QFrame#settingGroup{background:#0b0d13;border:1px solid rgba(255,255,255,14);border-radius:14px}QWidget#preferenceRow{background:transparent;border-bottom:1px solid rgba(255,255,255,10)}QWidget#preferenceRow:hover{background:rgba(255,255,255,6)}QLabel{color:#a3abb9;font-size:14px}QLabel#brand{color:#f4f6fa;font-size:17px;font-weight:700}QLabel#brandSub{color:#6b7280;font-size:12px}QLabel#sideFooter{color:#4b5260;font-size:12px}QLabel#pageSubtitle{color:#8b93a3;font-size:14px}QLabel#cardTitle{color:#f4f6fa;font-size:17px;font-weight:600}QLabel#rowTitle{color:#eef1f6;font-size:14px;font-weight:500}QLabel#rowHint{color:#7c8494;font-size:12.5px}QLineEdit#settingsSearch{border-radius:12px;padding-left:8px;background:#0d1017}QScrollArea{background:transparent;border:0}QScrollBar:vertical{background:transparent;width:8px;margin:4px 2px}QScrollBar::handle:vertical{background:rgba(255,255,255,30);border-radius:3px;min-height:40px}QScrollBar::handle:vertical:hover{background:rgba(255,255,255,60)}QScrollBar::add-line,QScrollBar::sub-line{height:0}QScrollBar::add-page,QScrollBar::sub-page{background:transparent}QLineEdit,QComboBox{background:#0d1017;color:#f4f6fa;border:1px solid rgba(255,255,255,18);border-radius:10px;padding:9px 12px;font-size:14px}QLineEdit:hover,QComboBox:hover{border-color:rgba(255,255,255,34)}QLineEdit:focus,QComboBox:focus{border-color:#5b9cf0}QComboBox::drop-down{border:0;width:26px}QComboBox QAbstractItemView{background:#0d0f15;color:#e8ebf1;border:1px solid rgba(255,255,255,20);selection-background-color:rgba(255,255,255,22);outline:0}QPushButton{background:rgba(255,255,255,12);color:#e8ebf1;border:1px solid rgba(255,255,255,20);border-radius:15px;padding:8px 18px;font-size:13px;font-weight:500}QPushButton:hover{background:rgba(255,255,255,22);border-color:rgba(255,255,255,34)}QPushButton:pressed{background:rgba(255,255,255,8)}QPushButton#primary{background:#ffffff;color:#05060a;border:0;font-weight:600}QPushButton#primary:hover{background:#dfe6f2}QPushButton:disabled{color:#5b6270;background:rgba(255,255,255,6);border-color:rgba(255,255,255,10)}QPushButton#theme{font-size:14px;border-radius:12px;background:#0d1017;border:1px solid rgba(255,255,255,16)}QPushButton#theme:hover{border-color:rgba(255,255,255,34)}QPushButton#theme:checked{background:rgba(91,156,240,30);border:1px solid #5b9cf0;color:#ffffff}"""
