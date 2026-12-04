from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap
from PySide6.QtWidgets import QFrame, QGridLayout, QLabel, QProgressBar, QVBoxLayout, QWidget


class UpdateOverlay(QWidget):
    def __init__(self, browser):
        super().__init__(browser)
        self.browser = browser
        self.background = QPixmap()
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        layout = QGridLayout(self)
        card = QFrame()
        card.setObjectName('updateCard')
        card.setFixedWidth(390)
        card.setStyleSheet("""
            QFrame#updateCard { background: #171024; border: 1px solid #8653be; border-radius: 24px; }
            QLabel { color: #efe3ff; background: transparent; border: 0; }
            QProgressBar { background: #2d2040; border: 0; border-radius: 4px; max-height: 8px; }
            QProgressBar::chunk { background: #af72ff; border-radius: 4px; }
        """)
        body = QVBoxLayout(card)
        body.setContentsMargins(30, 25, 30, 30)
        layout.addWidget(card, 0, 0, Qt.AlignmentFlag.AlignCenter)
        title = QLabel('Mise à jour de Nova')
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body.addWidget(title)
        digits = QWidget()
        layers = QGridLayout(digits)
        self.numbers = []
        for color, depth in [('#48227a', 8), ('#7842bd', 5), ('#c993ff', 0)]:
            label = QLabel('0 %')
            label.setFont(QFont('Segoe UI', 65, QFont.Weight.Black))
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setStyleSheet(f'color:{color};padding-top:{depth * 2}px')
            layers.addWidget(label, 0, 0)
            self.numbers.append(label)
        body.addWidget(digits)
        self.note = QLabel()
        self.note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.note.setWordWrap(True)
        body.addWidget(self.note)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        body.addWidget(self.bar)
        browser.installEventFilter(self)
        self.hide()

    def eventFilter(self, target, event):
        if target is self.browser and event.type() == QEvent.Type.Resize:
            self.setGeometry(self.browser.rect())
        return False

    def progress(self, percent, text):
        if not self.isVisible():
            snapshot = self.browser.grab()
            self.background = snapshot.scaled(max(1, snapshot.width()//24), max(1, snapshot.height()//24),
                                              Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.setGeometry(self.browser.rect())
            self.show()
            self.raise_()
        for label in self.numbers:
            label.setText(f'{percent} %')
        self.note.setText(text)
        self.bar.setValue(percent)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if not self.background.isNull():
            painter.drawPixmap(self.rect(), self.background)
        painter.fillRect(self.rect(), QColor(15, 8, 24, 190))
