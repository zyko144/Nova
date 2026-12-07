"""Batch C: crash recovery, error log, tab crash notice, download relaunch."""
import sys,uuid,unittest
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from main import QApplication,Browser,Qt,QUrl
from PySide6.QtCore import QCoreApplication,QEvent
import reliability

class ReliabilityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]);cls.app.setApplicationName('NovaReliability-'+uuid.uuid4().hex)
    def setUp(self):
        self.b=Browser();self.b.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True);self.b.show()
    def tearDown(self):
        self.b.close();self.b.deleteLater();QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete);self.app.processEvents()
    def test_marker_is_removed_on_clean_exit(self):
        self.assertTrue(self.b._crash_marker.exists())
        self.b.clean_exit();self.assertFalse(self.b._crash_marker.exists())
    def test_crash_offer_and_selective_restore(self):
        self.b.previous_session={'tabs':[{'url':'https://a.example/'},{'url':'https://b.example/'}],'selected':0}
        with patch.object(self.b.updater,'notify') as notify:self.assertTrue(self.b.offer_crash_restore())
        notify.assert_called_once()
        from ui import NovaDialog
        from PySide6.QtWidgets import QCheckBox
        def accept(dialog):
            dialog.findChildren(QCheckBox)[1].setChecked(False);return NovaDialog.DialogCode.Accepted
        opened=[]
        with patch.object(NovaDialog,'exec',accept),patch.object(self.b,'new_tab',side_effect=lambda url=None,**k:opened.append(url.toString()) or self.b.current()):
            self.b.choose_tabs_to_restore()
        self.assertEqual(opened,['https://a.example/'])
    def test_tab_crash_is_logged_and_offered_reload(self):
        view=self.b.current()
        with patch.object(self.b.updater,'notify') as notify:self.b.tab_crashed(view,'CrashedTerminationStatus',139)
        notify.assert_called_once();self.assertIn('Onglet interrompu',reliability._log_path.read_text(encoding='utf-8'))
    def test_pending_download_relaunch_skips_dialog(self):
        item=Mock();item.url.return_value=QUrl('https://files.example/big.zip')
        self.b.remember_download(item,'/tmp/big.zip')
        self.assertEqual(self.b.data['pending_downloads'][0]['url'],'https://files.example/big.zip')
        with patch.object(self.b.current().page(),'download') as start:self.b.relaunch_downloads()
        start.assert_called_once();self.assertIn('https://files.example/big.zip',self.b._auto_download_paths)
        self.assertEqual(self.b.data['pending_downloads'],[])
    def test_unsupported_page_offers_compatible_engine(self):
        view=self.b.current();view.url=lambda:QUrl('https://old.example/')
        def run(script,world,callback):callback(True)
        with patch.object(view.page(),'runJavaScript',run),patch.object(self.b.updater,'notify') as notify:self.b.check_unsupported(view)
        notify.assert_called_once();self.assertIn('old.example',self.b._unsupported_offered)

if __name__=='__main__':unittest.main()
