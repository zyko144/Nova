"""Nova en ligne: tabs pushed, phone links opened, co-browsing broadcast (server mocked)."""
import sys,uuid,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from main import QApplication,Browser,Qt,QUrl
from PySide6.QtCore import QCoreApplication,QEvent

class CloudTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]);cls.app.setApplicationName('NovaCloud-'+uuid.uuid4().hex)
    def setUp(self):
        self.b=Browser();self.b.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True);self.b.show()
        self.b.cloud_token='token';self.b.data['cloud_device_id']='dev-1';self.calls=[]
        self.b.cloud_request=lambda method,path,body=None,callback=None,auth=True,prefer='':self.calls.append((method,path,body,callback))
    def tearDown(self):
        self.b.close();self.b.deleteLater();QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete);self.app.processEvents()
    def test_push_tabs_sends_only_web_pages(self):
        view=self.b.current();view.url=lambda:QUrl('https://example.com/');view.title=lambda:'Ex'
        self.b.new_tab()
        self.b.cloud_push_tabs()
        method,path,body,_=self.calls[-1]
        self.assertEqual((method,path),('PATCH','/rest/v1/nova_devices?id=eq.dev-1'))
        self.assertEqual(body['tabs'],[{'url':'https://example.com/','title':'Ex'}])
    def test_links_from_phone_open_and_targeted_ones_are_deleted(self):
        self.b.cloud_poll_links()
        method,path,_,callback=self.calls[0];self.assertEqual(method,'GET')
        count=self.b.tabs.count()
        with patch.object(self.b,'permit_navigation',return_value=True),patch.object(self.b.updater,'notify'):
            callback(200,[{'id':'l1','url':'https://a.example/','target_device':'dev-1'},{'id':'l2','url':'javascript:alert(1)','target_device':None},{'id':'l3','url':'https://b.example/','target_device':None}])
        self.assertEqual(self.b.tabs.count(),count+2)
        self.assertIn(('DELETE','/rest/v1/nova_sent_links?id=eq.l1'),[(m,p) for m,p,_,_ in self.calls])
        callback(200,[{'id':'l3','url':'https://b.example/','target_device':None}])
        self.assertEqual(self.b.tabs.count(),count+2)
    def test_room_start_copies_link_and_broadcasts_pages(self):
        self.b.cloud_start_room();method,path,_,callback=self.calls[-1];self.assertEqual(path,'/rest/v1/nova_rooms')
        with patch.object(self.b.updater,'notify'):callback(201,[{'id':'room-9'}])
        self.assertTrue(QApplication.clipboard().text().endswith('/room/room-9'))
        view=self.b.current();view.url=lambda:QUrl('https://live.example/');view.title=lambda:'Live'
        self.b.cloud_room_page(view)
        broadcast=[b for m,p,b,_ in self.calls if p=='/realtime/v1/api/broadcast'][-1]
        self.assertEqual(broadcast['messages'][0]['topic'],'nova-room-room-9');self.assertEqual(broadcast['messages'][0]['payload']['url'],'https://live.example/')
        with patch.object(self.b.updater,'notify'):self.b.cloud_stop_room()
        self.assertIsNone(self.b.cloud_room)

if __name__=='__main__':unittest.main()
