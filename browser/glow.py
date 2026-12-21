"""Soft, static blue glows shared by the Nova chrome.

Style reference: clean dashboards (one large blurred light, thin borders,
soft shadows, accent halo on primary buttons). No light travels across the
interface; motion is limited to short fades in response to the user.
Private windows use neutral grey.
"""
import time
from PySide6.QtCore import Qt,QRectF,QPointF,QSize,QEvent,QObject,QVariantAnimation,QEasingCurve
from PySide6.QtGui import (QColor,QPainter,QPainterPath,QLinearGradient,QRadialGradient,QPen,QBrush,QFont)
from ui import ink,DEFAULT_ACCENT
from PySide6.QtWidgets import QWidget,QStyledItemDelegate,QStyle,QLabel,QGraphicsDropShadowEffect

_motion_cache={}

def animated(browser):
    """Cached version of motion.enabled (the Windows query is not free)."""
    key=id(browser);now=time.monotonic();cached=_motion_cache.get(key)
    if cached and now-cached[0]<2:return cached[1]
    from motion import enabled
    try:value=enabled(browser)
    except Exception:value=True
    _motion_cache[key]=(now,value);return value

def accent(browser):
    if browser is not None and getattr(browser,'private',False):return QColor('#b5b5bd')
    value=''
    try:value=browser.data['preferences'].get('accent',DEFAULT_ACCENT)
    except (AttributeError,KeyError,TypeError):pass
    color=QColor(value or DEFAULT_ACCENT)
    return color if color.isValid() else QColor(DEFAULT_ACCENT)

def tint(color,alpha):
    c=QColor(color);c.setAlpha(max(0,min(255,int(alpha))));return c

def lighter(color,amount=150):
    return QColor(color).lighter(amount)

def find_browser(widget):
    while widget is not None:
        if isinstance(getattr(widget,'data',None),dict) and hasattr(widget,'tabs'):return widget
        browser=getattr(widget,'browser',None)
        if browser is not None and isinstance(getattr(browser,'data',None),dict):return browser
        widget=widget.parentWidget()
    return None

def blob(painter,center,radius,color,alpha=60):
    """Large, very soft light (the equivalent of a blurred accent circle)."""
    gradient=QRadialGradient(QPointF(center),radius)
    gradient.setColorAt(0,tint(color,alpha));gradient.setColorAt(.5,tint(color,alpha*.35));gradient.setColorAt(1,tint(color,0))
    painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(QBrush(gradient))
    painter.drawEllipse(QPointF(center),radius,radius)

def glowing_text(painter,rect,flags,text,color,glow,radius=1.0,alpha=45):
    """Text with a faint halo behind the letters."""
    painter.setPen(tint(glow,alpha))
    for dx,dy in ((-radius,0),(radius,0),(0,-radius),(0,radius)):
        painter.drawText(QRectF(rect).translated(dx,dy),flags,text)
    painter.setPen(color);painter.drawText(QRectF(rect),flags,text)

def soft_halo(widget,browser,alpha=100,blur=22,offset=4):
    """Accent halo under a widget (primary buttons), like a coloured box-shadow."""
    effect=QGraphicsDropShadowEffect(widget)
    effect.setColor(tint(accent(browser),alpha if not getattr(browser,'private',False) else alpha//3))
    effect.setBlurRadius(blur);effect.setOffset(0,offset);widget.setGraphicsEffect(effect);return effect


class Fade(QObject):
    """0→1 value animated on hover / focus (short, user-triggered)."""
    def __init__(self,target,browser,duration=160):
        super().__init__(target);self.target=target;self.browser=browser;self.value=0.0
        self.anim=QVariantAnimation(self);self.anim.setDuration(duration);self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.valueChanged.connect(self._set)
    def _set(self,value):self.value=float(value);self.target.update()
    def to(self,end):
        if not animated(self.browser):self.anim.stop();self._set(end);return
        self.anim.stop();self.anim.setStartValue(self.value);self.anim.setEndValue(float(end));self.anim.start()


class AddressGlow(QWidget):
    """Static accent outline + soft halo on the address field while it has focus."""
    def __init__(self,field,browser):
        super().__init__(field);self.field=field;self.browser=browser
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.fade=Fade(self,browser,180)
        field.installEventFilter(self);self.setGeometry(field.rect());self.raise_()
    def eventFilter(self,watched,event):
        kind=event.type()
        if kind==QEvent.Type.Resize:self.setGeometry(self.field.rect())
        elif kind==QEvent.Type.FocusIn:self.fade.to(1)
        elif kind==QEvent.Type.FocusOut:self.fade.to(0)
        elif kind in (QEvent.Type.Enter,QEvent.Type.Leave):self.update()
        return False
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color=accent(self.browser);r=QRectF(self.rect()).adjusted(1,1,-1,-1);radius=r.height()/2;v=self.fade.value
        painter.setBrush(Qt.BrushStyle.NoBrush)
        if v>0:
            painter.setPen(QPen(tint(color,40*v),4));painter.drawRoundedRect(r.adjusted(1,1,-1,-1),radius,radius)
            painter.setPen(QPen(tint(lighter(color,120),190*v),1.2));painter.drawRoundedRect(r,radius,radius)
        elif self.field.underMouse():
            painter.setPen(QPen(tint(color,60),1));painter.drawRoundedRect(r,radius,radius)


class GlowNavDelegate(QStyledItemDelegate):
    """Settings navigation: highlight flush with the left edge, text kept
    indented, larger labels, a soft static light behind the selected label."""
    ROW=42
    def __init__(self,view,browser):
        super().__init__(view);self.view=view;self.browser=browser
        view.setMouseTracking(True)
    def sizeHint(self,option,index):return QSize(option.rect.width() or 220,self.ROW)
    def paint(self,painter,option,index):
        painter.save();painter.setRenderHint(QPainter.RenderHint.Antialiasing);painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        private=getattr(self.browser,'private',False);color=accent(self.browser)
        rect=QRectF(option.rect);selected=bool(option.state&QStyle.StateFlag.State_Selected);hover=bool(option.state&QStyle.StateFlag.State_MouseOver)
        pill=QRectF(rect.left()+8,rect.top()+3,rect.width()-18,rect.height()-6)
        path=QPainterPath();path.addRoundedRect(pill,12,12)
        if selected:  # Clipz / Pulse rail: soft white surface + white pill with accent glow
            painter.fillPath(path,QColor(255,255,255,16))
            painter.setPen(QPen(QColor(255,255,255,22),1));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawPath(path)
            bar=QRectF(rect.left()+1,rect.center().y()-10,3.5,20)
            blob(painter,bar.center(),18,color,70)
            painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(QColor('#ffffff'));painter.drawRoundedRect(bar,2,2)
        elif hover:
            painter.fillPath(path,QColor(255,255,255,9))
        icon=index.data(Qt.ItemDataRole.DecorationRole)
        if icon is not None:
            icon.paint(painter,QRectF(rect.left()+22,rect.center().y()-11,22,22).toRect(),Qt.AlignmentFlag.AlignCenter)
        font=QFont('Segoe UI');font.setPixelSize(14);font.setWeight(QFont.Weight.DemiBold if selected else QFont.Weight.Normal);painter.setFont(font)
        label=str(index.data(Qt.ItemDataRole.DisplayRole) or '')
        textRect=QRectF(rect.left()+56,rect.top(),rect.width()-70,rect.height())
        label=painter.fontMetrics().elidedText(label,Qt.TextElideMode.ElideRight,int(textRect.width()))
        flags=Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft
        if selected:painter.setPen(QColor('#ffffff'));painter.drawText(textRect,flags,label)
        else:
            painter.setPen(QColor('#d8d8de' if private else ('#eef1f6' if hover else '#a3abb9')));painter.drawText(textRect,flags,label)
        painter.restore()


class GlowTitle(QLabel):
    """Large settings page title (plain)."""
    def __init__(self,text,browser,size=30,parent=None):
        super().__init__(text,parent);self.browser=browser;self.size=size
        self.setStyleSheet(f'font-size:{size}px;font-weight:700;color:#f4f6fa;background:transparent;letter-spacing:-0.3px')
        self.setMinimumHeight(int(size*1.5))


class PageLight(QWidget):
    """One large, static, blurred accent light at the top of a page."""
    def __init__(self,parent,browser):
        super().__init__(parent);self.browser=browser
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        parent.installEventFilter(self);self.setGeometry(parent.rect());self.lower()
    def eventFilter(self,watched,event):
        if event.type()==QEvent.Type.Resize:self.setGeometry(self.parentWidget().rect());self.lower()
        return False
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color=accent(self.browser);w=self.width()
        gradient=QRadialGradient(QPointF(w*.55,-120),max(420,w*.42))
        gradient.setColorAt(0,tint(color,46 if not getattr(self.browser,'private',False) else 18));gradient.setColorAt(.55,tint(color,14));gradient.setColorAt(1,tint(color,0))
        painter.fillRect(self.rect(),QBrush(gradient))


class CardGlow(QObject):
    """Settings cards: border brightens with a soft top light on hover (short fade)."""
    def __init__(self,frame,browser):
        super().__init__(frame);self.frame=frame;self.browser=browser
        frame.setAttribute(Qt.WidgetAttribute.WA_Hover,True);frame.installEventFilter(self)
        self.overlay=_CardOverlay(frame,browser)
    def eventFilter(self,watched,event):
        kind=event.type()
        if kind==QEvent.Type.Resize:self.overlay.setGeometry(self.frame.rect())
        elif kind==QEvent.Type.Enter:self.overlay.activate(True)
        elif kind==QEvent.Type.Leave:self.overlay.activate(False)
        return False

class _CardOverlay(QWidget):
    def __init__(self,frame,browser):
        super().__init__(frame);self.browser=browser
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents);self.setGeometry(frame.rect());self.hide()
        self.fade=Fade(self,browser,200);self.fade.anim.finished.connect(self._finished)
    def activate(self,on):
        if on:self.setGeometry(self.parentWidget().rect());self.show();self.raise_()
        self.fade.to(1 if on else 0)
        if not on and not animated(self.browser):self.hide()
    def _finished(self):
        if self.fade.value<=0.01:self.hide()
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color=accent(self.browser);r=QRectF(self.rect()).adjusted(1,1,-1,-1);v=self.fade.value
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(tint(lighter(color,120),110*v),1));painter.drawRoundedRect(r,16,16)
        top=QLinearGradient(r.topLeft(),r.topRight());top.setColorAt(0,tint(color,0));top.setColorAt(.5,tint(lighter(color,150),140*v));top.setColorAt(1,tint(color,0))
        painter.setPen(QPen(QBrush(top),1));painter.drawLine(QPointF(r.left()+24,r.top()+.5),QPointF(r.right()-24,r.top()+.5))
