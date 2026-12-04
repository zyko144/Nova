"""Shared motion for silent browser notifications."""
from PySide6.QtCore import QPropertyAnimation,QPoint,QEasingCurve

def enter(widget,browser):
    from motion import enabled,fade_popup
    fade_popup(widget,browser)
    if enabled(browser):
        position=widget.pos();animation=QPropertyAnimation(widget,b'pos',widget);animation.setDuration(140);animation.setStartValue(position+QPoint(0,10));animation.setEndValue(position);animation.setEasingCurve(QEasingCurve.Type.OutCubic);widget._entry_animation=animation;animation.start()

def sound(browser):
    """Browser notifications are silent."""
    return None
