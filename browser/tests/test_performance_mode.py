"""Mode optimisé and automatic sleeping of inactive tabs."""
import sys,time,uuid,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from main import QApplication,Browser,Qt,QUrl
from PySide6.QtCore import QCoreApplication,QEvent
from PySide6.QtWebEngineCore import QWebEnginePage
State=QWebEnginePage.LifecycleState

class PerformanceModeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]);cls.app.setApplicationName('NovaPerfModeTest-'+uuid.uuid4().hex)
    def setUp(self):
        self.b=Browser();self.b.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True);self.b.show()
    def tearDown(self):
        self.b.close();self.b.deleteLater();QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete);self.app.processEvents()
    def test_optimized_mode_turns_animations_off_and_restores_them(self):
        self.b.data['preferences']['animations']=True
        self.b.data['preferences']['optimized_mode']=True;self.b.apply_optimized_mode(True)
        self.assertFalse(self.b.data['preferences']['animations'])
        self.b.data['preferences']['optimized_mode']=False;self.b.apply_optimized_mode(False)
        self.assertTrue(self.b.data['preferences']['animations'])
    def test_inactive_background_tab_is_put_to_sleep(self):
        background=self.b.current();self.b.new_tab()
        background.url=lambda:QUrl('https://example.com/')
        background._last_active=time.monotonic()-3600
        with patch.object(background.page(),'recommendedState',return_value=State.Discarded),patch.object(background.page(),'setLifecycleState') as state:
            self.b.sleep_inactive_tabs()
        state.assert_called_once_with(State.Discarded);self.assertTrue(background._nova_slept)
    def test_audible_or_current_tabs_never_sleep(self):
        current=self.b.current();current.url=lambda:QUrl('https://example.com/')
        self.assertFalse(self.b.can_sleep(current))
        background=current;self.b.new_tab();background._yoru_active=True
        self.assertFalse(self.b.can_sleep(background))
    def test_never_setting_disables_sleep(self):
        self.b.data['preferences']['tab_sleep_minutes']=0
        self.assertEqual(self.b.sleep_delays(),(None,None))

if __name__=='__main__':unittest.main()
