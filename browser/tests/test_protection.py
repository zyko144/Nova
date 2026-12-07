"""Batch D: blocker, passwords, HTTPS fallback, proxy flags, weekly report."""
import os,sys,json,uuid,unittest,tempfile
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from main import QApplication,Browser,Qt,QUrl
from PySide6.QtCore import QCoreApplication,QEvent
import protection_extra as pe

class ProtectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]);cls.app.setApplicationName('NovaProtection-'+uuid.uuid4().hex)
    def setUp(self):
        self.b=Browser();self.b.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True);self.b.show()
    def tearDown(self):
        self.b.close();self.b.deleteLater();QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete);self.app.processEvents()
    def test_blocked_hosts_match_subdomains_only(self):
        self.assertTrue(pe.blocked_host('securepubads.g.doubleclick.net'))
        self.assertFalse(pe.blocked_host('notdoubleclick.net.example.com'))
        self.assertFalse(pe.blocked_host('youtube.com'))
    def test_interceptor_blocks_third_party_trackers_and_counts(self):
        info=Mock();info.requestUrl.return_value=QUrl('https://www.google-analytics.com/collect');info.firstPartyUrl.return_value=QUrl('https://news.example/')
        self.b.ad_interceptor.interceptRequest(info);info.block.assert_called_once_with(True)
        self.assertEqual(self.b.blocked_counts['news.example'],1)
        self.b.data['adblock_allow']=['news.example'];info2=Mock();info2.requestUrl.return_value=QUrl('https://doubleclick.net/x');info2.firstPartyUrl.return_value=QUrl('https://news.example/')
        self.b.ad_interceptor.interceptRequest(info2);info2.block.assert_not_called()
    def test_generated_passwords_are_strong(self):
        value=pe.generate_password()
        self.assertEqual(len(value),20);self.assertTrue(any(c.isdigit() for c in value) and any(c.isupper() for c in value) and any(not c.isalnum() for c in value))
    def test_reused_passwords_are_detected(self):
        self.b.vault=Mock();self.b.vault.data={'credentials':[{'password':'a'},{'password':'a'},{'password':'b'}]}
        self.assertEqual(self.b.reused_passwords(),{'a'})
    def test_https_upgrade_and_fallback_offer(self):
        self.assertEqual(self.b.https_target('http://plain.example/x'),'https://plain.example/x')
        self.b.data['preferences']['https_only']=False
        self.assertEqual(self.b.https_target('http://plain.example/x'),'http://plain.example/x')
        view=self.b.current();view.page()._upgraded_hosts={'plain.example'}
        with patch.object(self.b.updater,'notify') as notify:self.assertTrue(self.b.offer_http_fallback(view,'https://plain.example/x'))
        allow=notify.call_args.args[2]
        with patch.object(view,'setUrl') as go:allow()
        self.assertIn('plain.example',self.b.http_exceptions);self.assertEqual(go.call_args.args[0].scheme(),'http')
    def test_proxy_flags_from_settings(self):
        from performance import startup_flags
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'NovaBrowser'/'NovaBrowser';path.mkdir(parents=True)
            (path/'settings.json').write_text(json.dumps({'preferences':{'proxy_mode':'tor'}}),encoding='utf-8')
            with patch.dict(os.environ,{'LOCALAPPDATA':folder,'QTWEBENGINE_CHROMIUM_FLAGS':''}):
                startup_flags();self.assertIn('--proxy-server=socks5://127.0.0.1:9050',os.environ['QTWEBENGINE_CHROMIUM_FLAGS'])
    def test_weekly_report_shows_previous_week_once(self):
        self.b.data['privacy_stats']={'2000-S01':{'blocked':12,'https':3}}
        with patch.object(self.b.updater,'notify') as notify:self.b.weekly_report();self.b.weekly_report()
        notify.assert_called_once()
    def test_profile_color_dot(self):
        self.b.set_profile_color('#2fc4a0');self.assertTrue(self.b.profile_dot.isVisibleTo(self.b))
        self.b.set_profile_color('');self.assertFalse(self.b.profile_dot.isVisibleTo(self.b))

if __name__=='__main__':unittest.main()
