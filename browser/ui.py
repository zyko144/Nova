from pathlib import Path
from PySide6.QtCore import Qt,QSize,QRectF,QPoint,QPointF
from PySide6.QtGui import QPainter,QColor,QPixmap,QIcon,QFont
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QLineEdit,
    QDialogButtonBox,QMessageBox as OriginalMessageBox,QTabBar,QToolButton,QGridLayout,QFrame)

ASSETS=Path(__file__).parent/'assets'
CONTROL_NAMES=['back','forward','reload','home','star','download','extensions','profile','settings','vpn','plus','close','min','max','search','video','shield','menu']
_icons={}
_toolbar_atlas=None
def generated_icon(name,size=24,private=False,color=None):
    """Toolbar icons: Nova 4.5 line icons with a violet gradient stroke."""
    if name not in CONTROL_NAMES:return QIcon()
    key=(name,size,private,color)
    if key not in _icons:
        from PySide6.QtSvg import QSvgRenderer
        from PySide6.QtCore import QByteArray
        from design import svg_icon,ICONS
        symbol='shield' if name=='vpn' else name
        if symbol not in ICONS:return QIcon()
        renderer=QSvgRenderer(QByteArray(svg_icon(symbol,color or ('#d9d9de' if private else '#e4dcf3'),width=1.9).encode()))
        icon=QIcon()
        for density in (1,2):
            pixmap=QPixmap(size*density,size*density);pixmap.fill(Qt.GlobalColor.transparent)
            painter=QPainter(pixmap);painter.setRenderHint(QPainter.RenderHint.Antialiasing);renderer.render(painter);painter.end()
            pixmap.setDevicePixelRatio(density);icon.addPixmap(pixmap)
        _icons[key]=icon
    return _icons[key]

DIALOG_STYLE="""QDialog{background:#17171b;color:#eeeeef;border:1px solid #3a3a43;border-radius:12px}QLabel{color:#aaaab5;background:transparent;font-size:13px}QLabel#heading{color:#f0f0f2;font-size:21px;font-weight:600}QLineEdit{background:#100b1a;color:#ece4f8;border:1px solid #33244a;border-radius:10px;padding:10px;font-size:14px;min-width:250px}QLineEdit:focus{border-color:#9b6cf0}QPushButton{background:#22192f;color:#ece4f8;border:1px solid #3d2c57;border-radius:10px;padding:8px 16px;font-size:13px}QPushButton:hover{background:#2e2142;border-color:#9b6cf0}QPushButton#primary{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #7c3dff,stop:1 #a15cff);color:white;border:0;font-weight:600}QPushButton#primary:hover{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #8d52ff,stop:1 #b679ff)}QPushButton#quiet{background:transparent;border:0;padding:6px;color:#b7b7c2}QPlainTextEdit{background:#111114;color:#dddde2;border:1px solid #3c3c43;border-radius:8px;padding:10px}QCheckBox{color:#bbbcc4;font-size:12px}"""

class NovaDialog(QDialog):
    def __init__(self,parent,title,subtitle='',symbol=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Dialog|Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        from glow import find_browser as _fb
        style=styled(DIALOG_STYLE,_fb(parent) if parent is not None else None) if not getattr(parent,'private',False) else neutral_style(DIALOG_STYLE)
        self.setStyleSheet(style+'QDialog{background:transparent;border:0}QLabel#heading{font-size:18px}');self.setMinimumWidth(430)
        self.body=QVBoxLayout(self);self.body.setContentsMargins(26,24,26,24);self.body.setSpacing(16)
        row=QHBoxLayout()
        if symbol:
            from menus import menu_icon
            image=QLabel();image.setFixedSize(28,28);image.setPixmap(menu_icon(symbol,26,'#bbbbbb' if getattr(parent,'private',False) else ink(_fb(parent) if parent is not None else None,'#b6a5ea').name()).pixmap(26,26));row.addWidget(image)
        heading=QLabel(title);heading.setObjectName('heading');row.addWidget(heading);row.addStretch()
        close=QPushButton('×');close.setFixedSize(28,28);close.setObjectName('quiet');close.clicked.connect(self.reject);row.addWidget(close);self.body.addLayout(row)
        if subtitle:
            label=QLabel(subtitle);label.setTextFormat(Qt.TextFormat.PlainText);label.setWordWrap(True);self.body.addWidget(label)
    def buttons(self,accept='Valider',cancel='Annuler'):
        row=QHBoxLayout();row.addStretch()
        no=QPushButton(cancel);no.clicked.connect(self.reject);row.addWidget(no)
        yes=QPushButton(accept);yes.setObjectName('primary');yes.clicked.connect(self.accept);row.addWidget(yes)
        from glow import soft_halo,find_browser
        soft_halo(yes,find_browser(self.parentWidget()),80,18,3)
        self.body.addLayout(row);return yes
    def mousePressEvent(self,event):
        if event.position().y()<60 and self.windowHandle():self.windowHandle().startSystemMove()
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        private=bool(getattr(self.parentWidget(),'private',False))
        from glow import accent,blob,find_browser
        from PySide6.QtGui import QLinearGradient,QPainterPath
        r=QRectF(self.rect()).adjusted(0,0,-1,-1);path=QPainterPath();path.addRoundedRect(r,18,18)
        fill=QLinearGradient(r.topLeft(),r.bottomLeft());fill.setColorAt(0,ink(find_browser(self.parentWidget()),'#222226' if private else '#1b1428'));fill.setColorAt(1,ink(find_browser(self.parentWidget()),'#1c1c1f' if private else '#140f1e'))
        painter.fillPath(path,fill);painter.save();painter.setClipPath(path);blob(painter,QPoint(60,-20),160,accent(find_browser(self.parentWidget())),20 if private else 40);painter.restore()
        painter.setPen(ink(find_browser(self.parentWidget()),'#414147' if private else '#3a2a52'));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawRoundedRect(r,18,18)
    def showEvent(self,event):
        super().showEvent(event)
        from motion import fade_popup
        owner=self.parentWidget()
        while owner is not None and not isinstance(getattr(owner,'data',None),dict):owner=owner.parentWidget()
        fade_popup(self,owner)

class NovaInput:
    @staticmethod
    def getText(parent,title,label,*args,**kwargs):
        dialog=NovaDialog(parent,title,label);edit=QLineEdit();edit.setText(kwargs.get('text',''));edit.setEchoMode(kwargs.get('echo',QLineEdit.EchoMode.Normal));dialog.body.addWidget(edit);dialog.buttons()
        edit.returnPressed.connect(dialog.accept);edit.setFocus()
        ok=dialog.exec()==QDialog.DialogCode.Accepted
        return edit.text(),ok

class NovaMessage:
    StandardButton=OriginalMessageBox.StandardButton
    @staticmethod
    def information(parent,title,text,*args):
        if isinstance(getattr(parent,'data',None),dict):
            from notification_effects import sound
            sound(parent)
        dialog=NovaDialog(parent,title,text,symbol='info');row=QHBoxLayout();row.addStretch();btn=QPushButton('Compris');btn.setObjectName('primary');btn.clicked.connect(dialog.accept);row.addWidget(btn);dialog.body.addLayout(row);dialog.exec()
        return NovaMessage.StandardButton.Ok
    @staticmethod
    def question(parent,title,text,*args):
        if isinstance(getattr(parent,'data',None),dict):
            from notification_effects import sound
            sound(parent)
        dialog=NovaDialog(parent,title,text,symbol='shield');dialog.buttons('Autoriser','Annuler')
        return NovaMessage.StandardButton.Yes if dialog.exec()==QDialog.DialogCode.Accepted else NovaMessage.StandardButton.No

SUGGESTIONS=[('YouTube','https://www.youtube.com'),('Google','https://www.google.com'),('Twitch','https://www.twitch.tv'),('Discord','https://discord.com'),('Spotify','https://open.spotify.com'),('GitHub','https://github.com'),('Reddit','https://www.reddit.com'),('Outlook','https://outlook.live.com')]

class ShortcutDialog(NovaDialog):
    def __init__(self,parent,name='',url=''):
        super().__init__(parent,'Modifier le raccourci' if name else 'Ajouter une application','Un site favori, à votre façon. Choisissez une suggestion ou entrez son adresse.')
        self.setMinimumWidth(540)
        suggestions=QGridLayout();suggestions.setSpacing(8)
        for i,(title,address) in enumerate(SUGGESTIONS):
            button=QPushButton(title);button.clicked.connect(lambda checked=False,n=title,u=address:self.choose(n,u));suggestions.addWidget(button,i//4,i%4)
        self.body.addLayout(suggestions)
        self.name=QLineEdit(name);self.name.setPlaceholderText('Nom de l’application')
        self.address=QLineEdit(url);self.address.setPlaceholderText('https://exemple.fr')
        self.body.addWidget(QLabel('Nom'));self.body.addWidget(self.name);self.body.addWidget(QLabel('Adresse du site'));self.body.addWidget(self.address)
        self.error=QLabel('');self.error.setStyleSheet('color:#ef9db3');self.body.addWidget(self.error)
        self.buttons('Enregistrer' if name else 'Ajouter')
    def choose(self,name,url):self.name.setText(name);self.address.setText(url)
    def accept(self):
        from urllib.parse import urlsplit
        url=self.address.text().strip()
        if '://' not in url:url='https://'+url
        parsed=urlsplit(url)
        if not self.name.text().strip() or parsed.scheme not in ('https','http') or not parsed.hostname or parsed.username:
            self.error.setText('Indiquez un nom et une adresse HTTP ou HTTPS valide.');return
        self.address.setText(url);super().accept()

class NovaTabBar(QTabBar):
    def __init__(self,parent=None):
        super().__init__(parent);self.setDrawBase(False);self.setIconSize(QSize(18,18));self.setMouseTracking(True)
        self.setStyleSheet('QTabBar{background:transparent;border:0}QTabBar::tab{height:42px;min-width:220px;padding:0 12px;margin:0;border:0;background:transparent}QTabBar QToolButton{background:transparent;border:0;border-radius:8px;padding:0}QTabBar QToolButton:hover{background:rgba(130,70,200,30)}')
        self.hover_index=-1;self.browser=None;self._ticker=None
    def attach(self,browser):
        self.browser=browser
    def mouseMoveEvent(self,event):
        index=self.tabAt(event.position().toPoint())
        if index!=self.hover_index:self.hover_index=index;self.update()
        super().mouseMoveEvent(event)
    def leaveEvent(self,event):
        self.hover_index=-1;self.update();super().leaveEvent(event)
    def available_width(self):return max(80,self.parentWidget().width()-294) if self.parentWidget() else 1000
    def tabSizeHint(self,index):
        view=self.tabData(index)
        if view is not None and getattr(view,'_pinned',False):return QSize(46,54)
        preferred=180 if getattr(self,'compact',False) else 240
        return QSize(max(44,min(preferred,self.available_width()//max(1,self.count()))),54)
    def minimumTabSizeHint(self,index):return self.tabSizeHint(index)
    def sizeHint(self):return QSize(min(self.available_width(),sum(self.tabSizeHint(i).width() for i in range(self.count()))),54)
    def minimumSizeHint(self):return QSize(44,54)
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setFont(QFont('Segoe UI',10))
        for i in range(self.count()):
            rect=self.tabRect(i);selected=i==self.currentIndex()
            painter.setOpacity(.5 if (self.tabData(i) is not None and getattr(self.tabData(i),'_nova_slept',False) and not selected) else 1.0)
            view=self.tabData(i);state=''
            if view is not None:
                if getattr(view,'_muted',False):state='×♪'
                elif getattr(view,'_floating',False):state='↗'
                elif getattr(view,'_nova_suspended',False):state='Ⅱ'
                elif getattr(view,'_audible',False):state='♪'
                elif hasattr(view,'page'):
                    try:state='♪' if view.page().recentlyAudible() else ''
                    except RuntimeError:pass
            pill=QRectF(rect).adjusted(2,9,-2,-8)
            if selected:self.paint_selected(painter,pill)
            elif i==self.hover_index:
                painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(QColor(255,255,255,12) if getattr(self,'private_mode',False) else QColor(150,90,230,26));painter.drawRoundedRect(pill,14,14)
            progress=getattr(view,'_load_progress',None) if view is not None else None
            if progress is not None:
                from glow import accent
                bar=QRectF(pill.left()+14,pill.bottom()-2,max(.08,progress/100)*(pill.width()-28),2)
                painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(accent(self.browser).lighter(120));painter.drawRoundedRect(bar,1,1)
            group=getattr(view,'_group',None) if view is not None else None
            if group:
                painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(QColor(group[1]));painter.drawRoundedRect(QRectF(pill.left()+12,pill.top()+1,pill.width()-24,2.5),1.2,1.2)
            pinned=bool(view is not None and getattr(view,'_pinned',False));narrow=rect.width()<85
            close=self.tabButton(i,QTabBar.ButtonPosition.RightSide)
            if close:close.setVisible(not pinned and (not narrow or selected))
            if getattr(self,'show_icons',True) and (pinned or not narrow or not selected):
                image=self.tabIcon(i).pixmap(16,16);painter.drawPixmap(rect.x()+(rect.width()-16)//2 if narrow else rect.x()+14,rect.center().y()-8,image)
            if narrow:continue
            if state:
                painter.setPen(ink(self.browser,'#b68bdd'));painter.drawText(rect.adjusted(0,0,-33,0),Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignRight,state)
            painter.setPen(ink(self.browser,'#eeeeee' if selected else '#999999') if getattr(self,'private_mode',False) else ink(self.browser,'#eee5fa' if selected else '#a89bbf'))
            textRect=rect.adjusted(47 if getattr(self,'show_icons',True) else 17,0,-54 if state else -34,0)
            text=painter.fontMetrics().elidedText(self.tabText(i),Qt.TextElideMode.ElideRight,textRect.width())
            if selected and not getattr(self,'private_mode',False):
                from glow import glowing_text,accent,lighter
                glowing_text(painter,textRect,Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft,text,ink(self.browser,'#fbf6ff'),lighter(accent(self.browser),140),1.0,55)
            else:painter.drawText(textRect,Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft,text)
    def paint_selected(self,painter,pill):
        from glow import accent,tint,lighter,blob
        from PySide6.QtGui import QPainterPath,QLinearGradient,QPen
        private=getattr(self,'private_mode',False);color=ink(self.browser,'#9a9aa2') if private else accent(self.browser)
        path=QPainterPath();path.addRoundedRect(pill,15,15)
        fill=QLinearGradient(pill.topLeft(),pill.bottomLeft());fill.setColorAt(0,ink(self.browser,'#2a2a2e' if private else '#24163a'));fill.setColorAt(1,ink(self.browser,'#1e1e22' if private else '#170f26'))
        painter.save();painter.fillPath(path,fill);painter.setClipPath(path)
        blob(painter,QPointF(pill.center().x(),pill.bottom()),pill.height()*1.2,color,18 if private else 32)
        painter.setClipping(False)
        painter.setPen(QPen(tint(lighter(color,130),55 if private else 70),1));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawPath(path)
        line=QRectF(pill.left()+18,pill.bottom()-1.5,pill.width()-36,2)
        grad=QLinearGradient(line.topLeft(),line.topRight());grad.setColorAt(0,tint(color,0));grad.setColorAt(.5,tint(lighter(color,140),170));grad.setColorAt(1,tint(color,0))
        painter.fillRect(line,grad)
        painter.restore()


# ---- Nova colour engine: accent hue, light theme and private grey ----
import re as _re
from functools import lru_cache as _lru
_BASE_HUE=275/360  # Nova violet (#9338ff), source hue of every stylesheet
DEFAULT_ACCENT='#5b9cf0'  # Clipz / Pulse blue

def theme_state(browser):
    """(private, light, accent) describing how colours must be rendered."""
    private=bool(getattr(browser,'private',False))
    prefs={}
    try:prefs=browser.data.get('preferences',{})
    except AttributeError:pass
    accent=str(prefs.get('accent',DEFAULT_ACCENT))
    if not _re.fullmatch(r'#[0-9a-fA-F]{6}',accent):accent=DEFAULT_ACCENT
    return (private,prefs.get('theme')=='light' and not private,accent.lower())

@_lru(maxsize=4096)
def _map_rgb(r,g,b,light,accent):
    color=QColor(r,g,b);h,s,l,_=color.getHslF()
    if accent!='#9338ff' and h>=0 and s>.12 and .64<=h<=.88:
        ah,asat,_,_=QColor(accent).getHslF()
        if ah>=0 and asat>.15:h=(ah+(h-_BASE_HUE))%1.0
        if l<.22:s*=.45  # dark surfaces: blue-grey like Clipz
    if light and not (s>.45 and .3<l<.72):
        l=1.0-l
        if l>.85:s*=.55
        l=min(.985,max(.06,l))
    out=QColor.fromHslF(max(0.0,h),min(1.0,s),l);return out.red(),out.green(),out.blue()

def styled(style,browser):
    """Apply accent, light theme or private grey to a stylesheet / HTML string."""
    private,light,accent=theme_state(browser)
    if private:return neutral_style(style)
    def hexed(match):
        value=match.group()[1:]
        if len(value)==3:value=''.join(ch*2 for ch in value)
        alpha=value[6:8];c=QColor('#'+value[:6]);r,g,b=_map_rgb(c.red(),c.green(),c.blue(),light,accent)
        return '#%02x%02x%02x'%(r,g,b)+alpha
    style=_re.sub(r'#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6})(?![0-9a-fA-F])',hexed,style)
    style=_re.sub(r'(?<=[:\s,("=])#[0-9a-fA-F]{3}(?![0-9a-zA-Z_-])',hexed,style)
    if light:style=_re.sub(r'(?<=[:\s,"])white(?=[;}\s",)])',lambda m:hexed(_re.match('.*','#ffffff')),style)
    def rgba(match):
        r,g,b,a=match.groups();r,g,b=_map_rgb(int(r),int(g),int(b),light,accent);return f'rgba({r},{g},{b},{a})'
    return _re.sub(r'rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)',rgba,style)

def ink(browser,value,alpha=None):
    """QColor for painted surfaces, following accent / light / private."""
    c=QColor(value);private,light,accent=theme_state(browser)
    if private:
        v=round(.2126*c.red()+.7152*c.green()+.0722*c.blue());out=QColor(v,v,v)
    else:out=QColor(*_map_rgb(c.red(),c.green(),c.blue(),light,accent))
    out.setAlpha(c.alpha() if alpha is None else alpha);return out

def apply_palette(root,browser):
    """Restyle a widget tree (keeps the original stylesheets to re-apply later)."""
    from PySide6.QtWidgets import QWidget
    for widget in [root]+root.findChildren(QWidget):
        if widget.property('nova_fixed_colors'):continue
        raw=widget.property('nova_raw_style')
        if raw is None:
            raw=widget.styleSheet()
            if not raw:continue
            widget.setProperty('nova_raw_style',raw)
        widget.setStyleSheet(styled(raw,browser))


def neutral_style(style):
    import re
    def gray(match):
        c=QColor(match.group());v=round(.2126*c.red()+.7152*c.green()+.0722*c.blue());return '#'+format(v,'02x')*3
    style=re.sub(r'#[0-9a-fA-F]{6}(?![0-9a-fA-F])',gray,style)
    def rgba(match):
        r,g,b,a=match.groups();v=round(.2126*int(r)+.7152*int(g)+.0722*int(b));return f'rgba({v},{v},{v},{a})'
    return re.sub(r'rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)',rgba,style)


def monochrome(icon,size=24):
    pixmap=icon.pixmap(size,size)
    if pixmap.isNull():return icon
    painter=QPainter(pixmap);painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn);painter.fillRect(pixmap.rect(),QColor('#bbbbbb'));painter.end();return QIcon(pixmap)
