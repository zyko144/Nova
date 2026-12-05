"""Short visual transitions; no navigation or close action waits for them."""
import ctypes,sys,time
from PySide6.QtCore import Qt,QPropertyAnimation,QEasingCurve,QTimer,QVariantAnimation,QPointF
from PySide6.QtGui import QBrush,QColor,QConicalGradient,QPainter,QPen
from PySide6.QtWidgets import QGraphicsOpacityEffect,QWidget

def enabled(browser):
    if browser is not None and not browser.data['preferences'].get('animations',True):return False
    if sys.platform=='win32':
        value=ctypes.c_int(1)
        if ctypes.windll.user32.SystemParametersInfoW(0x1042,0,ctypes.byref(value),0) and not value.value:return False
    return True

def fade_popup(widget,browser=None, *, duration=90):
    old=getattr(widget,'_nova_fade',None)
    if old:old.stop();old.deleteLater()
    if not enabled(browser):widget.setWindowOpacity(1);return
    animation=QPropertyAnimation(widget,b'windowOpacity',widget);animation.setDuration(duration);animation.setStartValue(.58);animation.setEndValue(1.0);animation.setEasingCurve(QEasingCurve.Type.OutCubic);widget._nova_fade=animation;animation.start()


class SectionFade(QPropertyAnimation):
    def __init__(self,section):
        effect=QGraphicsOpacityEffect(section)
        effect.setOpacity(1)
        effect.setEnabled(False)
        section.setGraphicsEffect(effect)
        super().__init__(effect,b'opacity',section)
        self.effect=effect
        self.setStartValue(.42)
        self.setEndValue(1.0)
        self.setDuration(160)
        self.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.finished.connect(lambda:self.effect.setEnabled(False))

    def play(self):
        self.stop()
        self.effect.setEnabled(True)
        self.start()


class NeonSurface(QWidget):
    """Animate a highlight on a small surface only while it is visible."""
    def __init__(self,parent,browser):
        super().__init__(parent)
        self.browser=browser
        self.timer=QTimer(self)
        self.timer.setInterval(50)
        self.timer.timeout.connect(self.update)

    def showEvent(self,event):
        if enabled(self.browser):self.timer.start()
        super().showEvent(event)

    def hideEvent(self,event):
        self.timer.stop()
        super().hideEvent(event)

    def neon_pen(self,center,width):
        angle=(time.monotonic()%4)*90 if self.timer.isActive() else 70
        gradient=QConicalGradient(center,angle)
        gradient.setColorAt(0,QColor(153,81,238,45))
        gradient.setColorAt(.09,QColor(205,145,255,225))
        gradient.setColorAt(.21,QColor(163,85,245,80))
        gradient.setColorAt(.4,QColor(153,81,238,45))
        gradient.setColorAt(1,QColor(153,81,238,45))
        return QPen(QBrush(gradient),width)


class ClickPulse(QWidget):
    def __init__(self,parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFixedSize(38,38)
        self.animation=QVariantAnimation(self)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.setDuration(185)
        self.animation.valueChanged.connect(lambda _:self.update())
        self.animation.finished.connect(self.hide)
        self.hide()

    def play(self,position):
        self.animation.stop()
        self.move(self.parentWidget().mapFromGlobal(position)-self.rect().center())
        self.show()
        self.raise_()
        self.animation.start()

    def paintEvent(self,event):
        progress=self.animation.currentValue() or 0
        painter=QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(193,140,255,round(170*(1-progress))),1.4))
        radius=6+11*progress
        painter.drawEllipse(QPointF(self.rect().center()),radius,radius)


class PageArrival(QWidget):
    """Briefly soften the arrival of content without touching the page or its input."""
    def __init__(self,parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.animation=QVariantAnimation(self)
        self.animation.setStartValue(1.0)
        self.animation.setEndValue(0.0)
        self.animation.setDuration(145)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.valueChanged.connect(lambda _:self.update())
        self.animation.finished.connect(self.hide)
        self.hide()

    def play(self):
        self.animation.stop()
        self.setGeometry(self.parentWidget().rect())
        self.show()
        self.raise_()
        self.animation.start()

    def paintEvent(self,event):
        painter=QPainter(self)
        alpha=round(31*(self.animation.currentValue() or 0))
        painter.fillRect(event.rect(),QColor(39,20,61,alpha))


PAGE_CLICKS = r'''(() => {
  if (!document.documentElement || document.documentElement.dataset.novaClickFeedback) return;
  document.documentElement.dataset.novaClickFeedback = '1';
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  document.addEventListener('pointerdown', event => {
    if (!event.isTrusted || event.button !== 0 || reduced.matches || !document.body) return;
    const ring = document.createElement('span');
    ring.setAttribute('aria-hidden', 'true');
    ring.style.cssText = 'all:initial;position:fixed;display:block;width:18px;height:18px;box-sizing:border-box;border:1.5px solid #bc86ff;border-radius:50%;pointer-events:none;z-index:2147483647';
    ring.style.left = (event.clientX - 9) + 'px';
    ring.style.top = (event.clientY - 9) + 'px';
    document.body.append(ring);
    ring.animate([{transform:'scale(.55)',opacity:.78},{transform:'scale(1.65)',opacity:0}],
                 {duration:185,easing:'ease-out'}).finished.then(() => ring.remove());
  }, {capture:true,passive:true});
})();'''
