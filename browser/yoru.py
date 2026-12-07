"""Native watch-together: exchange playback commands, never video or cookies."""
import json,math,os,re,time,sys,ctypes
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from PySide6.QtCore import QObject,QTimer,QUrl,Qt,QPropertyAnimation,QEasingCurve
from PySide6.QtGui import QAction,QColor,QFont,QPainter,QPainterPath,QLinearGradient,QPixmap
from PySide6.QtNetwork import QNetworkAccessManager,QNetworkReply,QNetworkRequest
from PySide6.QtWidgets import QDockWidget,QDialog,QScrollArea,QWidget,QVBoxLayout,QApplication,QLabel,QLineEdit,QPushButton,QHBoxLayout,QGraphicsDropShadowEffect,QGraphicsOpacityEffect
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEnginePage,QWebEngineSettings
from media_view import MediaView
from motion import enabled as motion_enabled, fade_popup
from yoru_platforms import media_url,same_media

ORIGIN='https://yoru.sellup.workers.dev'
CLIENT_VERSION='1.4.0'
LEGACY_ORIGIN='https://yoru-watch-together-noam.saleem-vibra.chatgpt.site'
PROBE=(Path(__file__).parent/'yoru_media.js').read_text(encoding='utf-8')

def room_link(value):
    try:
        url=urlsplit(value.strip());origin=f'{url.scheme}://{url.netloc}'
        allowed=origin in (ORIGIN,LEGACY_ORIGIN) or origin in ('http://localhost:4173','http://127.0.0.1:4173')
        room=parse_qs(url.query).get('room',[''])[0]
        if allowed and not url.username and re.fullmatch(r'[a-f0-9-]{36}',room):return origin,room
    except (ValueError,AttributeError):pass
    return None

def playback_target(room,server_time,elapsed=0):
    position=float(room.get('position',0));updated=float(room.get('updated',server_time))
    value=position+max(0,(server_time-updated)/1000+elapsed) if room.get('playing') else position
    return max(0,min(86400,value)) if math.isfinite(value) else 0

def sync_issue(sample,state,target):
    if sample.get('blocked') and state.get('playing'):return 'La lecture est bloquée. Clique sur Synchroniser cet onglet, puis sur Lecture si le navigateur le demande.'
    if sample.get('ready',4)<3:return 'Le lecteur charge encore. Lance le film, puis clique sur Synchroniser cet onglet.'
    if bool(sample.get('paused'))==bool(state.get('playing')):return 'Lecture ou pause différente : clique sur Synchroniser cet onglet pour rejoindre la soirée.'
    if abs(float(sample.get('position',target))-target)>1.5:return 'Le film est décalé. Clique sur Synchroniser cet onglet pour retrouver le passage de la soirée.'
    return None

def episode_url(value):
    try:
        url=urlsplit(value)
        if url.scheme=='https' and url.hostname in ('neocine.xyz','www.neocine.xyz') and not url.username and not url.password and re.fullmatch(r'/player/(tv|series)/[0-9]+/[0-9]+/[0-9]+/?',url.path):return 'https://'+url.hostname+url.path.rstrip('/')
    except (ValueError,TypeError):pass
    return None

class GlassPanel(QWidget):
    def __init__(self,browser):
        super().__init__()
        self.browser=browser
        self.sweep=QTimer(self)
        self.sweep.setInterval(40)
        self.sweep.timeout.connect(self.update)
    def showEvent(self,event):
        if motion_enabled(self.browser):self.sweep.start()
        super().showEvent(event)
    def hideEvent(self,event):
        self.sweep.stop()
        super().hideEvent(event)
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path=QPainterPath();path.addRoundedRect(self.rect(),18,18);painter.setClipPath(path);painter.fillRect(self.rect(),QColor('#050505'))
        phase=(1-math.cos(time.monotonic()*math.pi/4))/2 if self.sweep.isActive() else .5
        x=-self.width()+phase*self.width()*3;gradient=QLinearGradient(x,0,x+self.width(),self.height());gradient.setColorAt(0,QColor(255,25,60,0));gradient.setColorAt(.5,QColor(255,25,60,int(40*math.sin(math.pi*phase)**2)));gradient.setColorAt(1,QColor(255,25,60,0));painter.fillRect(self.rect(),gradient)
        painter.end()

class SweepButton(QPushButton):
    def __init__(self,text):
        super().__init__(text);self.setMinimumHeight(46);self.animation=QTimer(self);self.animation.setInterval(40);self.animation.timeout.connect(self.update)
    def showEvent(self,event):
        # Only animate while visible and when animations are allowed (no idle CPU use).
        from glow import animated,find_browser
        if animated(find_browser(self)):self.animation.start()
        super().showEvent(event)
    def hideEvent(self,event):
        self.animation.stop();super().hideEvent(event)
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing);path=QPainterPath();path.addRoundedRect(self.rect().adjusted(1,1,-1,-1),13,13);painter.setClipPath(path);painter.fillRect(self.rect(),QColor('#08080b'))
        phase=(1-math.cos(time.monotonic()*math.pi/3))/2;x=-self.width()+phase*self.width()*3;gradient=QLinearGradient(x,0,x+self.width(),self.height());gradient.setColorAt(0,QColor(255,35,70,0));gradient.setColorAt(.5,QColor(255,35,70,int(65*math.sin(math.pi*phase)**2)));gradient.setColorAt(1,QColor(255,35,70,0));painter.fillRect(self.rect(),gradient);painter.setClipping(False);painter.setPen(QColor('#ff667f' if self.property('attention') else '#67303f'));painter.drawPath(path);painter.setPen(QColor('#fff5f8'));font=self.font();font.setBold(True);painter.setFont(font);painter.drawText(self.rect(),Qt.AlignmentFlag.AlignCenter,self.text());painter.end()

class TrailerDialog(QDialog):
    def paintEvent(self,event):
        painter=QPainter(self)
        painter.fillRect(self.rect(),QColor(8,4,8,212))


class Yoru(QObject):
    def __init__(self,browser):
        super().__init__(browser);self.browser=browser;self.room_view=None;self.video_view=None;self.frame=None;self.state=None;self.host=False;self.last_sample=None;self.last_state=0;self.read_busy=False;self.last_chat='';self.binding=False;self.generation=0
        self.command_busy=False;self.command_started=0;self.sync_alert=False;self.issue_since=None;self.last_alert=0;self.sync_grace_until=0;self.good_samples=0;self.last_player_seen=time.monotonic();self.shared_episode=None;self.episode_pending=None;self.episode_retry_at=0;self.event_cursor=None;self.end_prompt_source=None;self.recovering=False;self.rtt_samples=[];self.pending_action=None;self.last_client_status=0;self.last_sample_data={};self.cinema_mode=False;self.connected_at=0
        self.timer=QTimer(self);self.timer.setInterval(150);self.timer.timeout.connect(self.tick)
        self.dock=QDockWidget('YORU · Ensemble',browser);self.dock.setObjectName('yoruDock');self.dock.setAllowedAreas(Qt.DockWidgetArea.RightDockWidgetArea);self.dock.setMinimumWidth(290);self.dock.setMaximumWidth(360)
        panel=GlassPanel(browser);panel.setFont(QFont('Segoe UI',10));panel.setObjectName('yoruPanel');layout=QVBoxLayout(panel);layout.setContentsMargins(17,16,17,18);layout.setSpacing(11)
        logo=QLabel('YORU');logo.setObjectName('yoruLogo')
        self.status=QLabel('Rejoins ta soirée pour commencer.');self.status.setWordWrap(True);self.status.setAccessibleName('État de YORU');layout.addWidget(self.status)
        self.readers=QLabel('');self.readers.setTextFormat(Qt.TextFormat.PlainText);self.readers.setWordWrap(True);self.readers.setStyleSheet('color:#c2b8c8;font-size:12px;line-height:1.5');layout.addWidget(self.readers)
        self.diagnostic=QLabel('');self.diagnostic.setWordWrap(True);self.diagnostic.setStyleSheet('color:#f398ab;background:#11090e;border-radius:10px;padding:10px;font-size:12px');self.diagnostic.hide();layout.addWidget(self.diagnostic)
        self.retry_button=QPushButton('Rechercher le lecteur');self.retry_button.clicked.connect(self.retry_player);self.retry_button.hide();layout.addWidget(self.retry_button)
        self.linkbox=QWidget();links=QVBoxLayout(self.linkbox);links.setContentsMargins(0,0,0,0);links.setSpacing(10)
        self.site_button=QPushButton('Créer ou rejoindre ma soirée');self.site_button.setObjectName('primary');self.site_button.clicked.connect(self.open_site);links.addWidget(self.site_button)
        label=QLabel('Ou rejoins tes amis avec leur lien');label.setObjectName('muted');label.setWordWrap(True);links.addWidget(label)
        self.link=QLineEdit();self.link.setPlaceholderText('Colle ton lien YORU');self.link.setAccessibleName('Lien du salon YORU');links.addWidget(self.link)
        join=QPushButton('Rejoindre la soirée');join.clicked.connect(self.connect_room);links.addWidget(join);layout.addWidget(self.linkbox)
        self.attach_button=SweepButton('Synchroniser cet onglet');self.attach_button.setObjectName('primary');self.attach_button.clicked.connect(self.primary_action);self.attach_button.hide();layout.addWidget(self.attach_button)
        self.next_hint=QLabel();self.next_hint.setWordWrap(True);self.next_hint.setStyleSheet('background:#0d0b10;color:#d4c2cf;border:1px solid #32232d;border-radius:12px;padding:12px;font-size:12px');self.next_hint.hide();layout.addWidget(self.next_hint)
        help_button=QPushButton('Mes amis et invitations');help_button.clicked.connect(self.open_site);layout.addWidget(help_button)
        self.trailer_card=QWidget()
        self.trailer_layout=QVBoxLayout(self.trailer_card)
        self.trailer_layout.setContentsMargins(0,0,0,0)
        self.trailer_button=SweepButton('▶ Bande-annonce')
        self.trailer_button.clicked.connect(self.play_trailer)
        self.trailer_layout.addWidget(self.trailer_button)
        self.trailer_card.hide()
        layout.addWidget(self.trailer_card)
        self.trailer_popup=None
        self.trailer_title=''
        self.trailer_poster=''
        self.trailer_offered=set()
        self.trailer_key=None
        self.trailer_id=''
        self.trailer_timer=QTimer(self)
        self.trailer_timer.timeout.connect(self.refresh_trailer)
        self.trailer_timer.start(500)
        layout.addStretch()
        self.leave_button=QPushButton('Quitter la soirée');self.leave_button.setObjectName('textButton');self.leave_button.clicked.connect(self.leave_room);self.leave_button.hide();layout.addWidget(self.leave_button)
        panel.setStyleSheet("""QWidget#yoruPanel{background:#0d0d0f;color:#f5f5f5}QLabel{color:#ddd9df;background:transparent;font-size:14px}QLabel#yoruLogo{color:#ff3346;font-size:27px;font-weight:800}QLabel#yoruHeading{font-size:27px;font-weight:750;color:#f7f5f8}QLabel#muted{color:#8c8994;font-size:12px}QLabel#sectionLabel{font-size:11px;font-weight:600;color:#aaa3af;padding-top:12px}QPushButton{background:#1b191f;color:#e6e1ea;border:1px solid #3b343e;border-radius:9px;padding:11px;font-size:14px;font-weight:600}QPushButton:hover{background:#2b242e}QPushButton#primary{background:#ff2e40;border:0;color:white}QPushButton#primary:hover{background:#e82536}QPushButton#textButton{background:transparent;border:0;color:#a69cab;padding:6px}QLineEdit,QPlainTextEdit{background:#141217;color:#f7f1fa;border:1px solid #38313d;border-radius:9px;padding:11px;min-width:0;font-size:14px}QPlainTextEdit{font-size:13px}""")
        close_row=QHBoxLayout()
        close_row.addWidget(logo,1)
        close_button=QPushButton('×')
        close_button.setAccessibleName('Fermer le panneau YORU')
        close_button.setToolTip('Fermer le panneau')
        close_button.setCursor(Qt.CursorShape.PointingHandCursor)
        close_button.setFixedSize(32,32)
        close_button.setStyleSheet('QPushButton{background:#1b1218;border:1px solid #42222e;border-radius:10px;color:#f4d8e0;padding:0;font-size:21px;font-weight:400} QPushButton:hover,QPushButton:focus{background:#411826;border-color:#ee5277;color:white} QPushButton:pressed{background:#601c31}')
        close_button.clicked.connect(self.dock.hide)
        close_row.addWidget(close_button)
        layout.insertLayout(0,close_row)
        panel.setStyleSheet(panel.styleSheet()+"QWidget#yoruPanel{background:transparent;border:1px solid #3b1b24;border-radius:18px}QLabel#yoruLogo{font-size:23px}QLabel{font-size:13px}QPushButton{background:#171316;border:1px solid #3b2730;border-radius:10px;padding:10px;font-size:13px}QPushButton#primary{background:#e52a43;border:1px solid #ff657c;border-radius:10px}")
        logo.setStyleSheet('font-size:27px;font-weight:900;color:#ff496b')
        logo_opacity=QGraphicsOpacityEffect(logo)
        logo_opacity.setOpacity(1)
        logo.setGraphicsEffect(logo_opacity)
        self.logo_intro=QPropertyAnimation(logo_opacity,b'opacity',logo)
        self.logo_intro.setDuration(240)
        self.logo_intro.setStartValue(.35)
        self.logo_intro.setEndValue(1.0)
        self.logo_intro.setEasingCurve(QEasingCurve.Type.OutCubic)
        wrapper=QWidget()
        wrapper.setStyleSheet('background:#09090b')
        wrap=QVBoxLayout(wrapper)
        wrap.setContentsMargins(10,14,10,14)
        wrap.addWidget(panel)
        wrap.addStretch()
        scroll=QScrollArea()
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(wrapper)
        scroll.setStyleSheet('QScrollBar:vertical{background:#09090b;width:5px} QScrollBar::handle:vertical{background:#582538;border-radius:2px;min-height:20px} QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}')
        self.dock.setTitleBarWidget(QWidget());self.dock.setWidget(scroll);browser.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea,self.dock)
        self.dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures);self.dock.setFloating(False);self.dock.setMinimumWidth(276);self.dock.setMaximumWidth(310);self.dock.hide()
        self.dock.visibilityChanged.connect(lambda shown:self.logo_intro.start() if shown and motion_enabled(browser) else None)
        action=QAction('YORU · Regarder ensemble',browser);action.setShortcut('Ctrl+Shift+Y');action.triggered.connect(self.show);browser.addAction(action);self.action=action;browser.bar.addAction(action)
        QTimer.singleShot(1800,self.offer_reconnect)
    def refresh_trailer(self):
        view=self.browser.current()
        info=getattr(view,'trailer_info',None)
        if not isinstance(info,dict):info={}
        video_id=info.get('id','') if isinstance(view,MediaView) and info.get('url')==view.url().toString() else ''
        if not isinstance(video_id,str) or not re.fullmatch(r'[A-Za-z0-9_-]{11}',video_id):
            video_id=''
        key=(id(view),info.get('url'),video_id) if video_id else None
        self.trailer_poster=info.get('poster','') if key else ''
        if key!=self.trailer_key:
            self.trailer_key=key
            self.trailer_id=video_id
            self.trailer_title=str(info.get('title',''))[:120]
            if self.trailer_popup:self.trailer_popup.reject()
            self.trailer_card.setVisible(bool(video_id))
        if (key and key not in self.trailer_offered and not self.trailer_popup
                and self.browser.isActiveWindow() and not self.browser.address.hasFocus()
                and not QApplication.activeModalWidget()):
            if len(self.trailer_offered)>=200:self.trailer_offered.clear()
            self.trailer_offered.add(key)
            self.offer_trailer(self.trailer_title)

    def trailer_dialog(self, *, invitation=False):
        popup=TrailerDialog(self.browser,Qt.WindowType.FramelessWindowHint|Qt.WindowType.Dialog)
        popup.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        popup.setWindowModality(Qt.WindowModality.WindowModal)
        popup.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        popup.setGeometry(self.browser.frameGeometry())
        shade=QVBoxLayout(popup)
        shade.setContentsMargins(22,22,22,22)
        shade.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card=GlassPanel(self.browser)
        card.setObjectName('trailerDialogCard')
        card.setStyleSheet("""
            QWidget#trailerDialogCard{border:1px solid #9a263d;border-radius:20px}
            QLabel{color:#fff;background:transparent}
            QPushButton{color:white;background:#211117;border:1px solid #753047;
                        border-radius:10px;padding:12px 20px;font-weight:650}
            QPushButton#watchTrailer{background:#d5193a;border-color:#ff4562}
            QPushButton:hover{border-color:#ff607b}
        """)
        if invitation:
            size=min(416,max(260,min(self.browser.width(),self.browser.height())-44))
            card.setFixedSize(size,size)
        else:
            card.setFixedWidth(min(860,max(320,self.browser.width()-80)))
        body=QVBoxLayout(card)
        body.setContentsMargins(24,22,24,24)
        shade.addWidget(card)
        self.trailer_popup=popup
        def finished():
            if self.trailer_popup is popup:self.trailer_popup=None
        popup.finished.connect(finished)
        return popup,body

    def offer_trailer(self,title):
        popup,body=self.trailer_dialog(invitation=True)
        body.addStretch()
        heading=QLabel('Voir la bande-annonce ?')
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading.setWordWrap(True)
        heading.setStyleSheet('font-size:28px;font-weight:800;color:#fff4f7')
        body.addWidget(heading)
        body.addSpacing(14)
        film=QHBoxLayout()
        film.setSpacing(16)
        cover=QLabel('▶')
        cover.setFixedSize(72,104)
        cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cover.setStyleSheet('color:#ff6583;background:#26111a;border:1px solid #562639;border-radius:9px')
        film.addWidget(cover)
        caption=QLabel(title or 'Bande-annonce')
        caption.setTextFormat(Qt.TextFormat.PlainText)
        caption.setWordWrap(True)
        caption.setStyleSheet('color:#f0d7e0;font-size:17px;font-weight:650')
        film.addWidget(caption,1)
        body.addLayout(film)
        self.load_trailer_cover(popup,cover)
        body.addStretch()
        buttons=QHBoxLayout()
        later=QPushButton('Plus tard')
        later.clicked.connect(popup.reject)
        accept=QPushButton('Oui, voir')
        accept.setObjectName('watchTrailer')
        accept.setDefault(True)
        def watch():
            popup.accept()
            self.play_trailer()
        accept.clicked.connect(watch)
        buttons.addWidget(later)
        buttons.addWidget(accept)
        body.addLayout(buttons)
        popup.open()
        fade_popup(popup,self.browser)

    def load_trailer_cover(self,popup,cover):
        poster=self.trailer_poster
        urls=[]
        if isinstance(poster,str) and re.fullmatch(r'[A-Za-z0-9_-]{1,90}\.(?:jpg|jpeg|png|webp)',poster,re.I):
            urls.append('https://image.tmdb.org/t/p/w185/'+poster)
        if re.fullmatch(r'[A-Za-z0-9_-]{11}',self.trailer_id):
            urls.append('https://i.ytimg.com/vi/'+self.trailer_id+'/mqdefault.jpg')
        manager=QNetworkAccessManager(popup)
        manager.setRedirectPolicy(QNetworkRequest.RedirectPolicy.ManualRedirectPolicy)
        def fetch(index):
            if index>=len(urls) or self.trailer_popup is not popup:return
            request=QNetworkRequest(QUrl(urls[index]))
            request.setTransferTimeout(4000)
            reply=manager.get(request)
            def loaded():
                image=QPixmap()
                ok=reply.error()==QNetworkReply.NetworkError.NoError and image.loadFromData(reply.readAll())
                reply.deleteLater()
                if self.trailer_popup is not popup:return
                if ok:
                    cover.setPixmap(image.scaled(cover.size(),Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
                else:
                    fetch(index+1)
            reply.finished.connect(loaded)
        fetch(0)

    def play_trailer(self):
        if self.trailer_popup or not re.fullmatch(r'[A-Za-z0-9_-]{11}',self.trailer_id):return
        popup,body=self.trailer_dialog()
        header=QHBoxLayout()
        label=QLabel(self.trailer_title or 'Bande-annonce')
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        label.setStyleSheet('font-size:20px;font-weight:750')
        header.addWidget(label,1)
        close=QPushButton('Fermer')
        close.setAccessibleName('Fermer la bande-annonce')
        close.clicked.connect(popup.reject)
        header.addWidget(close)
        body.addLayout(header)
        player=QWebEngineView(popup)
        video_height=max(200,min((body.parentWidget().width()-48)*9//16,self.browser.height()-150))
        player.setFixedHeight(video_height)
        popup.finished.connect(lambda: player.setUrl(QUrl('about:blank')))
        player.settings().setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled,True)
        player.settings().setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture,False)
        player.settings().setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanOpenWindows,False)
        player.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls,False)
        def fullscreen(request):
            request.accept()
            if request.toggleOn():
                body.removeWidget(player)
                player.setMaximumHeight(16777215)
                player.setWindowFlag(Qt.WindowType.Window,True)
                player.showFullScreen()
            else:
                player.setWindowFlag(Qt.WindowType.Window,False)
                player.setFixedHeight(video_height)
                body.addWidget(player)
                player.showNormal()
        player.page().fullScreenRequested.connect(fullscreen)
        player.setHtml('<meta name="referrer" content="strict-origin-when-cross-origin"><body style="margin:0;background:#000"><iframe title="Bande-annonce" style="border:0;width:100%;height:100vh" allow="autoplay; fullscreen; encrypted-media" allowfullscreen src="https://www.youtube-nocookie.com/embed/'+self.trailer_id+'?autoplay=1"></iframe></body>',QUrl(ORIGIN+'/'))
        body.addWidget(player)
        popup.open()
        fade_popup(popup,self.browser)
    def last_room_path(self):
        if getattr(self.browser,'private',False) or not getattr(self.browser,'root',None):return None
        profile=re.sub(r'[^a-zA-Z0-9_-]','_',str(getattr(self.browser,'data',{}).get('active','default')))
        return Path(self.browser.root)/('yoru-last-'+profile+'.json')
    def offer_reconnect(self):
        if self.state:return
        path=self.last_room_path()
        if not path or not path.exists():return
        try:
            saved=json.loads(path.read_text(encoding='utf-8'));link=saved['link']
            if not room_link(link):return
        except (OSError,ValueError,KeyError):return
        card=SweepButton('Reprendre ma dernière soirée')
        card.setToolTip(str(saved.get('title','Ta soirée')))
        card.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.linkbox.layout().insertWidget(0,card)
        def resume():
            card.hide()
            self.recovering=True;self.link.setText(link);self.connect_room();self.present_panel()
        card.clicked.connect(resume)
    def session_action(self,action):
        if not self.state or not self.host:return
        body=json.dumps({'action':action,'source':self.state.get('source','')})
        self.room_script(f"const r=await fetch('/api/rooms/'+room+'/session-end',{{method:'POST',headers:{{'Content-Type':'application/json',Authorization:'Bearer '+token}},body:JSON.stringify({body})}});if(!r.ok)throw Error((await r.json()).error);")
    def open_end_card(self):
        if self.valid(self.room_view):self.browser.tabs.setCurrentWidget(self.room_view)
    def present_panel(self):
        self.dock.show();self.dock.raise_()
    def show(self):
        self.present_panel();view=self.browser.current()
        if isinstance(view,QWebEngineView) and room_link(view.url().toString()):self.link.setText(view.url().toString());self.connect_room()
        elif self.state and isinstance(view,(QWebEngineView,MediaView)) and view is not self.video_view:self.attach_current()
    def open_site(self):
        local_preview='--yoru-preview' in sys.argv or (getattr(sys,'frozen',False) and Path(sys.executable).stem=='NovaYoru')
        origin=getattr(self,'origin',None) or ORIGIN
        self.browser.new_tab(QUrl(origin));self.status.setText('Choisis ton pseudo sur le site, puis clique sur YORU pour rejoindre ta soirée.')
    def valid(self,view):
        from shiboken6 import isValid
        return view is not None and isValid(view) and self.browser.tabs.indexOf(view)>=0
    def connect_room(self):
        parsed=room_link(self.link.text())
        if not parsed:self.status.setText('Collez un lien de salon YORU valide.');return
        self.disconnect();self.origin,self.room=parsed
        for index in range(self.browser.tabs.count()):
            view=self.browser.tabs.widget(index)
            if isinstance(view,QWebEngineView) and room_link(view.url().toString())==parsed:self.room_view=view;break
        if self.room_view is None:self.room_view=self.browser.new_tab(QUrl(self.link.text()))
        self.connected_at=time.monotonic();self.navigation_until=self.connected_at+12;self.room_view._yoru_active=True;self.browser.resume_view(self.room_view);self.room_view.page().setLifecycleState(QWebEnginePage.LifecycleState.Active);self.timer.start();self.status.setText('Connexion à ta soirée…');self.tick()
    def room_script(self,body):
        if not self.valid(self.room_view) or room_link(self.room_view.url().toString())!=(getattr(self,'origin',None),getattr(self,'room',None)):return
        origin=json.dumps(self.origin);room=json.dumps(self.room)
        script=f"(async()=>{{if(location.origin!=={origin}||new URLSearchParams(location.search).get('room')!=={room})return;const room={room};const token=localStorage.getItem('yoru-host-'+room);const send=data=>window.__novaBridge?.message(JSON.stringify({{type:'yoru-native',...data}}));if(!window.__yoruNativeRequestListener){{window.__yoruNativeRequestListener=true;window.addEventListener('message',event=>{{if(event.source===window&&event.origin===location.origin&&event.data?.type==='yoru-native-request'&&['attach-film','sync'].includes(event.data.action))send({{request:event.data.action}})}})}}try{{{body}}}catch(e){{send({{error:String(e.message).slice(0,180)}})}}}})();"
        self.room_view.page().runJavaScript(script)
    def tick(self):
        if not self.valid(self.room_view):self.disconnect();return
        if room_link(self.room_view.url().toString())!=(getattr(self,'origin',None),getattr(self,'room',None)):
            if time.monotonic()<getattr(self,'navigation_until',0):return
            self.disconnect();return
        current=self.browser.current()
        if self.state and self.host and self.valid(self.video_view):
            episode=media_url(self.video_view.url().toString())
            if episode and not same_media(episode,self.state.get('source','')):
                if self.episode_pending!=episode and time.monotonic()>self.episode_retry_at:self.publish_episode(episode)
                return
        if self.state and self.is_film_view(current) and self.valid(self.video_view) and current is not self.video_view:
            self.monitor_sync('Cet onglet n’est pas relié à la soirée. Sélectionne Synchroniser cet onglet.');
        if self.valid(self.video_view) and time.monotonic()-self.last_player_seen>8:
            self.monitor_sync('Le lecteur ne répond pas encore. Lance le film, puis synchronise cet onglet.')
        if self.state and not self.valid(self.video_view) and isinstance(current,(QWebEngineView,MediaView)):
            url=current.url()
            if media_url(url.toString()) or same_media(url.toString(),self.state.get('source','')):self.attach_current();return
        if self.valid(self.video_view) and self.video_view is not self.browser.current() and getattr(self.browser,'_private_locked',False):return
        self.room_script("if(window.__yoruNativeFetching)return;window.__yoruNativeFetching=true;try{if(Date.now()-(window.__yoruHeartbeat||0)>5000){window.__yoruHeartbeat=Date.now();const member=localStorage.getItem('yoru-voter');if(member)void fetch('/api/rooms/'+room+'/presence',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({token:member,name:sessionStorage.getItem('yoru-name')||'Invité'})}).catch(()=>{});}const full=Date.now()-(window.__yoruNativeFull||0)>2000;const started=performance.now();const r=await fetch('/api/rooms/'+room+(full?'':'/playback'),{cache:'no-store',signal:AbortSignal.timeout(2500)});if(!r.ok)throw Error('Salon inaccessible : '+r.status);const d=await r.json();const rtt=performance.now()-started;if(!window.__yoruNativeState||d.room.revision>=window.__yoruNativeState.revision)window.__yoruNativeState=d.room;if(full)window.__yoruNativeFull=Date.now();send({room:d.room,serverTime:d.serverTime,rtt,host:!!token,full,events:d.events,readers:d.participants,minimumClientVersion:d.minimumClientVersion});}finally{window.__yoruNativeFetching=false;}")
        self.publish_client_status()
        if not self.valid(self.video_view) or self.read_busy:return
        if isinstance(self.video_view,QWebEngineView):self.video_view.page().setVisible(True);self.video_view.page().setLifecycleState(QWebEnginePage.LifecycleState.Active)
        self.read_busy=True;generation=self.generation
        if isinstance(self.video_view,MediaView):self.video_view.send('yoru-read',PROBE);QTimer.singleShot(2000,lambda:self.release_probe(generation));return
        frames=[self.video_view.page().mainFrame()]
        for frame in frames:
            if frame.isValid() and len(frames)<64:frames.extend(frame.children()[:64-len(frames)])
        pending=[len(frames)];samples=[]
        def done(frame,value):
            if generation!=self.generation:return
            try:
                sample=json.loads(value) if isinstance(value,str) else None
                if isinstance(sample,dict):samples.append((sample,frame))
            except (ValueError,TypeError):pass
            pending[0]-=1
            if not pending[0]:
                self.read_busy=False
                if samples:
                    sample,self.frame=max(samples,key=lambda item:item[0].get('area',0));self.sample(sample)
                else:self.status.setText('Onglet lié. Lancez le film pour détecter son lecteur.')
        for frame in frames:
            try:frame.runJavaScript(self.action_hook()+PROBE,0,lambda value,frame=frame:done(frame,value))
            except RuntimeError:done(frame,None)
    def release_probe(self,generation):
        if generation==self.generation:self.read_busy=False
    def action_hook(self):
        return "window.__novaYoruOnAction=action=>window.__novaBridge?.message(JSON.stringify({type:'yoru-native',playerAction:action}));"
    def accept_state(self,data):
        room=data.get('room')
        if not isinstance(room,dict) or room.get('id')!=getattr(self,'room',None):return False
        if self.state and int(room.get('revision',0))<int(self.state.get('revision',0)):return False
        try:rtt=max(0,min(5000,float(data.get('rtt',0))))
        except (TypeError,ValueError):rtt=0
        if rtt:self.rtt_samples=(self.rtt_samples+[rtt])[-12:]
        transit=min(self.rtt_samples)/2 if self.rtt_samples else 0
        self.state=room;self.server_time=float(data.get('serverTime',0))+transit;self.last_state=time.monotonic()
        return True
    def receive(self,view,data):
        if view is self.video_view and self.valid(view) and isinstance(data.get('playerAction'),dict):
            self.submit_action(data['playerAction']);return
        if data.get('action')=='connect' and self.valid(view) and room_link(view.url().toString()):
            if view is not self.room_view:self.link.setText(view.url().toString());self.connect_room();self.present_panel()
            return
        if view is not self.room_view or not self.valid(view) or room_link(view.url().toString())!=(self.origin,self.room):return
        if data.get('request') in ('attach-film','sync'):
            if data['request']=='sync':self.synchronise_current()
            else:self.primary_action(open_only=True)
            return
        if data.get('syncAck'):
            if self.accept_state(data):self.handle_shared_sync()
            if data.get('error'):self.status.setText(str(data['error']))
            return
        if data.get('episodeAck'):
            self.episode_pending=None;self.episode_retry_at=time.monotonic()+3
            if isinstance(data.get('room'),dict):
                self.accept_state(data);self.last_action=0;self.shared_episode=media_url(self.state.get('source','')) or ''
            if data.get('error'):self.status.setText(str(data['error']))
            return
        if data.get('commandAck'):
            self.command_busy=False
            self.accept_state(data)
            if data.get('error'):self.resync_pending=True;self.status.setText(str(data['error']))
            pending=self.pending_action;self.pending_action=None
            if pending and not self.shared_sync_waiting():self.submit_action(pending)
            return
        if data.get('error'):self.status.setText('Connexion interrompue. Reconnexion automatique…');return
        room=data.get('room')
        previous_state=self.state
        if not self.accept_state(data):return
        path=self.last_room_path()
        if path and time.monotonic()-getattr(self,'last_saved_room',0)>5:
            try:
                path.write_text(json.dumps({'link':self.origin+'/?room='+self.room,'title':room.get('title','Ta soirée')}),encoding='utf-8');self.last_saved_room=time.monotonic()
            except OSError:pass
        was_ended=bool(previous_state and previous_state.get('session_end'))
        previous_episode=self.shared_episode
        self.shared_episode=media_url(room.get('source','')) or ''
        self.linkbox.hide();self.attach_button.show();self.leave_button.show();self.host=bool(data.get('host',self.host))
        if room.get('session_end') and not was_ended:self.open_end_card()
        if self.recovering:
            self.recovering=False
            if room.get('source'):
                source=room['source']
                if media_url(source):self.follow_episode(source)
                elif urlsplit(source).scheme=='https':
                    self.browser.new_tab(QUrl(source));self.attach_current()
                self.resync_pending=True
        if isinstance(data.get('readers'),list):self.update_readers(data['readers'])
        self.update_primary_action();self.handle_shared_sync();self.handle_room_events(data.get('events',[]))
        self.apply_video('window.__novaYoruNoticeState?.('+json.dumps({'playing':bool(self.state.get('playing')) and not self.shared_sync_waiting()})+');')
        if not self.host and previous_episode is not None and self.shared_episode and not same_media(self.shared_episode,previous_episode):
            self.follow_episode(self.shared_episode)
        if not self.sync_alert and not self.shared_sync_waiting():
            self.next_hint.setText('Ouvre le film dans Nova. Le lecteur sera relié automatiquement.' if not self.valid(self.video_view) else 'Utilise directement les commandes du film : pause, lecture et déplacement sont partagés.')
            self.next_hint.setVisible(not self.cinema_mode)
        if not self.valid(self.video_view):self.status.setText(('Hôte' if self.host else 'Invité')+' connecté. Ouvrez le film puis liez son onglet.')
    def attach_current(self):
        view=self.browser.current()
        if not self.state or not self.valid(self.room_view):self.status.setText('Rejoignez d’abord un salon YORU.');return
        if view is self.video_view:self.retry_player();return
        if view is self.room_view or not isinstance(view,(QWebEngineView,MediaView)) or view.url().scheme() not in ('http','https'):self.status.setText('Sélectionnez l’onglet contenant le film.');return
        self.detach_video();self.video_view=view;view._yoru_active=True;self.browser.resume_view(view);self.last_sample=None;self.resync_pending=True
        if not getattr(view,'_yoru_load_bound',False):
            view.loadFinished.connect(lambda ok,view=view:self.player_reloaded(view));view._yoru_load_bound=True
        if isinstance(view,MediaView):
            if not getattr(view,'_yoru_signal_connected',False):view.yoruSample.connect(lambda value,view=view:self.native_sample(view,value));view._yoru_signal_connected=True
        if self.host and not same_media(view.url().toString(),self.state.get('source')):
            title=json.dumps(view.title()[:70] or 'Programme partagé');url=json.dumps(view.url().toString())
            self.room_script(f"if(!token)throw Error('Hôte requis');const r=await fetch('/api/rooms/'+room+'/programme',{{method:'POST',headers:{{'Content-Type':'application/json',Authorization:'Bearer '+token}},body:JSON.stringify({{title:{title},url:{url}}})}});if(!r.ok)throw Error('Impossible de partager le programme');const c=await r.json();const s=await fetch('/api/rooms/'+room+'/select',{{method:'POST',headers:{{'Content-Type':'application/json',Authorization:'Bearer '+token}},body:JSON.stringify({{candidate:c.id}})}});if(!s.ok)throw Error('Sélection impossible');")
        self.status.setText('Onglet lié. Détection du lecteur…');self.tick()
    def native_sample(self,view,value):
        if view is not self.video_view:return
        self.read_busy=False
        try:data=json.loads(value) if isinstance(value,str) else value
        except ValueError:return
        if isinstance(data,dict) and data.get('eventOnly'):self.submit_action(data.get('action') or {})
        elif isinstance(data,dict):self.sample(data)
        else:
            self.report_player('missing');self.diagnostic.setText('Lecteur introuvable. Lance le film dans cet onglet, puis réessaie.');self.diagnostic.show();self.retry_button.show()
    def sample(self,sample):
        if not self.state or time.monotonic()-self.last_state>3:
            self.apply_video('window.__novaYoruApply?.('+json.dumps({'position':sample.get('position',0),'playing':False})+');');self.status.setText('Connexion interrompue. Le film attend la reconnexion…');self.diagnostic.setText('Ta place est conservée. La lecture reprendra après reconnexion.');self.diagnostic.show();return
        now=time.monotonic();self.last_sample_data=sample;self.update_primary_action();self.report_player('blocked' if sample.get('blocked') else 'loading' if sample.get('ad') or sample.get('buffering') or sample.get('ready',0)<3 else 'ready',sample);self.update_diagnostic(sample);self.last_player_seen=now;position=sample.get('position');paused=sample.get('paused')
        if sample.get('ad'):
            self.status.setText('Publicité en cours. En attente du programme…')
            if self.shared_sync_waiting():self.report_sync_ready(sample)
            return
        if sample.get('issue'):
            self.diagnostic.setText(sample['issue']);self.diagnostic.show()
        if not isinstance(position,(int,float)) or not math.isfinite(position) or not isinstance(paused,bool):return
        if sample.get('ended') and self.host and self.end_prompt_source!=self.state.get('source') and not self.state.get('session_end'):
            self.end_prompt_source=self.state.get('source')
            from PySide6.QtWidgets import QMessageBox
            if QMessageBox.question(self.browser,'YORU · Fin de séance','Terminer la séance pour tout le monde ?')==QMessageBox.StandardButton.Yes:self.session_action('finish')
        if self.state.get('session_end'):
            self.apply_video('window.__novaYoruApply?.('+json.dumps({'position':self.state.get('position',0),'playing':False})+');');return
        if not self.shared_sync_waiting():self.apply_video('window.__novaYoruCancelSchedule?.();')
        if self.shared_sync_waiting():
            self.last_action=(sample.get('action') or {}).get('seq',0);self.command_busy=False;self.handle_shared_sync();self.report_sync_ready(sample);return
        action=sample.get('action') or {};sequence=action.get('seq',0)
        if getattr(self,'resync_pending',False):
            self.last_action=sequence;self.resync_pending=False
        if self.command_busy and now-self.command_started>5:self.command_busy=False;self.last_action=0
        if sequence>getattr(self,'last_action',0):
            self.submit_action(action);return
        if self.command_busy:return
        target=playback_target(self.state,self.server_time,now-self.last_state);command=json.dumps({'position':target,'playing':bool(self.state['playing'])})
        self.apply_video('window.__novaYoruApply?.('+command+');')
        drift=abs(position-target)
        current=self.browser.current()
        if current is self.video_view:
            issue=sync_issue(sample,self.state,target)
            self.monitor_sync(issue)
        if self.sync_alert:return
        self.set_cinema_mode(bool(self.state['playing']) and sample.get('ready',0)>=3 and not sample.get('blocked'))
        self.status.setText('Clique une fois sur Lecture dans le film.' if sample.get('blocked') and paused and self.state['playing'] else ('Pause pour tout le monde' if not self.state['playing'] else f'Lecture ensemble · écart {drift:.2f} s'))
    def submit_action(self,action):
        if not self.state or not self.valid(self.video_view) or self.shared_sync_waiting() or self.state.get('session_end') or getattr(self,'resync_pending',False):return
        sequence=action.get('seq');position=action.get('position');playing=action.get('playing')
        if type(sequence) is not int or sequence<=getattr(self,'last_action',0) or type(position) not in (int,float) or not math.isfinite(position) or not 0<=position<=86400 or not isinstance(playing,bool):return
        if self.command_busy:
            self.pending_action=action;return
        self.last_action=sequence;self.command_busy=True;self.command_started=time.monotonic()
        command=json.dumps({'position':position,'playing':playing});revision=int(self.state.get('revision',0))
        self.room_script(f"try{{const member=localStorage.getItem('yoru-voter');if(!member)throw Error('Rejoins la soirée');const command={command};let current=window.__yoruNativeState||{{revision:{revision}}};let applied=false;for(let i=0;i<3;i++){{if(current.session_end||current.sync_id&&!current.sync_at)throw Error('Synchronisation en cours');const started=performance.now();const r=await fetch('/api/rooms/'+room+'/control',{{method:'POST',signal:AbortSignal.timeout(2500),headers:{{'Content-Type':'application/json','X-Participant-Token':member,...(token?{{Authorization:'Bearer '+token}}:{{}})}},body:JSON.stringify({{...command,revision:current.revision}})}});const d=await r.json();if(d.room&&(!window.__yoruNativeState||d.room.revision>=window.__yoruNativeState.revision))window.__yoruNativeState=d.room;if(r.ok){{send({{commandAck:true,...d,rtt:performance.now()-started}});applied=true;break}}if(r.status!==409)throw Error(d.error||'Commande non transmise');if(d.room)current=d.room;else{{const latest=await fetch('/api/rooms/'+room+'/playback',{{cache:'no-store',signal:AbortSignal.timeout(2500)}});current=(await latest.json()).room}}}}if(!applied)throw Error('Commande en conflit')}}catch(e){{send({{commandAck:true,error:String(e.message)}})}}")
        self.status.setText('Commande partagée avec la salle.');self.publish_client_status(force=True)
    def player_reloaded(self,view):
        if view is not self.video_view:return
        self.generation+=1;self.frame=None;self.read_busy=False;self.last_action=0;self.pending_action=None;self.command_busy=False;self.resync_pending=True;self.last_player_seen=time.monotonic();self.sync_grace_until=time.monotonic()+3
        self.status.setText('Lecteur rechargé. Reconnexion automatique…')
    def primary_action(self,open_only=False):
        if not self.state:self.open_site();return
        if not self.valid(self.video_view):
            source=self.state.get('source','')
            for index in range(self.browser.tabs.count()):
                view=self.browser.tabs.widget(index)
                if isinstance(view,(QWebEngineView,MediaView)) and view is not self.room_view and same_media(view.url().toString(),source):
                    self.browser.tabs.setCurrentWidget(view);self.attach_current();return
            if urlsplit(source).scheme=='https':self.browser.new_tab(QUrl(source));self.attach_current()
            else:self.open_site()
            return
        if open_only:self.browser.tabs.setCurrentWidget(self.video_view);return
        if self.last_sample_data.get('blocked'):
            self.browser.tabs.setCurrentWidget(self.video_view);self.status.setText('Clique sur Lecture dans le film pour autoriser la reprise.');return
        if self.last_sample_data.get('ready',0)<3 or self.sync_alert:self.retry_player();return
        if self.host:self.synchronise_current()
    def update_primary_action(self):
        if not self.state:return
        linked=self.valid(self.video_view);sample=self.last_sample_data
        label='Choisir le film' if not self.state.get('source') else 'Ouvrir le film' if not linked else 'Rechercher le lecteur' if sample.get('ready',0)<3 or self.sync_alert else 'Afficher le lecteur' if sample.get('blocked') else 'Synchroniser la salle' if self.host else 'Prêt · le leader lance'
        self.attach_button.setText(label);self.attach_button.show();self.attach_button.setEnabled(not linked or self.host or sample.get('ready',0)<3 or self.sync_alert or bool(sample.get('blocked')))
    def set_cinema_mode(self,enabled):
        enabled=enabled and not self.sync_alert and not self.shared_sync_waiting()
        self.cinema_mode=enabled;self.next_hint.setVisible(bool(self.state) and not enabled);self.readers.setVisible(not enabled)
        self.apply_video('window.__novaYoruCinema?.('+json.dumps({'playing':bool(enabled)})+');')
    def publish_client_status(self,force=False):
        now=time.monotonic()
        if not self.state or not force and now-self.last_client_status<1:return
        self.last_client_status=now;sample=self.last_sample_data;attached=self.valid(self.video_view)
        body=json.dumps({'type':'yoru-native-status','room':self.room,'attached':attached,'ready':attached and sample.get('ready',0)>=3 and not sample.get('ad') and not sample.get('blocked'),'status':self.status.text(),'version':CLIENT_VERSION,'actionLabel':self.attach_button.text()})
        self.room_script('window.postMessage('+body+',location.origin);')
    def apply_video(self,script):
        if not self.valid(self.video_view):return
        if isinstance(self.video_view,MediaView):self.video_view.send('yoru-apply',script)
        elif self.frame and self.frame.isValid():self.frame.runJavaScript(script,0)
    def publish_episode(self,url):
        self.episode_pending=url
        title=json.dumps(self.video_view.title()[:70] or 'Épisode suivant');address=json.dumps(url)
        self.room_script(f"try{{if(!token)throw Error('Créateur requis');const r=await fetch('/api/rooms/'+room+'/media',{{method:'POST',headers:{{'Content-Type':'application/json',Authorization:'Bearer '+token}},body:JSON.stringify({{url:{address},title:{title}}})}});const d=await r.json();if(!r.ok)throw Error(d.error||'Épisode non partagé');const latest=await fetch('/api/rooms/'+room,{{cache:'no-store'}});const shared=await latest.json();send({{episodeAck:true,room:shared.room,serverTime:shared.serverTime}})}}catch(e){{send({{episodeAck:true,error:String(e.message)}})}}")
        self.status.setText('Programme suivant : partage avec la soirée…')
    def follow_episode(self,url):
        if not media_url(url):return
        view=self.video_view if self.valid(self.video_view) else None
        self.detach_video()
        if view is None:view=self.browser.new_tab(QUrl(url))
        else:view.setUrl(QUrl(url))
        self.browser.tabs.setCurrentWidget(view);self.attach_current();self.resync_pending=True
        self.status.setText('Programme suivant ouvert. Chargement du lecteur…')
    def is_film_view(self,view):
        if not isinstance(view,(QWebEngineView,MediaView)):return False
        url=view.url()
        return bool(media_url(url.toString()))
    def monitor_sync(self,issue):
        now=time.monotonic()
        if now<self.sync_grace_until:return
        if not issue:
            self.issue_since=None;self.good_samples+=1
            if self.good_samples>=4:self.clear_sync_alert()
            return
        self.good_samples=0
        if self.issue_since is None:self.issue_since=now
        if now-self.issue_since<3:return
        if self.sync_alert:return
        if now-self.last_alert<45:return
        self.last_alert=now;self.sync_alert=True
        self.present_panel();self.update_primary_action();self.set_cinema_mode(False)
        self.attach_button.setProperty('attention',True)
        self.status.setText('Cet onglet ne suit pas la soirée.')
        self.next_hint.setText(issue if self.host else 'Le film ne suit pas la soirée. Demande au leader de synchroniser la salle.')
    def clear_sync_alert(self):
        self.sync_alert=False;self.issue_since=None;self.good_samples=0
        self.attach_button.setProperty('attention',False)
    def handle_room_events(self,events):
        if not isinstance(events,list):return
        if self.event_cursor is None:
            self.event_cursor=max([int(e.get('id',0)) for e in events] or [0])
            recent=next((e for e in reversed(events) if e.get('kind') in ('pause','seek','resume')),None)
            if recent and not self.state.get('playing') and recent.get('kind')!='resume':self.show_room_event(recent,False)
            return
        for event in events:
            if int(event.get('id',0))<=self.event_cursor:continue
            self.event_cursor=int(event['id']);self.show_room_event(event,True)
    def show_room_event(self,event,sound):
        kind=event.get('kind');position=max(0,int(event.get('position',0)));actor=str(event.get('actor','Un ami'))[:24]
        captions={'join':'a rejoint la soirée','leave':'a quitté la soirée','pause':'a mis le film en pause','resume':'a relancé le film','seek':'a changé le passage · '+str(position//60)+':'+str(position%60).zfill(2)}
        if kind not in captions:return
        hold=kind=='pause' or (kind=='seek' and not event.get('playing'))
        self.apply_video('window.__novaYoruNotice?.('+json.dumps({'id':event.get('id'),'actor':actor,'text':captions[kind],'kind':kind,'hold':hold})+');')
        if sound and kind in ('join','leave'):self.play_membership_sound(kind)
    def play_membership_sound(self,kind):
        path=Path(__file__).parent/'assets'/('notify-'+kind+'.wav')
        if sys.platform=='win32' and path.exists():
            ctypes.windll.winmm.PlaySoundW.argtypes=[ctypes.c_wchar_p,ctypes.c_void_p,ctypes.c_uint]
            ctypes.windll.winmm.PlaySoundW(str(path),None,0x20000|0x1|0x2)
    def leave_room(self):
        path=self.last_room_path()
        if path:
            try:path.unlink(missing_ok=True)
            except OSError:pass
        self.room_script("const member=localStorage.getItem('yoru-voter');if(member)navigator.sendBeacon('/api/rooms/'+room+'/leave',new Blob([JSON.stringify({token:member})],{type:'application/json'}));location.href='/';")
        self.disconnect();self.dock.hide()
    def update_readers(self,readers):
        labels={'ready':'Prêt','loading':'Charge…','blocked':'Lecture à autoriser','missing':'Lecteur introuvable','wrong_episode':'Autre épisode','reconnecting':'Reconnexion…','disconnected':'Déconnecté','ad':'Publicité…'}
        rows=[]
        for p in readers:
            episode=re.search(r'/player/(?:tv|series)/[0-9]+/([0-9]+)/([0-9]+)',p.get('media') or '')
            suffix=(' · S'+episode[1]+' E'+episode[2]) if episode else ''
            rows.append(str(p.get('name','Ami'))+'  ·  '+labels.get(p.get('status'),'En attente')+suffix)
        self.readers.setText('\n'.join(rows))
    def report_player(self,status,sample=None):
        now=time.monotonic()
        signature=(status,bool((sample or {}).get('ad')),bool((sample or {}).get('buffering')))
        if signature==getattr(self,'last_player_signature',None) and now-getattr(self,'last_player_report',0)<1:return
        self.last_player_signature=signature
        self.last_player_report=now;sample=sample or {}
        media=self.video_view.url().toString() if self.valid(self.video_view) else ''
        if 'position' in sample:self.last_known_position=sample['position']
        body=json.dumps({'status':status,'media':media,'position':sample.get('position',getattr(self,'last_known_position',0)),'reason':'ad' if sample.get('ad') else 'buffering' if sample.get('buffering') or status=='loading' else status if status in ('blocked','missing') else '', 'client':'nova','clientVersion':CLIENT_VERSION,'title':self.video_view.title()[:100] if self.valid(self.video_view) else '', 'poster':str(sample.get('poster') or '')[:600]})
        self.room_script(f"const member=localStorage.getItem('yoru-voter');if(member)await fetch('/api/rooms/'+room+'/player-state',{{method:'POST',headers:{{'Content-Type':'application/json','X-Participant-Token':member}},body:JSON.stringify({body})}});")
    def update_diagnostic(self,sample):
        current=media_url(self.video_view.url().toString()) if self.valid(self.video_view) else None;expected=media_url(self.state.get('source',''))
        wrong=bool(expected and self.valid(self.video_view) and not same_media(current,expected))
        issue=wrong or sample.get('blocked') or sample.get('ready',0)<3
        self.diagnostic.setVisible(bool(issue));self.retry_button.hide();self.update_primary_action();self.retry_button.setText('Revenir au bon programme' if wrong else 'Rechercher le lecteur')
        self.diagnostic.setText('Tu es sur un autre programme. Reviens au même programme que la salle.' if wrong else 'Lecture à autoriser : clique sur Lecture dans le film.' if sample.get('blocked') else 'Le lecteur charge. Attends son chargement ou vérifie la page du film.')
    def retry_player(self):
        expected=media_url(self.state.get('source','')) if self.state else None
        if expected and self.valid(self.video_view) and not same_media(expected,self.video_view.url().toString()):self.follow_episode(expected);return
        if not self.valid(self.video_view):self.attach_current();return
        view=self.video_view;self.detach_video();self.browser.tabs.setCurrentWidget(view);self.attach_current();self.resync_pending=True
    def shared_sync_waiting(self):
        return bool(self.state and self.state.get('sync_id') and (not self.state.get('sync_at') or float(self.state.get('sync_at',0))>self.server_time+(time.monotonic()-self.last_state)*1000))
    def handle_shared_sync(self):
        if not self.state or not self.state.get('sync_id') or not self.valid(self.video_view):return
        remaining=(float(self.state.get('sync_at',0))-self.server_time)/1000-(time.monotonic()-self.last_state)
        preparing=not self.state.get('sync_at')
        if remaining<=0 and not preparing:return
        self.command_busy=False;self.pending_action=None;self.set_cinema_mode(False);self.sync_grace_until=time.monotonic()+max(remaining,2)+2
        command=json.dumps({'id':self.state['sync_id'],'position':self.state['position'],'waitMs':None if preparing else max(0,remaining*1000),'startAt':self.state.get('sync_at',0)})
        self.apply_video('window.__novaYoruSchedule?.('+command+');')
        self.status.setText('En attente des lecteurs de la salle…' if preparing else 'Synchronisation de la salle · '+str(math.ceil(remaining))+' s')
        self.next_hint.setText('Le leader synchronise la salle. Ton film reprend à la fin du compteur.')
    def report_sync_ready(self,sample):
        now=time.monotonic()
        if now-getattr(self,'last_ready_report',0)<.5:return
        self.last_ready_report=now
        ready=not sample.get('ad') and not sample.get('buffering') and not sample.get('blocked') and sample.get('ready',0)>=3 and not sample.get('seeking',False)
        body=json.dumps({'syncId':self.state['sync_id'],'ready':ready})
        self.room_script(f"const member=localStorage.getItem('yoru-voter');if(member)await fetch('/api/rooms/'+room+'/sync-ready',{{method:'POST',headers:{{'Content-Type':'application/json','X-Participant-Token':member}},body:JSON.stringify({body})}});")
    def synchronise_current(self):
        if not self.host:self.status.setText('Seul le leader synchronise la salle.');return
        view=self.browser.current()
        if view is not self.video_view:
            self.attach_current()
            if view is not self.video_view:return
        self.clear_sync_alert();self.command_busy=False
        self.room_script("try{if(!token)throw Error('Leader requis');const r=await fetch('/api/rooms/'+room+'/sync',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+token},body:'{}'});const result=await r.json();if(!r.ok)throw Error(result.error);const latest=await fetch('/api/rooms/'+room,{cache:'no-store'});const d=await latest.json();send({syncAck:true,room:d.room,serverTime:d.serverTime});}catch(e){send({syncAck:true,error:String(e.message)});}")
        self.status.setText('Pause de la salle et préparation du départ…')
    def open_tutorial(self):
        if self.valid(self.room_view):
            self.browser.tabs.setCurrentWidget(self.room_view)
            self.room_view.setUrl(QUrl(self.room_view.url().toString().split('&guide=')[0]+'&guide=1'))
        else:
            self.browser.new_tab(QUrl(ORIGIN+'/?guide=join'))
    def detach_video(self):
        self.apply_video('window.__novaYoruDetach?.();')
        if self.valid(self.video_view):self.video_view._yoru_active=False
        self.video_view=None;self.frame=None;self.last_sample=None;self.read_busy=False;self.command_busy=False;self.last_action=0;self.pending_action=None;self.last_sample_data={};self.generation+=1
    def disconnect(self):
        self.timer.stop();self.detach_video();self.clear_sync_alert();self.shared_episode=None;self.episode_pending=None;self.event_cursor=None
        if self.valid(self.room_view):self.room_view._yoru_active=False
        self.room_view=None;self.state=None;self.host=False;self.rtt_samples=[];self.last_sample_data={};self.linkbox.show();self.attach_button.hide();self.leave_button.hide();self.status.setText('Rejoins ta soirée pour commencer.');self.next_hint.clear();self.next_hint.hide()
