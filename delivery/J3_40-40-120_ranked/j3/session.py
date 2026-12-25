"""Portable one-shot enrollment. No training or update with query labels."""
import csv
from dataclasses import dataclass
from pathlib import Path
import json
import math
import numpy as np

from .config import CONFIG, pairs_for, clean, sha
from .pairwise_model import PairwiseAdaptiveMatcher
from .quality import Sample, extract, separate, THRESHOLD
from .signals import validity

from .parameters import calibration
from .profile import PROFILE, window
KEYS = [(k+'_voltage_v', k) for k in ('tgs2602', 'mq3_1', 'mq135_2', 'mq3_2')]
KEYS.append(('gas_resistance_ohm', 'gas'))


def read_json(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))


@dataclass
class Trial:
    quality: Sample
    signals: tuple
    boot: str
    start: float
    end: float
    signal_id: str
    wait: np.ndarray | None = None


def from_arrays(b, e, sid, uid, raw_sha, boot, start, end, *, test_mode=True):
    # Matrices are time by channel, analog in mV and gas in ohms.
    if b.shape!=(40,5) or e.shape!=(120,5):
        raise ValueError('J3_40-40-120 cần đúng 40 điểm nền và 120 điểm tín hiệu trên 5 kênh.')
    if not all((sid,uid,boot)) or not (math.isfinite(start) and math.isfinite(end) and end>start):
        raise ValueError('Thiếu ID hoặc mốc thời gian không hợp lệ.')
    def logged(a):
        x=a.copy()
        if (x[:,4]<=0).any():
            raise ValueError('Điện trở gas phải dương.')
        x[:,4]=100*np.log(x[:,4])
        return x
    quality=extract(logged(b),logged(e),sid,uid,raw_sha,test_mode=test_mode)
    signals=(b.T,e.T)
    signal_id=sha([np.asarray(v,dtype='<f8').tobytes().hex() for v in signals])
    return Trial(quality,signals,boot,start,end,signal_id)


def load(folder,*,test_mode=True):
    folder=Path(folder)
    m=read_json(folder/'metadata.json')
    if (m['schema']!='robonose.dataset.v1' or m['mode']!='HARDWARE' or
            m['status']!='COMPLETE' or m.get('export_finalized') is not True):
        raise ValueError(f'{folder} cần là lượt HARDWARE v1 đã hoàn tất và xuất xong.')
    blob=(folder/'raw.csv').read_bytes()
    rows=list(csv.DictReader(blob.decode('utf-8-sig').splitlines(),strict=True))
    return from_rows(m,rows,sha(blob),test_mode=test_mode)


def from_rows(m,rows,raw_hash,*,test_mode=True):
    """Validate a finalized export or an immutable copy of completed input phases."""
    folder=m['trial_id']
    if (not rows or len(rows)!=m['rows'] or len({r['boot_id'] for r in rows})!=1 or
            any(r['trial_id']!=m['trial_id'] or r['session_id']!=m['session_id']
                or r['mode']!='HARDWARE' for r in rows)):
        raise ValueError(f'{folder} có ID hoặc số dòng không khớp.')
    start,end=float(m['started_mono_s']),float(m['finished_mono_s'])
    baseline,active,wait=window(m,rows,include_wait=True)
    def values(group):
        for r in group:
            if (r['air_path_commanded']!='SAMPLE' or float(r['pump_pwm_pct'])!=80 or
                    r['profile_id']!=CONFIG['profile'] or
                    not all(validity(r,k,s,True) is True for k,s in KEYS) or
                    any(abs(int(r[s+'_adc_count']))>=32767 for _,s in KEYS[:4])):
                raise ValueError(f'{folder} có điểm không hợp lệ hoặc sai cấu hình ở seq {r.get("seq")}.')
        a=np.array([[float(r[k]) for k,_ in KEYS] for r in group])
        a[:,:4]*=1000
        return a
    b,e=values(baseline),values(active)
    trial=from_arrays(b,e,m['session_id'],m['trial_id'],raw_hash,rows[0]['boot_id'],start,end,
                      test_mode=test_mode)
    trial.wait=values(wait).T
    if (trial.wait[4]<=0).any():
        raise ValueError('Điện trở gas trong WAIT phải dương.')
    return trial


def preview_trial(snapshot):
    """Score an immutable RoboNose hardware snapshot without accessing the device."""
    t=snapshot.get("trial") or {}
    uid=t.get("trial_id")
    if (snapshot.get("mode")!="HARDWARE" or snapshot.get("fault") or not uid
            or t.get("status") not in ("ACTIVE","COMPLETE")
            or snapshot.get("phase") not in ("WAIT_RECOVERY","RECOVERY","WAIT_FINISH","WAIT_NAME")):
        raise ValueError("Chưa có lượt hợp lệ sau Exposure.")
    rows=[r for r in snapshot["history"] if r.get("trial_id")==uid
          and r.get("phase") in ("BASELINE","WAIT_EXPOSURE","EXPOSURE")]
    if not rows:
        raise ValueError("Chưa có dữ liệu của lượt hiện tại.")
    meta=dict(t,rows=len(rows),session_id=rows[0]["session_id"],finished_mono_s=snapshot["now"])
    return from_rows(meta,rows,sha(rows))


def preview(snapshot,record,cal):
    return dict(preview=True,**predict(record,cal,preview_trial(snapshot)))


def quality_info(t):
    return dict(trial_id=t.quality.uid,Q=round(t.quality.quality,3),
                weak=bool(t.quality.quality<THRESHOLD),
                channel_Q=t.quality.channels.round(3).tolist())


def enroll(banks,cal,*,test_mode=True):
    labels=list(banks)
    if len(labels)<2 or any(not k.strip() or k!=k.strip() or not banks[k] for k in labels):
        raise ValueError('Cần ít nhất 2 người có tên riêng, mỗi người ít nhất một mẫu đăng ký.')
    pool=[t for group in banks.values() for t in group]
    origins={(t.quality.session,t.boot) for t in pool}
    if not test_mode and len(origins)!=1:
        raise ValueError('Khác phiên hoặc lần khởi động thiết bị.')
    if any(len({getattr(t.quality,k) for t in pool})!=len(pool) for k in ('uid','sha')) or len({t.signal_id for t in pool})!=len(pool):
        raise ValueError('Trùng mẫu đăng ký.')
    selected,similarity,selection=separate([[t.quality for t in banks[k]] for k in labels],
                                           details=True,test_mode=test_mode)
    by_id={t.quality.uid:t for t in pool}
    refs=[by_id[v.uid] for v in selected]
    model=PairwiseAdaptiveMatcher(cal,mode='only_time')
    model.enroll([dict(person=label,sid=t.quality.session,id=t.quality.uid,sha=t.quality.sha,
                       signals=t.signals) for label,t in zip(labels,refs)],test_mode=test_mode)
    # Persist only the encoded references and enrollment guards, not raw measurements.
    body=clean(dict(version=1,profile=PROFILE,segments=cal['windows'],calibration=sha(cal),
                    session=pool[0].quality.session,boot=pool[0].boot,cutoff=max(t.end for t in pool),
                    ids=[t.quality.uid for t in pool],raw_hashes=[t.quality.sha for t in pool],
                    signals_used=[t.signal_id for t in pool],selected={k:quality_info(t) for k,t in zip(labels,refs)},
                    max_similarity=similarity,selection=selection,state=model.state))
    if test_mode:
        body.update(test_mode=True,origins=sorted([list(x) for x in origins]))
        if len(origins)>1:
            body.update(session=None,boot=None,cutoff=None)
    return dict(body=body,checksum=sha(body))


def restore(record,cal):
    b=record['body']
    if record['checksum']!=sha(b) or b['version']!=1:
        raise ValueError('Tệp phiên không toàn vẹn hoặc không tương thích.')
    if b.get('profile')!=PROFILE:
        raise ValueError('Hãy đăng ký lại bằng bản J3_40-40-120 trước khi đối sánh.')
    if b['segments']!=cal['windows'] or b['calibration']!=sha(cal):
        raise ValueError('Đã đổi SO_DOAN hoặc tham số. Đăng ký lại vào tệp phiên mới hoặc phục hồi cấu hình cũ.')
    model=PairwiseAdaptiveMatcher(cal,mode='only_time')
    state=dict(b['state'])
    names=[r['person'] for r in state['refs']]
    n=len(names)
    if (n<2 or len(set(names))!=n or set(names)!=set(b['selected'])
            or len(state['p'])!=n or len(state['hashes'])!=n
            or len(state['tables'])!=n*(n-1)//2+1):
        raise ValueError('Số chuẩn hoặc bảng so cặp không khớp với danh sách người.')
    state['p']=np.asarray(state['p'],float)
    state['tables']=[{k:np.asarray(v,float) for k,v in t.items()} for t in state['tables']]
    model.state=state
    return model


def predict(record,cal,query,*,retrospective=False,test_mode=True):
    model=restore(record,cal)
    b=record['body']
    q=query.quality
    if b.get('test_mode') and not test_mode:
        raise ValueError('Bộ chuẩn thử nghiệm cần chế độ test.')
    if not test_mode and (q.session!=b['session'] or query.boot!=b['boot']):
        raise ValueError('Mẫu thử khác phiên hoặc khác lần khởi động.')
    if q.uid in b['ids'] or q.sha in b['raw_hashes'] or query.signal_id in b['signals_used']:
        raise ValueError('Lượt này đã tham gia đăng ký, kể cả ứng viên L2 không chọn.')
    if not (test_mode or retrospective) and query.start<=b['cutoff']:
        raise ValueError('Phải đo mẫu thử sau khi toàn bộ lượt đăng ký kết thúc.')
    r=model.predict(query.signals)
    if r['pred'] is None:
        raise ValueError('Không đủ thông tin chung giữa các mẫu.')
    names=[x['person'] for x in model.state['refs']]
    pairs=[dict(left=names[i],right=names[j],margin=round(float(p['margin']),6))
           for (i,j),p in zip(pairs_for(len(names)),r['parts'])]
    return clean(dict(**quality_info(query),cross_session=(q.session,query.boot)!=(b['session'],b['boot']),
                      winner=r['pred'],votes=dict(zip(names,r['votes'])),
                      rule=r['rule'],pairs=pairs,weak_refs=[k for k,v in b['selected'].items() if v['weak']]))
