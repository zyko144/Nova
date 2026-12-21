import hashlib,json,re,subprocess,sys,time
from pathlib import Path
from urllib.parse import urlsplit
from PySide6.QtCore import Qt,QTimer,QUrl,Signal,QObject,QSize
from PySide6.QtNetwork import QNetworkAccessManager,QNetworkRequest,QNetworkReply
from PySide6.QtGui import QPainter,QColor
from ui import ink
from PySide6.QtWidgets import QFrame,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QApplication,QPlainTextEdit
from ui import NovaDialog,generated_icon
from menus import menu_icon
from version import VERSION,REPOSITORY,RELEASE_ASSET

def version_tuple(value):
    match=re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)',value)
    return tuple(map(int,match.groups())) if match else None

def release_asset(release):
    if release.get('draft') or release.get('prerelease') or version_tuple(release.get('tag_name','')) is None:return None
    for item in release.get('assets',[]):
        url=urlsplit(item.get('browser_download_url',''));digest=item.get('digest','')
        if item.get('name')==RELEASE_ASSET and url.scheme=='https' and url.netloc=='github.com' and url.path.startswith('/'+REPOSITORY+'/releases/download/') and re.fullmatch(r'sha256:[0-9a-fA-F]{64}',digest) and type(item.get('size'))==int and 0<item['size']<1500*1024*1024:
            return item
    return None

_mascot=None
def mascot_pixmap():
    """Idea 44: Nova's mascot greets finished downloads (scaled once, cached)."""
    global _mascot
    if _mascot is None:
        from PySide6.QtGui import QPixmap
        from pathlib import Path as _P
        image=QPixmap(str(_P(__file__).parent/'assets'/'nova-mascot.png'))
        _mascot=image.scaled(34,34,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation) if not image.isNull() else image
    return _mascot

class UpdateToast(QFrame):
    """Nova notification card: neon outline, a violet light passing behind the
    text, an auto-dismiss bar and short slide/fade transitions."""
    closed=Signal()
    LIFETIME=8000
    def __init__(self,browser,title,message,callback=None,action_text='Voir la mise à jour',symbol='download',silent=False,mascot=False):
        super().__init__(browser,Qt.WindowType.Tool|Qt.WindowType.FramelessWindowHint|Qt.WindowType.WindowDoesNotAcceptFocus);self.browser=browser;self._closed_sent=False;self.silent=silent;self._dismissing=False
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating);self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        private=bool(browser.private);self.private=private
        style='QFrame{background:transparent;border:0}QLabel{color:#cbbfdc;border:0;background:transparent;font-size:13px}QPushButton{background:#2a1740;color:#f2e9fd;border:1px solid #4d2d6e;border-radius:9px;padding:7px 14px;font-size:12px;font-weight:600}QPushButton:hover{background:#3a2058;border-color:#8b5ad6}'
        from ui import styled
        self.setStyleSheet(styled(style,browser))
        self.setFixedWidth(404);layout=QVBoxLayout(self);layout.setContentsMargins(32,28,30,32);layout.setSpacing(9)
        row=QHBoxLayout();row.setSpacing(12)
        badge=QLabel();badge.setFixedSize(36,36);badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setPixmap(mascot_pixmap() if mascot and not private and not mascot_pixmap().isNull() else menu_icon(symbol,22,'#d0d0d4' if private else ink(browser,'#efe2ff').name()).pixmap(22,22));self.badge=badge;row.addWidget(badge,0,Qt.AlignmentFlag.AlignTop)
        texts=QVBoxLayout();texts.setSpacing(4)
        heading=QLabel(title);heading.setTextFormat(Qt.TextFormat.PlainText);heading.setStyleSheet(styled('font-weight:600;color:#fbf6ff;font-size:15px',browser));heading.ensurePolished();heading.setToolTip(title);heading.setText(heading.fontMetrics().elidedText(title,Qt.TextElideMode.ElideRight,250));heading.setMinimumWidth(0);texts.addWidget(heading)
        label=QLabel(message);label.setTextFormat(Qt.TextFormat.PlainText);label.setWordWrap(True);texts.addWidget(label)
        row.addLayout(texts,1)
        close=QPushButton();close.setIcon(menu_icon('close',14,'#bbbbc2' if private else ink(browser,'#cdb8ea').name()));close.setIconSize(QSize(14,14));close.setToolTip('Fermer');close.setFixedSize(26,26);close.setStyleSheet('QPushButton{padding:0;background:transparent;border:0;border-radius:8px}QPushButton:hover{background:rgba(160,100,240,50)}');close.clicked.connect(self.dismiss);row.addWidget(close,0,Qt.AlignmentFlag.AlignTop);layout.addLayout(row)
        if callback:
            actions=QHBoxLayout();actions.setContentsMargins(48,4,0,0)
            button=QPushButton(action_text);button.setCursor(Qt.CursorShape.PointingHandCursor);button.clicked.connect(lambda:(callback(),self.dismiss()));actions.addWidget(button);actions.addStretch();layout.addLayout(actions)
        self._lifetime=None if callback else self.LIFETIME
        self._elapsed=0;self._born=time.monotonic();self._last=self._born
        self.frame_timer=QTimer(self);self.frame_timer.setInterval(40);self.frame_timer.timeout.connect(self.frame)
        if self._lifetime:QTimer.singleShot(self._lifetime+400,self._fallback_close)
        self.adjustSize();self.reposition(browser);self.show()
    def _fallback_close(self):
        # Safety net when animations are off (no frame timer running).
        if not self.frame_timer.isActive() and not self.underMouse():self.dismiss()
        elif not self.frame_timer.isActive():QTimer.singleShot(1500,self._fallback_close)
    def frame(self):
        now=time.monotonic()
        if self._lifetime and not self.underMouse():self._elapsed+=int((now-self._last)*1000)
        self._last=now
        if self._lifetime and self._elapsed>=self._lifetime:self.dismiss();return
        self.update()
    def progress(self):
        return min(1.0,self._elapsed/self._lifetime) if self._lifetime else 0.0
    def paintEvent(self,event):
        from glow import accent,tint,lighter,blob
        from PySide6.QtCore import QRectF,QPointF
        from PySide6.QtGui import QPainterPath,QLinearGradient,QPen,QBrush
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color=accent(self.browser)
        card=QRectF(self.rect()).adjusted(14,12,-14,-16);path=QPainterPath();path.addRoundedRect(card,16,16)
        glow=tint(color,1)
        for step in range(12,0,-1):
            # soft accent halo around the card (static, like a coloured box-shadow)
            alpha=(4 if self.private else 9)*(13-step)/12
            painter.setPen(QPen(tint(color,alpha),step*1.1));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawRoundedRect(card.translated(0,2),16+step*.5,16+step*.5)
        fill=QLinearGradient(card.topLeft(),card.bottomLeft())
        fill.setColorAt(0,ink(self.browser,'#202024' if self.private else '#1a1326'));fill.setColorAt(1,ink(self.browser,'#18181b' if self.private else '#130e1d'))
        painter.fillPath(path,fill);painter.save();painter.setClipPath(path)
        blob(painter,QPointF(card.left()+40,card.top()-10),130,color,22 if self.private else 50)
        top=QLinearGradient(card.topLeft(),card.topRight());top.setColorAt(0,tint(color,0));top.setColorAt(.5,tint(lighter(color,150),120 if not self.private else 60));top.setColorAt(1,tint(color,0))
        painter.setPen(QPen(QBrush(top),1));painter.drawLine(QPointF(card.left()+30,card.top()+.5),QPointF(card.right()-30,card.top()+.5))
        if self._lifetime:
            bar=QRectF(card.left(),card.bottom()-2.5,card.width()*(1-self.progress()),2.5)
            painter.fillRect(bar,tint(lighter(color,120),170))
        painter.restore()
        painter.setPen(QPen(tint(lighter(color,130),50 if self.private else 85),1));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawRoundedRect(card,16,16)
        b=self.badge.geometry();center=QPointF(b.center())
        painter.setPen(QPen(tint(lighter(color,130),90),1));painter.setBrush(tint(color,40 if not self.private else 25));painter.drawEllipse(center,18,18)
    def showEvent(self,event):
        super().showEvent(event)
        from notification_effects import enter
        enter(self,self.browser)
        from glow import animated
        if animated(self.browser) and self._lifetime:self._last=time.monotonic();self.frame_timer.start()
    def dismiss(self):
        if self._dismissing:return
        self._dismissing=True;self.frame_timer.stop()
        from notification_effects import leave
        if not leave(self,self.browser,self.close):self.close()
    def closeEvent(self,event):
        self.frame_timer.stop()
        if not self._closed_sent:self._closed_sent=True;self.closed.emit()
        super().closeEvent(event)
    def reposition(self,browser):
        area=browser.screen().availableGeometry();point=area.bottomRight() if browser.isMinimized() else browser.mapToGlobal(browser.rect().bottomRight());self.move(max(area.left()+2,min(area.right()-self.width()-2,point.x()-self.width()-8)),max(area.top()+2,min(area.bottom()-self.height()-2,point.y()-self.height()-6)))

class Updater(QObject):
    statusChanged=Signal(str)
    def __init__(self,browser):
        super().__init__(browser);self.browser=browser;self.network=QNetworkAccessManager(self);self.available=None;self.busy=False;self.checked_at=0.;self.etag=b'';self.notified='';self.toast=None;self.archive=None
        self.directory=browser.root/'updates';self.directory.mkdir(exist_ok=True)
        self.timer=QTimer(self);self.timer.setInterval(300000);self.timer.timeout.connect(self.check)
        if not browser.private and QApplication.applicationName()=='NovaBrowser':
            self.timer.start();QTimer.singleShot(1500,self.startup)
            QApplication.instance().applicationStateChanged.connect(self.focused)
    def startup(self):
        result=self.directory/'update-result.json'
        if result.exists():
            try:
                value=json.loads(result.read_text(encoding='utf-8-sig'));result.unlink()
                self.notify('Mise à jour installée' if value.get('success') else 'Mise à jour interrompue',value.get('message','Nova est prêt.'))
            except (OSError,ValueError):pass
        previous=self.browser.data.get('last_version')
        if previous and previous!=VERSION:self.notify('Nova a été mis à jour',f'La version {VERSION} est installée.')
        self.browser.data['last_version']=VERSION;self.browser.save();self.check()
    def focused(self,state):
        if state==Qt.ApplicationState.ApplicationActive and time.monotonic()-self.checked_at>60:self.check()
    # 4.7: Nova stays quiet. Only site notifications, crash recovery and failed actions are shown.
    KEEP={'Installation impossible','Fichier introuvable','Capture impossible','Nova s’est fermé de façon inattendue'}
    def notify(self,title,message,callback=None,action_text='Voir la mise à jour',symbol='download',silent=False,mascot=False,site=False):
        if getattr(self.browser,'_private_locked',False):return
        if not site and title not in self.KEEP:return
        if self.browser.presentation and title!='Mode présentation':return
        if self.toast:
            try:self.toast.close()
            except RuntimeError:pass
        self.toast=UpdateToast(self.browser,title,message,callback,action_text,symbol,silent,mascot);return self.toast
    def check(self,manual=False):
        if self.busy:return
        self.busy=True;self.checked_at=time.monotonic();self.statusChanged.emit('Recherche de mises à jour…')
        request=QNetworkRequest(QUrl('https://api.github.com/repos/'+REPOSITORY+'/releases/latest'));request.setRawHeader(b'User-Agent',('NovaBrowser/'+VERSION).encode());request.setRawHeader(b'Accept',b'application/vnd.github+json');request.setTransferTimeout(15000)
        if self.etag:request.setRawHeader(b'If-None-Match',self.etag)
        reply=self.network.get(request)
        def finished():
            self.busy=False;status=reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
            try:
                if status==304:
                    if self.available:
                        self.statusChanged.emit('Version '+self.available['tag_name']+' disponible.')
                        if manual:self.details()
                    else:self.statusChanged.emit('Nova '+VERSION+' est à jour.')
                    return
                if status==404:self.statusChanged.emit('Aucune version publiée sur GitHub pour le moment.');return
                if status!=200:self.statusChanged.emit('Vérification indisponible. Réessayez plus tard.');return
                raw=bytes(reply.readAll())
                if len(raw)>2*1024*1024:raise ValueError()
                release=json.loads(raw);remote=version_tuple(release.get('tag_name',''))
                self.etag=bytes(reply.rawHeader('ETag'))
                if remote and remote>version_tuple(VERSION) and not release.get('prerelease') and not release.get('draft'):
                    self.available=release;tag=release['tag_name'];self.statusChanged.emit('Version '+tag+' disponible.')
                    if tag!=self.notified:
                        self.notified=tag
                        asset=release_asset(release)
                        if asset and not manual and self.browser.data['preferences'].get('auto_update',True) and getattr(sys,'frozen',False):
                            # Point 29: download and verify quietly, install when Nova closes.
                            self.silent=True;self.download(asset)
                        else:self.notify('Nouvelle version disponible','Nova '+tag+' est prêt à télécharger.',self.details)
                    if manual:self.details()
                else:self.statusChanged.emit('Nova '+VERSION+' est à jour.')
            except (ValueError,TypeError,KeyError):self.statusChanged.emit('Réponse GitHub invalide.')
            finally:reply.deleteLater()
        reply.finished.connect(finished)
    def details(self):
        if not self.available:return
        release=self.available;dialog=NovaDialog(self.browser,'Mise à jour Nova',release.get('tag_name',''))
        notes=QPlainTextEdit();notes.setReadOnly(True);notes.setPlainText((release.get('body') or 'Améliorations et correctifs de Nova.')[:6000]);notes.setMaximumHeight(170);notes.setStyleSheet('background:#08050e;color:#cdbbdc;border:1px solid #32203f;border-radius:9px;padding:10px');dialog.body.addWidget(notes)
        asset=release_asset(release)
        if asset:
            button=QPushButton('Télécharger la mise à jour');button.setObjectName('primary');button.clicked.connect(lambda:(dialog.accept(),self.download(asset)));dialog.body.addWidget(button,0,Qt.AlignmentFlag.AlignRight)
        else:
            label=QLabel('Le paquet Windows vérifiable n’est pas encore disponible.');label.setWordWrap(True);dialog.body.addWidget(label)
        dialog.exec()
    def download(self,asset,verified=False):
        if self.busy:return
        if not verified:
            self.verify_release_signature(asset);return
        if getattr(self,'silent',False):
            class _Quiet:
                def progress(self,*a):pass
                def hide(self):pass
            self.overlay=_Quiet()
        else:
            from update_overlay import UpdateOverlay
            current=getattr(self,'overlay',None)
            self.overlay=current if isinstance(current,UpdateOverlay) else UpdateOverlay(self.browser)
        self.overlay.progress(0,'Téléchargement sécurisé')
        self.busy=True;self.statusChanged.emit('Téléchargement de la mise à jour…')
        version=self.available['tag_name'].lstrip('v');path=self.directory/('Nova-'+version+'.zip.part')
        try:handle=path.open('wb')
        except OSError:self.busy=False;self.overlay.hide();self.statusChanged.emit('Impossible de créer le fichier de mise à jour.');return
        digest=hashlib.sha256();received=0;last_progress=-1;write_failed=False
        request=QNetworkRequest(QUrl(asset['browser_download_url']));request.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,QNetworkRequest.RedirectPolicy.NoLessSafeRedirectPolicy);request.setTransferTimeout(60000)
        reply=self.network.get(request)
        def read():
            nonlocal received,last_progress,write_failed
            data=bytes(reply.readAll());received+=len(data)
            if received>asset['size']:reply.abort();return
            try:handle.write(data);digest.update(data)
            except OSError:write_failed=True;reply.abort();return
            progress=int(received*100/asset['size'])
            if progress!=last_progress:last_progress=progress;self.overlay.progress(progress,'Téléchargement sécurisé');self.statusChanged.emit(f'Téléchargement : {progress} %')
        def finished():
            read();handle.close();self.busy=False
            valid=not write_failed and reply.error()==QNetworkReply.NetworkError.NoError and received==asset['size'] and digest.hexdigest().lower()==asset['digest'].split(':')[1].lower()
            reply.deleteLater()
            if not valid:
                self.overlay.hide();path.unlink(missing_ok=True);self.statusChanged.emit('Téléchargement incomplet ou intégrité non vérifiée. Installation annulée.');return
            final=path.with_suffix('');path.replace(final);self.archive=(final,digest.hexdigest(),version);self.statusChanged.emit('Mise à jour vérifiée, prête à installer.');self.overlay.progress(100,'Installation et redémarrage')
            if getattr(self,'silent',False):
                self.silent=False;self.install_on_exit=True
                self.notify('Mise à jour prête','Nova '+version+' sera installé à la fermeture.',self.install,action_text='Redémarrer maintenant',symbol='download')
            else:QTimer.singleShot(0,self.install)
        reply.readyRead.connect(read);reply.finished.connect(finished)
    def verify_release_signature(self,asset):
        manifest=next((x for x in self.available.get('assets',[]) if x.get('name')=='NOVA-UPDATE.json'),None)
        url=urlsplit(manifest.get('browser_download_url','') if manifest else '')
        prefix='/'+REPOSITORY+'/releases/download/'+self.available['tag_name']+'/'
        if not manifest or url.scheme!='https' or url.netloc!='github.com' or not url.path.startswith(prefix):
            self.statusChanged.emit('Signature de mise à jour absente. Installation annulée.');return
        self.busy=True;self.statusChanged.emit('Vérification de la signature Nova…')
        request=QNetworkRequest(QUrl(manifest['browser_download_url']));request.setTransferTimeout(15000);request.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,QNetworkRequest.RedirectPolicy.NoLessSafeRedirectPolicy)
        reply=self.network.get(request)
        def done():
            self.busy=False
            try:
                from update_signature import verify_manifest
                raw=bytes(reply.readAll())
                if reply.error()!=QNetworkReply.NetworkError.NoError or len(raw)>4096 or not verify_manifest(json.loads(raw),asset,self.available['tag_name']):raise ValueError()
                self.download(asset,True)
            except (ValueError,TypeError,KeyError):self.statusChanged.emit('Signature Nova invalide. Installation bloquée.')
            finally:reply.deleteLater()
        reply.finished.connect(done)
    def install_prompt(self):
        if not self.archive:return
        dialog=NovaDialog(self.browser,'Mise à jour prête','Nova va se fermer, installer la nouvelle version et redémarrer. Vos profils et données sont conservés.')
        button=QPushButton('Installer et redémarrer');button.setObjectName('primary');button.clicked.connect(lambda:(dialog.accept(),self.install()));dialog.body.addWidget(button,0,Qt.AlignmentFlag.AlignRight);dialog.exec()
    def install(self,no_restart=False):
        if not self.archive or not getattr(sys,'frozen',False):self.statusChanged.emit('Installation automatique disponible dans l’exécutable Windows.');return
        archive,digest,version=self.archive
        helper=Path(__file__).parent/'update-install.ps1'
        if not helper.exists():self.statusChanged.emit('Assistant d’installation absent.');return
        import os
        # Copy helper out of the installation directory before that directory is moved.
        script=self.directory/'install.ps1'
        try:
            script.write_bytes(helper.read_text(encoding='utf-8-sig').encode('utf-8-sig'))
        except OSError:
            self.install_failed('Impossible de préparer le script de mise à jour.')
            return
        try:
            installer=subprocess.Popen(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(script),'-Archive',str(archive),'-Sha256',digest,'-InstallPath',str(Path(sys.executable).parent),'-ParentPid',str(os.getpid()),'-Version',version,'-StatePath',str(self.directory)]+(['-NoRestart'] if no_restart else [])+[],cwd=self.directory,creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError:
            self.install_failed('Impossible de démarrer l’installation.')
            return
        self.install_on_exit=False
        if no_restart:return
        other_windows=[window for window in QApplication.topLevelWidgets()
                       if isinstance(window,type(self.browser)) and window is not self.browser and window.isVisible()]
        if not all(window.close() for window in [*other_windows,self.browser]):
            # The helper is waiting for Nova to exit, so cancellation is still safe.
            installer.terminate()
            self.install_failed('Mise à jour reportée. Vos onglets sont encore ouverts.')
    def install_failed(self,message):
        if getattr(self,'overlay',None):self.overlay.hide()
        self.statusChanged.emit(message)
        self.notify('Mise à jour Nova',message)
