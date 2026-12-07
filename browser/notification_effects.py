"""Shared motion for silent browser notifications."""
from PySide6.QtCore import QPropertyAnimation,QPoint,QEasingCurve,QParallelAnimationGroup

def enter(widget,browser):
    from motion import enabled,fade_popup
    fade_popup(widget,browser,duration=220)
    if enabled(browser):
        position=widget.pos();animation=QPropertyAnimation(widget,b'pos',widget);animation.setDuration(320);animation.setStartValue(position+QPoint(36,6));animation.setEndValue(position);animation.setEasingCurve(QEasingCurve.Type.OutBack);widget._entry_animation=animation;animation.start()

def leave(widget,browser,done):
    """Slide/fade the card out, then call done(). Returns False when motion is off."""
    from motion import enabled
    if not enabled(browser):return False
    group=QParallelAnimationGroup(widget)
    fade=QPropertyAnimation(widget,b'windowOpacity',group);fade.setDuration(170);fade.setStartValue(widget.windowOpacity());fade.setEndValue(0.0);fade.setEasingCurve(QEasingCurve.Type.InCubic);group.addAnimation(fade)
    slide=QPropertyAnimation(widget,b'pos',group);slide.setDuration(170);slide.setStartValue(widget.pos());slide.setEndValue(widget.pos()+QPoint(28,0));slide.setEasingCurve(QEasingCurve.Type.InCubic);group.addAnimation(slide)
    group.finished.connect(done);widget._exit_animation=group;group.start();return True

def sound(browser):
    """Browser notifications are silent."""
    return None
