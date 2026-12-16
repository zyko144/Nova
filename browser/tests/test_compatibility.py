"""Sites must receive a normal browser identity, and stay responsive."""
import sys,time,uuid,threading,http.server,unittest
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from main import QApplication,Browser,Qt,QUrl,QPoint
from PySide6.QtCore import QCoreApplication,QEvent
from PySide6.QtWebEngineCore import QWebEngineUrlRequestInfo
from PySide6.QtTest import QTest
from media_view import media_url
from security import suspicious,upgrade_http

class CompatibilityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]);cls.app.setApplicationName('NovaCompat-'+uuid.uuid4().hex)
        cls.seen=[]
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(handler):
                cls.seen.append((handler.path,dict(handler.headers)));body=b'<html><head><title>'+handler.path.encode()+b'</title></head><body><input name="email">ok</body></html>'
                handler.send_response(200);handler.send_header('Content-Type','text/html');handler.send_header('Content-Length',str(len(body)));handler.end_headers();handler.wfile.write(body)
            def log_message(handler,*args):pass
        cls.server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=cls.server.serve_forever,daemon=True).start()
        cls.base='http://127.0.0.1:'+str(cls.server.server_port)
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close()
    def setUp(self):
        self.seen.clear();self.b=Browser();self.b.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True);self.b.show()
    def tearDown(self):
        self.b.close();self.b.deleteLater();QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete);self.app.processEvents()
    def wait(self,test,seconds=8):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            self.app.processEvents()
            if test():return True
            time.sleep(.01)
        return False
    def pages(self):return [path for path,_ in self.seen if path!='/favicon.ico']

    def test_sites_receive_languages_and_a_plain_chromium_identity(self):
        self.b.navigate(QUrl(self.base+'/shop'));self.assertTrue(self.wait(lambda:'/shop' in self.pages()))
        headers=next(h for path,h in self.seen if path=='/shop')
        self.assertIn('fr',headers['Accept-Language']);self.assertNotIn('QtWebEngine',headers['User-Agent']);self.assertIn('Chrome/',headers['User-Agent'])
    def test_clicking_the_page_does_not_raise(self):
        errors=[]
        with patch.object(sys,'excepthook',lambda *a:errors.append(a)):
            self.b.address.setFocus()
            QTest.mouseClick(self.b.current(),Qt.MouseButton.LeftButton,pos=QPoint(60,60))
            QTest.mouseClick(self.b.titlebar,Qt.MouseButton.RightButton,pos=QPoint(400,10))
        self.assertEqual(errors,[])
    def test_clicking_a_web_page_leaves_the_address_bar(self):
        view=self.b.current();self.b.navigate(QUrl(self.base+'/click'));self.assertTrue(self.wait(lambda:view.title()=='/click'))
        with patch.object(self.b,'dismiss_address_focus') as dismissed:
            QTest.mouseClick(view.focusProxy(),Qt.MouseButton.LeftButton,pos=QPoint(200,200));self.assertTrue(dismissed.called)
    def test_restored_tabs_load_only_when_opened(self):
        self.b.previous_session={'tabs':[{'url':self.base+'/'+n,'title':n} for n in 'abcd'],'selected':1}
        self.b.restore_session();self.assertTrue(self.wait(lambda:'/b' in self.pages()));self.wait(lambda:False,.7)
        self.assertEqual(self.pages(),['/b'])
        views=[self.b.tabs.widget(i) for i in range(self.b.tabs.count())];urls=[v.url().path() for v in views if v.url().scheme()=='http']
        self.assertEqual(urls,['/a','/b','/c','/d'])
        sleeping=next(v for v in views if v.url().path()=='/c');self.assertEqual(sleeping.title(),'c');self.assertFalse(self.b.can_sleep(sleeping))
        self.b.tabs.setCurrentWidget(sleeping);self.assertTrue(self.wait(lambda:'/c' in self.pages()));self.assertNotIn('/d',self.pages())
        self.assertTrue(self.wait(lambda:sleeping.title()=='/c'))
    def test_streaming_and_protected_sites_use_the_compatible_engine(self):
        for value in ('https://www.netflix.com/login','https://fr.louisvuitton.com/fra-fr/homepage','https://www.disneyplus.com/','https://www.youtube.com/'):self.assertTrue(media_url(QUrl(value)),value)
        for value in ('https://notnetflix.com/','https://netflix.com.evil.test/','https://accounts.spotify.com/','https://example.com/'):self.assertFalse(media_url(QUrl(value)),value)
    def test_official_country_domains_do_not_warn_but_imitations_do(self):
        for value in ('https://google.fr/','https://amazon.com/','https://www.amazon.de/x','https://discordapp.com/'):self.assertEqual(suspicious(value),'',value)
        for value in ('https://netflix-login.test/','https://google.fr.evil.test/','https://google.evil/','https://user@google.fr/'):self.assertTrue(suspicious(value),value)
    def test_https_upgrade_leaves_ports_and_local_devices_alone(self):
        self.assertEqual(upgrade_http('http://example.test:80/a?b=1'),'https://example.test/a?b=1')
        for value in ('http://example.test:8080/','http://192.168.1.1/','http://nas.local/','http://router/'):self.assertEqual(upgrade_http(value),value)
        raw='http://example.test/a%20b?u=https%3A%2F%2Fx.test%2F%3Fq%3D1%26r%3D%2B';url=self.b.secure_url(QUrl(raw))
        self.assertEqual(bytes(url.toEncoded()).decode(),raw.replace('http:','https:',1))
    def test_blocker_never_blocks_a_page_the_user_opens(self):
        kinds=QWebEngineUrlRequestInfo.ResourceType
        for kind,blocked in ((kinds.ResourceTypeMainFrame,False),(kinds.ResourceTypeScript,True)):
            info=Mock();info.requestUrl.return_value=QUrl('https://www.googleadservices.com/pagead/aclk');info.firstPartyUrl.return_value=QUrl('https://shop.example/');info.resourceType.return_value=kind
            self.b.ad_interceptor.interceptRequest(info);self.assertEqual(info.block.called,blocked)
    def test_no_page_screenshot_when_switching_tabs(self):
        with patch.object(self.b,'capture_preview') as capture:self.b.new_tab()
        capture.assert_not_called()
    def test_calls_keep_running_in_background(self):
        view=self.b.current();view._capture_audio=True;self.b.pause_view(view);self.assertFalse(getattr(view,'_nova_suspended',False))

if __name__=='__main__':unittest.main()
