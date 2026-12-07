"""Batch B: tab placement, groups, reopen, vertical tabs, palette, suggestions."""
import sys,uuid,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from main import QApplication,Browser,Qt,QUrl
from PySide6.QtCore import QCoreApplication,QEvent

class TabsExtraTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]);cls.app.setApplicationName('NovaTabsExtra-'+uuid.uuid4().hex)
    def setUp(self):
        self.b=Browser();self.b.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True);self.b.show()
    def tearDown(self):
        self.b.close();self.b.deleteLater();QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete);self.app.processEvents()
    def test_links_open_next_to_current_tab_and_new_tab_goes_last(self):
        first=self.b.current();self.b.new_tab();self.b.new_tab();self.b.tabs.setCurrentWidget(first)
        child=self.b.new_tab(QUrl('https://example.com/'))
        self.assertEqual(self.b.tabs.indexOf(child),1)
        self.assertIs(self.b.top_tabs.tabData(1),child)
        self.b.tabs.setCurrentWidget(first);last=self.b.new_tab()
        self.assertEqual(self.b.tabs.indexOf(last),self.b.tabs.count()-1)
    def test_reopen_closed_tab(self):
        view=self.b.new_tab(QUrl('https://example.com/a'));view.url=lambda:QUrl('https://example.com/a');view.title=lambda:'A'
        self.b.close_tab(self.b.tabs.indexOf(view))
        self.assertEqual(self.b.closed_tabs[0]['url'],'https://example.com/a')
        with patch.object(self.b,'new_tab') as opened:self.b.reopen_closed_tab()
        self.assertEqual(opened.call_args.args[0].toString(),'https://example.com/a')
    def test_groups_keep_members_together(self):
        a=self.b.current();b=self.b.new_tab();c=self.b.new_tab()
        self.b.add_to_group(a,'Travail');self.b.add_to_group(c,'Travail')
        self.assertEqual(abs(self.b.tabs.indexOf(a)-self.b.tabs.indexOf(c)),1)
        self.assertEqual(self.b.tab_groups(),{'Travail':a._group[1]})
        self.b.remove_from_group(a);self.assertIsNone(a._group)
    def test_vertical_tabs_mirror_the_tab_list(self):
        self.b.new_tab();self.b.set_vertical_tabs(True);self.b.refresh_vertical_tabs()
        self.assertEqual(self.b.vertical_list.count(),self.b.tabs.count());self.assertTrue(self.b.top_tabs.isHidden())
        self.b.set_vertical_tabs(False);self.assertFalse(self.b.top_tabs.isHidden())
    def test_palette_lists_actions_and_settings(self):
        from palette import CommandPalette
        palette=CommandPalette(self.b);palette.entries=palette.commands();palette.refresh('paramètres')
        self.assertGreater(palette.list.count(),0)
        palette.refresh('nouvel onglet');count=self.b.tabs.count()
        item=next(palette.list.item(i) for i in range(palette.list.count()) if palette.list.item(i).text().endswith('Action'));palette.run(item)
        self.assertEqual(self.b.tabs.count(),count+1)
    def test_open_tabs_are_suggested_first(self):
        view=self.b.current();view.url=lambda:QUrl('https://github.com/');view.title=lambda:'GitHub'
        self.b.new_tab()
        found=self.b.address_suggestions.open_tabs('github')
        self.assertEqual(found[0],('Onglet : GitHub','https://github.com/'))

if __name__=='__main__':unittest.main()
