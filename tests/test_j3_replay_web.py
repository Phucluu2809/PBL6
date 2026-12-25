"""Local HTTP integration tests using generated records, no device or serial session."""
import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from robonose_s3 import l2_web
from robonose_s3.web_server import RoboNoseWebServer


def sample(root, uid, sid, offset, level, base=40, exposure=120):
    folder = root / uid
    folder.mkdir()
    rows, intervals = [], []
    for phase,n in [('BASELINE',base),('WAIT_EXPOSURE',40),('EXPOSURE',exposure),('RECOVERY',30)]:
        intervals.append(dict(phase=phase,start_mono_s=offset,end_mono_s=offset+n,planned_s=n))
        for i in range(n):
            row = dict(phase=phase,mode='HARDWARE',boot_id=sid+'-boot',session_id=sid,
                       trial_id=uid,mono_s=offset+i+.5,seq=len(rows)+1,pump_pwm_pct=80,
                       profile_id='s3_bringup_300_100_t2h2p4.v1',
                       air_path_commanded='FILTERED_AIR' if phase=='RECOVERY' else 'SAMPLE',
                       gas_valid=True,heater_stable=True,new_data=True)
            x = level*(1+i/100) if phase=='EXPOSURE' else i%3/100
            for key in ('tgs2602','mq3_1','mq135_2','mq3_2','bme688'):
                row[key+'_fresh']=row[key+'_valid']=True
                row[key+'_status']='OK'
                if key!='bme688':
                    row[key+'_adc_count']=5000
                    row[key+'_voltage_v']=1+x/1000
            row['gas_resistance_ohm']=100000+100*x
            rows.append(row)
        offset+=n
    meta=dict(schema='robonose.dataset.v1',mode='HARDWARE',status='COMPLETE',
              trial_id=uid,session_id=sid,export_finalized=True,rows=len(rows),
              started_mono_s=intervals[0]['start_mono_s'],finished_mono_s=offset,
              intervals=intervals)
    (folder/'metadata.json').write_text(json.dumps(meta),encoding='utf8')
    with (folder/'raw.csv').open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    return meta,rows


class WebReplay(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        sample(root,'a','s1',400,5,60)
        sample(root,'a2','s2',800,6,40,100)
        sample(root,'b','s1',1200,-7)
        sample(root,'copy','s2',800,5,60)
        meta,rows=sample(root,'q','s1',0,5.2)
        self.snap=dict(mode='HARDWARE',phase='RECOVERY',now=205,
                       trial=dict(trial_id='q',status='ACTIVE',started_mono_s=0,
                                  intervals=meta['intervals'][:3]),
                       history=[r for r in rows if r['phase']!='RECOVERY'])
        self.on_message=lambda text: None
        self.snapshot=lambda: self.snap
        folders={p.name:str(p) for p in root.iterdir()}
        mock=patch.object(l2_web,'catalog',return_value=([],folders))
        mock.start()
        self.addCleanup(mock.stop)
        server=RoboNoseWebServer(self,root,port=0)
        self.url=server.start()
        self.addCleanup(server.stop)

    def api(self,choices=None,**extra):
        if choices is None:
            request=self.url+'/api/l2/live'
        else:
            data=json.dumps(dict(segments=55,choices=choices,**extra)).encode()
            request=Request(self.url+'/api/l2',data,{'Content-Type':'application/json'})
        with urlopen(request,timeout=20) as response:
            return json.load(response)

    def test_live_equals_export_with_earlier_query(self):
        self.assertEqual(self.api(),dict(phase='RECOVERY',trial_id='q',ready=True))
        refs={'a':'A','b':'B'}
        result=self.api(refs,live_trial_id='q')['results'][0]
        self.assertTrue(result.pop('preview'))
        self.assertTrue(result['early'])
        self.assertEqual(result['winner'],'A')
        saved=self.api(dict(refs,q='?'))['results'][0]
        self.assertFalse(saved.pop('preview'))
        self.assertEqual(result,saved)
        self.assertEqual(self.snap['trial']['status'],'ACTIVE')

    def test_mixed_sessions_multiple_refs_and_short_exposure(self):
        v=self.api({'a':'A','a2':'A','b':'B','q':'?'})
        self.assertTrue(v['results'][0]['mixed'])
        self.assertFalse(v['results'][0]['early'])
        self.assertEqual(len(v['selected']),2)
        self.assertEqual(self.api({'a2':'A','b':'B','q':'?'})['results'][0]['winner'],'A')
        self.assertEqual(self.api({'a':'A','b':'B','a2':'?'})['results'][0]['exposure'],100)

    def test_reject_duplicate_and_missing_point(self):
        self.assertIn('error',self.api({'a':'A','b':'B','copy':'?'})['results'][0])
        self.snap['history'].pop()
        self.assertIn('error',self.api({'a':'A','b':'B'},live_trial_id='q')['results'][0])

    def test_preview_guards(self):
        for key,value in (('mode','SIMULATED'),('fault','stop'),('phase','EXPOSURE')):
            with patch.dict(self.snap,{key:value}):
                self.assertFalse(self.api()['ready'])
        with patch.dict(self.snap['trial'],status='ABORTED'):
            self.assertFalse(self.api()['ready'])
        for uid in ('other','a'):
            with self.assertRaises(HTTPError) as err:
                self.api({'a':'A','b':'B'},live_trial_id=uid)
            self.assertEqual(err.exception.code,400)
