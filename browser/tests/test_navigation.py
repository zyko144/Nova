"""Redirects, app links and sign-in popups must never be silently ignored."""
import sys,uuid,unittest
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from main import QApplication,Browser,Qt,QUrl,Page
from PySide6.QtCore import QCoreApplication,QEvent
from PySide6.QtWebEngineCore import QWebEnginePage
from PySide6.QtTest import QTest
from ui import NovaDialog

Nav=QWebEnginePage.NavigationType

class NavigationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]);cls.app.setApplicationName('NovaNavigationTest-'+uuid.uuid4().hex)
    def setUp(self):
        self.b=Browser();self.b.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True);self.b.show()
        self.page=self.b.current().page()
    def tearDown(self):
        self.b.close();self.b.deleteLater();QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete);self.app.processEvents()

    def test_app_links_are_offered_instead_of_ignored(self):
        with patch.object(self.b,'open_external') as opened:
            self.assertFalse(self.page.acceptNavigationRequest(QUrl('claude://claude.ai/oauth/callback?code=x'),Nav.NavigationTypeRedirect,True))
            QTest.qWait(20);opened.assert_called_once()
            self.assertEqual(opened.call_args.args[0].scheme(),'claude')

    def test_dangerous_schemes_are_never_handed_to_windows(self):
        for value in ('file:///C:/Windows/System32/cmd.exe','javascript:alert(1)','ms-msdt:/id','search-ms:query=x'):
            with patch.object(self.b,'open_external') as opened:
                self.assertFalse(self.page.acceptNavigationRequest(QUrl(value),Nav.NavigationTypeLinkClicked,True))
                QTest.qWait(10);opened.assert_not_called()

    def test_frames_may_use_blob_and_data(self):
        self.assertTrue(self.page.acceptNavigationRequest(QUrl('blob:https://example.com/123'),Nav.NavigationTypeOther,False))
        self.assertTrue(self.page.acceptNavigationRequest(QUrl('data:text/html,<p>x</p>'),Nav.NavigationTypeOther,False))
        self.page.home_pending=False
        self.assertFalse(self.page.acceptNavigationRequest(QUrl('data:text/html,<p>x</p>'),Nav.NavigationTypeTyped,True))

    def test_confirmed_app_link_opens_once_and_can_be_remembered(self):
        source=self.b.current();source.url=lambda:QUrl('https://claude.ai/settings')
        def accept(dialog):
            from PySide6.QtWidgets import QCheckBox
            dialog.findChildren(QCheckBox)[0].setChecked(True);return NovaDialog.DialogCode.Accepted
        with patch.object(NovaDialog,'exec',accept),patch('omnibox.QDesktopServices.openUrl',return_value=True) as system:
            self.b.open_external(QUrl('claude://callback?code=1'),source)
            system.assert_called_once()
        self.assertIn('https://claude.ai|claude',self.b.data['external_protocols'])
        self.b._last_external=(None,0)
        with patch.object(NovaDialog,'exec',side_effect=AssertionError('asked again')),patch('omnibox.QDesktopServices.openUrl',return_value=True) as system:
            self.b.open_external(QUrl('claude://callback?code=2'),source)
            system.assert_called_once()

    def test_cancelled_app_link_does_nothing(self):
        with patch.object(NovaDialog,'exec',return_value=NovaDialog.DialogCode.Rejected),patch('omnibox.QDesktopServices.openUrl') as system:
            self.b.open_external(QUrl('discord://invite/x'),self.b.current())
            system.assert_not_called()

    def test_foreground_signin_popup_opens_even_after_async_work(self):
        view=self.b.current();request=Mock();request.requestedUrl.return_value=QUrl('https://accounts.example.com/authorize')
        request.isUserInitiated.return_value=False
        count=self.b.tabs.count()
        with patch.object(self.b,'permit_navigation',return_value=True):self.b.popup_request(view,request)
        request.openIn.assert_called_once();self.assertEqual(self.b.tabs.count(),count+1)

    def test_background_popup_is_offered_not_silently_dropped(self):
        view=self.b.current();self.b.new_tab();request=Mock()
        request.requestedUrl.return_value=QUrl('https://ads.example.com/');request.isUserInitiated.return_value=False
        with patch.object(self.b.updater,'notify') as notify:self.b.popup_request(view,request)
        request.openIn.assert_not_called();notify.assert_called_once()

    def test_popup_to_app_link_goes_to_external_handler(self):
        view=self.b.current();request=Mock();request.requestedUrl.return_value=QUrl('mailto:hello@example.com');request.isUserInitiated.return_value=True
        with patch.object(self.b,'open_external') as opened:self.b.popup_request(view,request)
        opened.assert_called_once();request.openIn.assert_not_called()

if __name__=='__main__':unittest.main()
