import os,sys,time,unittest,uuid,json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from yoru import room_link,playback_target,ORIGIN,PROBE

class Rules(unittest.TestCase):
    def test_create_button_opens_public_site(self):
        from unittest.mock import Mock
        from yoru import Yoru
        controller=Mock();controller.origin=None
        with patch.object(sys,'argv',['NovaYoru','--yoru-preview']):Yoru.open_site(controller)
        self.assertEqual(controller.browser.new_tab.call_args.args[0].toString(),ORIGIN)
    def test_trusted_room_origin_only(self):
        room=str(uuid.uuid4());self.assertEqual(room_link(ORIGIN+'/?room='+room),(ORIGIN,room))
        for url in ['https://evil.example/?room='+room,ORIGIN+'.evil.example/?room='+room,ORIGIN+'/?room=bad']:
            with patch.dict(os.environ,{'NOVA_YORU_TEST':'0'}):self.assertIsNone(room_link(url))
    def test_playback_target_advances_only_while_playing(self):
        self.assertEqual(playback_target({'position':10,'playing':True,'updated':1000},2000,.5),11.5)
        self.assertEqual(playback_target({'position':10,'playing':False,'updated':1000},5000,1),10)

class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app=QApplication.instance() or QApplication([]);cls.app.setApplicationName('NovaYoruTest-'+uuid.uuid4().hex)
    def wait(self,seconds):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:self.app.processEvents();time.sleep(.01)
    def result(self,frame,script):
        found=[];frame.runJavaScript(script,0,found.append);deadline=time.monotonic()+6
        while not found and time.monotonic()<deadline:self.app.processEvents();time.sleep(.01)
        self.assertTrue(found,'JavaScript callback timed out');return found[0]
    def test_panel_and_player_commands(self):
        from main import Browser,Qt,QUrl
        from PySide6.QtWebEngineCore import QWebEngineSettings
        b=Browser();b.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True);b.show()
        try:
            self.assertIn(b.yoru.action,b.bar.actions());b.yoru.show();self.assertFalse(b.yoru.dock.isHidden())
            v=b.current();v.page().settings().setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture,False)
            v.page().setHtml('<video controls muted src="https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.webm"></video>',QUrl('https://example.test/'))
            frame=v.page().mainFrame();deadline=time.monotonic()+20;sample=None
            while time.monotonic()<deadline:
                self.wait(.25);raw=self.result(frame,PROBE)
                if raw:sample=json.loads(raw);break
            self.assertIsNotNone(sample,'Demo video metadata not loaded')
            self.result(frame,'window.__novaYoruApply({position:2,playing:true});');self.wait(.8)
            playing=json.loads(self.result(frame,PROBE));self.assertFalse(playing['paused']);self.assertGreater(playing['position'],2)
            self.result(frame,'window.__novaYoruApply({position:2,playing:false});');self.wait(.4)
            paused=json.loads(self.result(frame,PROBE));self.assertTrue(paused['paused']);self.assertAlmostEqual(paused['position'],2,delta=.2)
            v._yoru_active=True;b.pause_view(v);self.assertFalse(getattr(v,'_nova_suspended',False))
            self.result(frame,'window.__novaYoruDetach();');self.assertEqual(self.result(frame,'document.querySelector("video").playbackRate'),1)
        finally:b.close();b.deleteLater();self.wait(.2)

if __name__=='__main__':unittest.main()
