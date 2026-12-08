"""Batch E: find bar, split view, collections, streamer, extensions, annotate."""
import sys,uuid,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from main import QApplication,Browser,Qt,QUrl
from PySide6.QtCore import QCoreApplication,QEvent
from PySide6.QtGui import QPixmap,QColor

class ExtrasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]);cls.app.setApplicationName('NovaExtras-'+uuid.uuid4().hex)
    def setUp(self):
        self.b=Browser();self.b.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True);self.b.show()
    def tearDown(self):
        self.b.close();self.b.deleteLater();QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete);self.app.processEvents()
    def test_find_bar_opens_and_searches(self):
        self.b.find_in_page();self.assertTrue(self.b.find_bar.isVisible())
        with patch.object(self.b.current(),'findText') as find:self.b.find_bar.field.setText('nova')
        find.assert_called()
        self.b.find_bar.close_bar();self.assertFalse(self.b.find_bar.isVisible())
    def test_split_view_is_a_closable_tab(self):
        self.b.open_split();page=self.b.current()
        self.assertEqual(page.url().toString(),'nova://split');self.assertEqual(len(page.views),2)
        self.b.close_tab(self.b.tabs.indexOf(page))
    def test_collections_store_pages(self):
        view=self.b.current();view.url=lambda:QUrl('https://example.com/a');view.title=lambda:'Exemple'
        from ui import NovaDialog
        with patch.object(NovaDialog,'exec',return_value=NovaDialog.DialogCode.Accepted):self.b.add_to_collection()
        self.assertEqual(self.b.data['collections'][0]['items'][0]['url'],'https://example.com/a')
    def test_streamer_mode_hides_full_address(self):
        self.b.streamer=True
        self.assertEqual(self.b.streamer_text('https://mail.example.com/inbox?id=42'),'mail.example.com')
    def test_nova_extension_is_injected_with_match(self):
        folder=self.b.extensions_folder();script=folder/'test-ext.js'
        script.write_text('// @name Test\n// @match https://*.example.com/*\nconsole.log(1)',encoding='utf-8')
        try:
            self.b.load_nova_extensions()
            names=[s.name() for s in self.b.profile.scripts().toList()]
            self.assertIn('nova-ext:test-ext.js',names)
            self.b.data['disabled_extensions']=['test-ext.js'];self.b.load_nova_extensions()
            self.assertNotIn('nova-ext:test-ext.js',[s.name() for s in self.b.profile.scripts().toList()])
        finally:script.unlink()
    def test_annotate_blur_and_undo(self):
        from annotate import Canvas
        pixmap=QPixmap(200,120);pixmap.fill(QColor('#ff0000'));canvas=Canvas(pixmap)
        from PySide6.QtCore import QRect
        canvas.blur(QRect(10,10,80,60));self.assertEqual(len(canvas.history),1);canvas.undo();self.assertEqual(len(canvas.history),0)

if __name__=='__main__':unittest.main()
