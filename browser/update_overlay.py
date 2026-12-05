from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QVBoxLayout, QWidget

from motion import NeonSurface


class UpdatePercent(NeonSurface):
    def __init__(self, parent, browser):
        super().__init__(parent, browser)
        self.setFixedSize(340, 158)
        self.outline = QPainterPath()
        self.set_percent(0)

    def set_percent(self, percent):
        font = QFont('Segoe UI')
        font.setPixelSize(108)
        font.setWeight(QFont.Weight.DemiBold)
        outline = QPainterPath()
        outline.addText(QPointF(), font, f'{percent}%')
        self.outline = outline
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        bounds = self.outline.boundingRect()
        painter.translate(QPointF(self.rect().center()) - bounds.center())
        painter.strokePath(self.outline, QPen(QColor(144, 65, 239, 35), 9))
        painter.fillPath(self.outline, QColor('#e0bfff'))
        painter.strokePath(self.outline, self.neon_pen(bounds.center(), 2.4))


class UpdateOverlay(QWidget):
    def __init__(self, browser):
        super().__init__(browser)
        self.browser = browser
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        layout = QVBoxLayout(self)
        self.numbers = UpdatePercent(self, browser)
        layout.addWidget(self.numbers, alignment=Qt.AlignmentFlag.AlignCenter)
        browser.installEventFilter(self)
        self.hide()

    def eventFilter(self, target, event):
        if target is self.browser and event.type() == QEvent.Type.Resize:
            self.setGeometry(self.browser.rect())
        return False

    def progress(self, percent, text):
        self.numbers.set_percent(percent)
        self.numbers.setAccessibleName(f'{text} — {percent} %')
        if not self.isVisible():
            self.setGeometry(self.browser.rect())
            self.show()
            self.raise_()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(12, 6, 20, 220))
