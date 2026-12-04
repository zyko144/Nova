import json,subprocess,time,unittest
from types import SimpleNamespace
from unittest.mock import Mock
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from yoru import Yoru,playback_target

class NativeSync(unittest.TestCase):
    def test_clock_uses_fast_round_trip_and_rejects_old_revisions(self):
        controller=SimpleNamespace(room='room',state=None,rtt_samples=[])
        state={'id':'room','revision':5,'position':10,'playing':1,'updated':1000}
        self.assertTrue(Yoru.accept_state(controller,{'room':state,'serverTime':2000,'rtt':80}))
        self.assertAlmostEqual(controller.server_time,2040)
        self.assertAlmostEqual(playback_target(controller.state,controller.server_time),11.04)
        Yoru.accept_state(controller,{'room':dict(state,revision=6),'serverTime':2200,'rtt':1000})
        self.assertEqual(controller.server_time,2240)
        self.assertFalse(Yoru.accept_state(controller,{'room':dict(state,revision=4),'serverTime':9000,'rtt':2}))
        self.assertEqual(controller.state['revision'],6)
        self.assertEqual(controller.server_time,2240)

    def controller(self):
        c=Mock();c.state={'id':'room','revision':3};c.video_view=object();c.valid.return_value=True;c.shared_sync_waiting.return_value=False;c.resync_pending=False;c.command_busy=False;c.last_action=0;c.pending_action=None
        return c

    def test_command_posts_immediately_then_retries_using_conflict_state(self):
        c=self.controller();Yoru.submit_action(c,{'seq':1,'position':42,'playing':False})
        script=c.room_script.call_args.args[0]
        # Run the actual generated request path, not a reimplementation of it.
        harness="""const vm=require('node:vm');const calls=[],acks=[];let attempt=0;
const context={window:{},room:'room',token:'leader',localStorage:{getItem(){return 'participant'}},performance,Date,AbortSignal,Error,JSON,send:d=>acks.push(d),fetch:async(url,o)=>{calls.push({url,method:o?.method||'GET',body:o?.body?JSON.parse(o.body):null});if(attempt++===0)return {ok:false,status:409,json:async()=>({room:{id:'room',revision:4}})};return {ok:true,status:200,json:async()=>({room:{id:'room',revision:5},serverTime:1234})}}};
(async()=>{await vm.runInNewContext('(async()=>{'+SCRIPT+'})()',context);process.stdout.write(JSON.stringify({calls,acks}))})().catch(e=>{console.error(e);process.exitCode=1});""".replace('SCRIPT',json.dumps(script))
        result=subprocess.run(['node','-e',harness],capture_output=True,text=True,check=True)
        data=json.loads(result.stdout);self.assertEqual([r['method'] for r in data['calls']],['POST','POST']);self.assertEqual([r['body']['revision'] for r in data['calls']],[3,4]);self.assertEqual(data['acks'][0]['room']['revision'],5)
        self.assertTrue(c.command_busy)

    def test_waiting_and_unready_recovery_do_not_publish_old_actions(self):
        c=self.controller();c.shared_sync_waiting.return_value=True
        Yoru.submit_action(c,{'seq':1,'position':42,'playing':True});c.room_script.assert_not_called()
        c.shared_sync_waiting.return_value=False;c.resync_pending=True
        Yoru.submit_action(c,{'seq':1,'position':42,'playing':True});c.room_script.assert_not_called()
        c.resync_pending=False;c.command_busy=True
        Yoru.submit_action(c,{'seq':2,'position':60,'playing':False});self.assertEqual(c.pending_action['position'],60);self.assertEqual(c.last_action,0)

if __name__=='__main__':unittest.main()
