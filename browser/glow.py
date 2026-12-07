"""Animated purple glows shared by the Nova chrome.

Every animated surface repaints only while it is visible and while animations
are allowed (Nova preference + Windows "show animations" setting). Private
windows use a neutral grey glow.
"""
import time
from PySide6.QtCore import Qt,QTimer,QRectF,QPointF,QSize,QEvent,QObject
from PySide6.QtGui import (QColor,QPainter,QPainterPath,QLinearGradient,QRadialGradient,
    QConicalGradient,QPen,QBrush,QFont)
from PySide6.QtWidgets import QWidget,QStyledItemDelegate,QStyle,QLabel

FRAME_MS=33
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
    try:value=browser.data['preferences'].get('accent','#9338ff')
    except (AttributeError,KeyError,TypeError):pass
    color=QColor(value or '#9338ff')
    return color if color.isValid() else QColor('#9338ff')

def tint(color,alpha):
    c=QColor(color);c.setAlpha(max(0,min(255,int(alpha))));return c

def lighter(color,amount=150):
    return QColor(color).lighter(amount)

def phase(period=3.2,offset=0.0):
    return ((time.monotonic()+offset)%period)/period

def find_browser(widget):
    while widget is not None:
        if isinstance(getattr(widget,'data',None),dict) and hasattr(widget,'tabs'):return widget
        browser=getattr(widget,'browser',None)
        if browser is not None and isinstance(getattr(browser,'data',None),dict):return browser
        widget=widget.parentWidget()
    return None


class Ticker(QObject):
    """Drive repaints of one widget while it is shown and animations are on."""
    def __init__(self,widget,browser=None,interval=FRAME_MS,region=None):
        super().__init__(widget)
        self.widget=widget;self.browser=browser;self.region=region
        self.timer=QTimer(self);self.timer.setInterval(interval);self.timer.timeout.connect(self.tick)
        widget.installEventFilter(self)
        if widget.isVisible():self.start()
    def owner(self):
        return self.browser if self.browser is not None else find_browser(self.widget)
    def start(self):
        if animated(self.owner()):self.timer.start()
    def stop(self):self.timer.stop()
    def tick(self):
        if not animated(self.owner()):self.timer.stop();self.widget.update();return
        area=self.region() if self.region else None
        if area is None:self.widget.update()
        elif not area.isEmpty():self.widget.update(area.toAlignedRect() if isinstance(area,QRectF) else area)
    def eventFilter(self,watched,event):
        if watched is self.widget:
            if event.type()==QEvent.Type.Show:self.start()
            elif event.type()==QEvent.Type.Hide:self.stop()
        return False


def sweep_band(painter,rect,color,t,alpha=90,width_ratio=.45):
    """A soft vertical band of light travelling left to right across rect."""
    rect=QRectF(rect)
    span=rect.width()*(1+width_ratio*2)
    center=rect.left()-rect.width()*width_ratio+span*t
    half=rect.width()*width_ratio/2
    gradient=QLinearGradient(center-half,0,center+half,0)
    gradient.setColorAt(0,tint(color,0));gradient.setColorAt(.5,tint(lighter(color,130),alpha));gradient.setColorAt(1,tint(color,0))
    painter.fillRect(rect,QBrush(gradient))

def blob(painter,center,radius,color,alpha=110):
    gradient=QRadialGradient(QPointF(center),radius)
    gradient.setColorAt(0,tint(lighter(color,125),alpha));gradient.setColorAt(.45,tint(color,alpha*.45));gradient.setColorAt(1,tint(color,0))
    painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(QBrush(gradient))
    painter.drawEllipse(QPointF(center),radius,radius)

def neon_pen(center,color,t,width=1.4,base=45):
    gradient=QConicalGradient(QPointF(center),360*t)
    bright=lighter(color,150)
    gradient.setColorAt(0,tint(color,base));gradient.setColorAt(.08,tint(bright,235));gradient.setColorAt(.2,tint(color,90))
    gradient.setColorAt(.5,tint(color,base));gradient.setColorAt(.58,tint(bright,160));gradient.setColorAt(.7,tint(color,base));gradient.setColorAt(1,tint(color,base))
    return QPen(QBrush(gradient),width)

def glowing_text(painter,rect,flags,text,color,glow,radius=1.2,alpha=70):
    """Draw text with a soft halo behind the letters."""
    painter.setPen(tint(glow,alpha))
    for dx,dy in ((-radius,0),(radius,0),(0,-radius),(0,radius)):
        painter.drawText(QRectF(rect).translated(dx,dy),flags,text)
    painter.setPen(color);painter.drawText(QRectF(rect),flags,text)


class GlowLine(QWidget):
    """Thin line under the toolbar with a light travelling along it."""
    def __init__(self,browser,parent=None):
        super().__init__(parent);self.browser=browser
        self.setFixedHeight(2);self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.ticker=Ticker(self,browser,interval=40)
    def paintEvent(self,event):
        painter=QPainter(self);color=accent(self.browser);r=QRectF(self.rect())
        painter.fillRect(r,tint(color,38))
        t=phase(6.0) if self.ticker.timer.isActive() else .5
        sweep_band(painter,r,color,t,alpha=210,width_ratio=.22)
        sweep_band(painter,r,color,(t+.5)%1,alpha=90,width_ratio=.12)


class AddressGlow(QWidget):
    """Animated neon outline drawn over the address field while it has focus."""
    def __init__(self,field,browser):
        super().__init__(field);self.field=field;self.browser=browser
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.timer=QTimer(self);self.timer.setInterval(FRAME_MS);self.timer.timeout.connect(self.update)
        field.installEventFilter(self);self.setGeometry(field.rect());self.raise_()
    def eventFilter(self,watched,event):
        kind=event.type()
        if kind==QEvent.Type.Resize:self.setGeometry(self.field.rect())
        elif kind==QEvent.Type.FocusIn:
            if animated(self.browser):self.timer.start()
            self.update()
        elif kind==QEvent.Type.FocusOut:self.timer.stop();self.update()
        elif kind in (QEvent.Type.Enter,QEvent.Type.Leave):self.update()
        return False
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color=accent(self.browser);r=QRectF(self.rect()).adjusted(1,1,-1,-1);radius=r.height()/2
        if self.field.hasFocus():
            t=phase(3.6) if self.timer.isActive() else .2
            painter.setPen(QPen(tint(color,60),4));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawRoundedRect(r.adjusted(1,1,-1,-1),radius,radius)
            painter.setPen(neon_pen(r.center(),color,t,1.6,70));painter.drawRoundedRect(r,radius,radius)
        elif self.field.underMouse():
            painter.setPen(QPen(tint(color,70),1));painter.drawRoundedRect(r,radius,radius)


class GlowNavDelegate(QStyledItemDelegate):
    """Settings navigation: highlight flush with the left edge, text kept indented,
    larger labels and a purple light passing behind the selected label."""
    ROW=46
    def __init__(self,view,browser):
        super().__init__(view);self.view=view;self.browser=browser
        view.setMouseTracking(True)
        self.ticker=Ticker(view.viewport(),browser,region=self.selected_rect)
    def selected_rect(self):
        row=self.view.currentRow()
        if row<0:return QRectF()
        return QRectF(self.view.visualItemRect(self.view.item(row)))
    def sizeHint(self,option,index):return QSize(option.rect.width() or 220,self.ROW)
    def paint(self,painter,option,index):
        painter.save();painter.setRenderHint(QPainter.RenderHint.Antialiasing);painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        private=getattr(self.browser,'private',False);color=accent(self.browser)
        rect=QRectF(option.rect);selected=bool(option.state&QStyle.StateFlag.State_Selected);hover=bool(option.state&QStyle.StateFlag.State_MouseOver)
        pill=QRectF(rect.left()-20,rect.top()+3,rect.width()+20-10,rect.height()-6)
        path=QPainterPath();path.addRoundedRect(pill,13,13)
        if selected:
            painter.setClipPath(path)
            fill=QLinearGradient(pill.topLeft(),pill.topRight())
            fill.setColorAt(0,tint(color,95));fill.setColorAt(.55,tint(color,38));fill.setColorAt(1,tint(color,18))
            painter.fillPath(path,QBrush(fill))
            if self.ticker.timer.isActive():
                t=phase(3.4)
                sweep_band(painter,pill,color,t,alpha=95,width_ratio=.4)
                blob(painter,QPointF(rect.left()+56+(rect.width()-90)*t,rect.center().y()),rect.height()*.9,color,70)
            else:blob(painter,QPointF(rect.left()+90,rect.center().y()),rect.height()*.9,color,55)
            painter.setClipping(False)
            painter.setPen(QPen(tint(lighter(color,140),110),1));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawPath(path)
        elif hover:
            painter.fillPath(path,tint(color,26))
        icon=index.data(Qt.ItemDataRole.DecorationRole)
        if icon is not None:
            mode=icon.Mode.Normal
            icon.paint(painter,QRectF(rect.left()+22,rect.center().y()-11,22,22).toRect(),Qt.AlignmentFlag.AlignCenter,mode)
        font=QFont('Segoe UI');font.setPixelSize(15);font.setWeight(QFont.Weight.DemiBold if selected else QFont.Weight.Normal);painter.setFont(font)
        label=str(index.data(Qt.ItemDataRole.DisplayRole) or '')
        textRect=QRectF(rect.left()+56,rect.top(),rect.width()-70,rect.height())
        label=painter.fontMetrics().elidedText(label,Qt.TextElideMode.ElideRight,int(textRect.width()))
        flags=Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft
        if selected:glowing_text(painter,textRect,flags,label,QColor('#ffffff'),lighter(color,140),1.3,80)
        else:
            painter.setPen(QColor('#d8d8de' if private else ('#efe6fb' if hover else '#c7bcd8')));painter.drawText(textRect,flags,label)
        painter.restore()


class GlowTitle(QLabel):
    """Large page title with a purple light gliding behind the letters."""
    def __init__(self,text,browser,size=30,parent=None):
        super().__init__(text,parent);self.browser=browser;self.size=size
        font=QFont('Segoe UI');font.setPixelSize(size);font.setWeight(QFont.Weight.DemiBold);self.title_font=font
        self.setStyleSheet(f'font-size:{size}px;font-weight:600;background:transparent')
        self.setMinimumHeight(int(size*1.6));self.ticker=Ticker(self,browser,interval=40)
    def sizeHint(self):
        from PySide6.QtGui import QFontMetrics
        return QSize(QFontMetrics(self.title_font).horizontalAdvance(self.text())+40,int(self.size*1.6))
    def minimumSizeHint(self):return QSize(120,int(self.size*1.6))
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing);painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        color=accent(self.browser);painter.setFont(self.title_font)
        width=min(self.width(),painter.fontMetrics().horizontalAdvance(self.text())+12)
        t=phase(4.2) if self.ticker.timer.isActive() else .35
        blob(painter,QPointF(width*t,self.height()/2),self.size*1.25,color,85)
        blob(painter,QPointF(width*((t+.5)%1),self.height()/2),self.size*.8,lighter(color,120),45)
        glowing_text(painter,QRectF(0,0,self.width(),self.height()),Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft,self.text(),QColor('#fbf7ff'),lighter(color,140),1.4,75)


class CardGlow(QObject):
    """Soft animated halo around settings cards while the mouse is over them."""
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
        super().__init__(frame);self.browser=browser;self.active=False
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents);self.setGeometry(frame.rect());self.hide()
        self.timer=QTimer(self);self.timer.setInterval(40);self.timer.timeout.connect(self.update)
    def activate(self,on):
        self.active=on
        if on:
            self.setGeometry(self.parentWidget().rect());self.show();self.raise_()
            if animated(self.browser):self.timer.start()
        else:self.timer.stop();self.hide()
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color=accent(self.browser);r=QRectF(self.rect()).adjusted(1,1,-1,-1)
        t=phase(4.5) if self.timer.isActive() else .1
        painter.setPen(neon_pen(r.center(),color,t,1.3,55));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawRoundedRect(r,16,16)
