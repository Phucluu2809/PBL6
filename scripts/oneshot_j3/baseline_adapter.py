from .config import ROOT, read, PEOPLE
import sys


class Baselines:
    def __init__(self,tests):
        self.snap=read(ROOT/'scripts/oneshot_dec/pi_reference.json')
        assert self.snap['hashes']=={t['id']:t['sha'] for t in tests}
        repo=ROOT/'runtime/pi_demo_review'
        self.engine=None
        if not (repo/'BAN_GIAO_ROBONOSE_3_MODELS/predict.py').exists():
            return
        sys.path.insert(0,str(repo))
        import robonose_s3
        robonose_s3.__path__.insert(0,str(repo/'robonose_s3'))
        from product.backend.collection_protocol import collection_protocol
        from product.ai_extensions.gallery_z_bme.runtime import GalleryRuntime
        self.engine=GalleryRuntime(repo/'models/rescnn64/20261119_053351_6b8717',ROOT/'data',1)
        assert self.engine.statuses['IDENTIFICATION']['status']=='READY'
        self.samples={}
        for t in tests:
            raw=ROOT/t['path']
            meta=read(raw.with_name('metadata.json'))
            assert t['counts']['WAIT_EXPOSURE'] in (90,91)
            cfg=dict(meta['config'],wait_prepare_s=30,wait_stabilize_s=60)
            self.samples[t['id']]=dict(id=t['id'],raw_path=str(raw),raw_sha256=t['sha'],
                metadata=meta,config=cfg,collection_protocol_version=collection_protocol(cfg))

    def run(self,q,refs):
        result={}
        if self.engine:
            a=self.engine.execute('IDENTIFICATION',self.samples[q['id']],
                    references=[dict(self.samples[r['id']],person_id=r['person']) for r in refs])
            assert len(a['candidates'])==3
            s={c['person_id']:c['component_scores']['v4'] for c in a['candidates']}
            result=dict(Gallery=a['winner_person_id'],V4=max(s,key=s.get))
        key=' '.join(t['label'] for t in refs)
        saved=self.snap['predictions'][str(q['day'])][key]
        row=next(a for a in saved if a['query']==q['label'])
        assert row['truth']==q['person'] and row['time']==q['start'][11:19]
        labels={k:row['scores'][k]['pred'] for k in ['Gallery','v4']}
        labels['V4']=labels.pop('v4')
        if self.engine:
            assert result==labels
        return labels
