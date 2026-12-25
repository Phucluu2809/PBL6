"""Post-inference diagnostics. No signal from WAIT or recovery enters J3."""
import numpy as np
from .config import PEOPLE, PAIRS, CHANNELS, read
from .features import response

AB=['DP','DT','PT']


def fmt(x):
    if x is None or not np.isfinite(x):
        return '—'
    if abs(x)>1e5:
        return f'{x:.5e}'
    if 0<abs(x)<.001:
        return f'{x:.3g}'
    return f'{x:.3f}'


def nums(values):
    return ' / '.join(fmt(x) for x in values)


def diag(t):
    signal=response(t['signals'])
    def relative(a):
        v=a[:5]-signal['anchor'][:,None]
        v[4]=100*np.log(a[4]/signal['anchor'][4])
        return v
    wait,recovery=map(relative,t['diag'])
    return signal, wait, recovery


def plot(out,d,q,refs):
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(5,1,figsize=(10,8),sharex=True)
    for i,t in enumerate(refs+[q]):
        sig,w,r=diag(t)
        b=t['signals'][0][:5]-sig['anchor'][:,None]
        b[4]=100*np.log(t['signals'][0][4]/sig['anchor'][4])
        for ax,k in zip(axes,range(5)):
            for j,(x,y) in enumerate([(-150,b[:,-60:]),(-90,w[:,-90:]),(0,sig['y']),(120,r)]):
                ax.plot(np.arange(y.shape[1])+x,y[k],color=['#1576b5','#cc5b15','#188361','#261744'][i],
                        lw=1.6 if i==3 else 1,ls='--' if i==3 else '-',label=t['label'] if j==0 else None)
    end=120+max(t['counts']['RECOVERY'] for t in refs+[q])
    for k,ax in enumerate(axes):
        ax.set_ylabel(CHANNELS[k]+(' (mV)' if k<4 else ' (100 Δln R)'))
        ax.axvspan(-90,0,color='#a4b9d1',alpha=.2)
        ax.axvspan(120,end,color='#addcc5',alpha=.3)
        ax.axhline(0,lw=.6,color='gray')
        ax.set_xlim(-150,end)
    axes[0].legend(ncol=4,loc='lower center',bbox_to_anchor=(.5,1))
    axes[-1].set_xlabel('Giây trong các pha ghép lại  ·  Nền −150   /   WAIT −90   /   Exposure 0   /   Recovery 120')
    fig.suptitle(f"{d:02}/12  •  {q['label']} (nét đứt) và ba chuẩn  •  Trừ nền theo J3")
    fig.tight_layout(rect=(0,0,1,.94))
    fn=q['id']+'.png'
    fig.savefig(out/fn,dpi=115)
    plt.close(fig)
    return fn


def cases(out,tests,rows,stats,cal):
    by={(t['day'],t['label']):t for t in tests}
    features=read(out/'features.json')['5']
    text=[]
    add=text.append
    for row in rows:
        if not row['B']:
            continue
        d,key=row['day'],row['q']
        q=by[d,key]
        refs=[by[d,k] for k in row['refs']]
        p=row['pred']
        folder=out/f'{d}_00'
        tr=read(folder/(q['id']+'.json'))
        state=read(folder/'model.json')['state']
        fn=plot(out,d,q,refs)
        add(f"### {d:02}/12 · {key} · {q['id'][:8]} · "+('A và B' if row['A'] else 'chỉ B'))
        add(f"Phiên {q['sid'][:8]}, chuẩn {state['refs'][0]['id'][:8]} / {state['refs'][1]['id'][:8]} / {state['refs'][2]['id'][:8]} (D/P/T). "
            f"{q['start']}, sau {q['previous']} khoảng {q['gap']:.1f} giây. WAIT / phục hồi {q['counts']['WAIT_EXPOSURE']} / {q['counts']['RECOVERY']} điểm. "
            f"Nền {q['temp']:.2f} °C, RH {np.median(q['signals'][0][5]):.2f}%, {q['edge']} điểm qua biên ngữ cảnh. "
            f"Thật **{q['person']}**, V4 / Gallery / J3 **{p['V4']} / {p['Gallery']} / {p['J3']}**. "
            f"Phiếu D/P/T {nums(tr['votes'])}, tổng margin {nums(tr['scores'])}, quy tắc {tr['rule']}.")
        add('| Cặp | d đầu | d sau | Margin | Thắng | Cột | Khối lượng |\n|---|---:|---:|---:|---|---:|---:|')
        for i,b in enumerate(tr['parts']):
            m=b['margin']
            winner=AB[i][0 if m>0 else 1] if abs(m)>1e-12 else 'hòa'
            add(f"|{AB[i]}|{b['d'][0]:.6f}|{b['d'][1]:.6f}|{m:.6g}|{winner}|{b['count']}|{b['mass']:.4f}|")
        a=PEOPLE.index(q['person'])
        other=next((p[k] for k in ('J3','V4','Gallery') if p[k]!=q['person']),None)
        if other is None:
            other=PEOPLE[min([v for v in range(3) if v!=a],key=lambda v:abs(tr['parts'][PAIRS.index(tuple(sorted((v,a))))]['margin']))]
        b=PEOPLE.index(other)
        idx=PAIRS.index(tuple(sorted((a,b))))
        direction=1 if a<b else -1
        part=tr['parts'][idx]
        contrib=direction*np.array(part['c'])
        channel=direction*np.array(part['channels'])
        add(f"\n**{q['person']} so với {other}**. Dấu dương ủng hộ người thật. Tổng theo biên độ / thời gian / động học / quan hệ bằng {nums(direction*np.array(part['groups']))}. Theo A0 / A1 / A2 / A3 / gas bằng {nums(channel)}. Chênh khoảng cách {contrib.sum():+.5f}.")
        add('| Cột | Gốc X / thật / đối thủ | z X / thật / đối thủ | r | s | w | Đóng góp |\n|---|---|---|---:|---:|---:|---:|')
        ids=[t['id'] for t in (q,refs[a],refs[b])]
        fields=list(np.argsort(-contrib)[:2])+list(np.argsort(contrib)[:2])
        for j in fields:
            vals=[nums([features[u][k][j] for u in ids]) for k in (0,1)]
            add(f"|{cal['columns'][j]['name']}|{vals[0]}|{vals[1]}|{cal['r'][j]:.3f}|{fmt(state['tables'][idx]['s'][j])}|{part['w'][j]:.5f}|{contrib[j]:+.5f}|")
        z=np.array(features[q['id']][1],float)
        j=np.nanargmax(abs(z))
        add(f"\nCột có |z| lớn nhất là {cal['columns'][j]['name']} ({fmt(z[j])}), trọng số {part['w'][j]:.5f}, đóng góp {contrib[j]:+.5f}.")
        # Counterfactual inspection, after ground truth is available.
        mode='sensor_'+str(np.argmin(channel))
        alt=stats['A'][mode]
        add(f"Kiểm tra hồi cứu khi bỏ {CHANNELS[int(mode[-1])]} cho cả tập. Mẫu này thành **{p[mode]}**. Trên A sửa {alt['fixed']}, mất {alt['lost']} lượt đúng. "
            f"Trọng số chung cho {p['global']}, bỏ độ lặp cho {p['no_repeat']}, loại cột gần hằng cho {p['audit_scale']}.")
        add(f'![Năm kênh của {key} và ba chuẩn](FIGURES/{fn})')
        add('| Lượt · kênh | Nền | SD | Dốc/s | WAIT cuối | E đầu / giữa / cuối | Đỉnh có dấu | AUC + / − | Dư |\n|---|---:|---:|---:|---:|---|---:|---|---:|')
        for t in refs+[q]:
            signal,w,rec=diag(t)
            for k,y in enumerate(signal['y']):
                f=features[t['id']][0]
                add(f"|{t['label']} · {CHANNELS[k]}|{fmt(signal['anchor'][k])}|{fmt(signal['std'][k])}|{fmt(signal['slope'][k])}|{fmt(np.median(w[k,-30:]))}|{nums([np.median(y[j:j+30]) for j in (0,45,90)])}|{fmt(y[np.argmax(abs(y))])}|{nums(f[k*8+6:k*8+8])}|{fmt(np.median(rec[k,-10:]))}|")
        add('')
    return '\n'.join(text)
