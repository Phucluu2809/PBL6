"""Render per-session tables for all models and response curves from measured data."""
from run import load,OUT,ROOT,DAYS,read_trial,hits
import numpy as np

DOCS=ROOT/'docs'
models=['Gallery','V4','K1','G','E','Siam','J3','L1']


def plot(x):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    paths={t['id']:(ROOT/t['path']).parent for t in load(ROOT/'runtime/oneshot_j3/20261220_061823_976193/timeline.json') if t['role']=='test'}
    samples={k:read_trial(paths[uid]) for k,uid in x['ids'].items()}
    fig,axes=plt.subplots(5,3,figsize=(13,10),sharex=True,sharey='row')
    fig.subplots_adjust(left=.095,right=.98,top=.84,bottom=.095,hspace=.25,wspace=.13)
    fig.text(.035,.95,'19/12   |   Hình dạng tín hiệu sau trừ nền',fontsize=21,weight='bold',color='#163a51')
    fig.text(.035,.915,'Đường đậm là chuẩn L2. Đường đứt là lượt thử cuối của từng người. Mỗi điểm là trung vị 10 giây.',fontsize=12,color='#41596c')
    colors=['#8599af','#1a7592','#dd7e24','#7c46a6']
    for col,(person,name) in enumerate(zip('DPT',['Dương','Phúc','Tài'])):
        keys=[k for k in samples if k[0]==person]
        ref=x['groups']['L2']['ref'][col]
        for row,ch in enumerate(['A0 (mV)','A1 (mV)','A2 (mV)','A3 (mV)','Gas (100 Δln R)']):
            ax=axes[row,col]
            ax.axhline(0,color='#9ba9b1',lw=.8)
            for k in keys:
                color='#05796b' if k==ref else '#c3462b' if k==keys[-1] else colors[keys.index(k)]
                ax.plot(np.arange(5,120,10),samples[k].curves[:,row],label=k,
                        color=color,lw=2.6 if k==ref else 1.9,ls='--' if k==keys[-1] else '-')
            ax.set_xlim(0,120)
            ax.set_xticks(range(0,121,30))
            ax.spines[:].set_visible(False)
            ax.grid(alpha=.18)
            ax.tick_params(length=0,pad=5)
            if col==0:
                ax.set_ylabel(ch,fontsize=10)
            if row==0:
                ax.set_title(name,weight='bold',fontsize=14,color='#163a51',pad=18)
                ax.legend(loc='lower center',bbox_to_anchor=(.5,.96),ncol=len(keys),frameon=False,fontsize=9)
            if row==4:
                ax.set_xlabel('Thời gian EXPOSURE (giây)',labelpad=8)
    fig.savefig(DOCS/'ROBONOSE_MAU_DEP_19.png',dpi=130)
    plt.close(fig)


def table(headers,records):
    return '\n'.join('|'+'|'.join(map(str,r))+'|' for r in [headers,['---']*len(headers),*records])


def fraction(g,m):
    return str(hits(g,m))+'/'+str(len(g['queries']))


def details(data):
    text=['# Phụ lục · Đối chiếu chất lượng từng mẫu và từng model',
          '[Kết luận, cách chọn chuẩn và giới hạn](ROBONOSE_MAU_DEP_TRONG_BUOI.md)',
          'Q tính trên năm cảm biến, cột A0 tới Gas là tỷ số đáp ứng trên độ dao động nền. D là Dương, P là Phúc, T là Tài. Chuỗi dự đoán đọc theo thứ tự truy vấn trong từng bảng. Tám chiều đổi chuẩn dùng chung sáu mẫu, không dùng làm điểm demo.']
    for d in DAYS:
        x=data[str(d)]
        groups=x['groups']
        text.append(f'## {d:02}/12')
        text.append(table(['Lượt','Q','A0','A1','A2','A3','Gas','Q ≥ 2'],
            [[k,f'{v:.2f}',*[f'{c:.2f}' for c in x['channels'][k]],'Có' if v>=2 else 'Không'] for k,v in x['quality'].items()]))
        text.append('### Mọi thời điểm khóa chuẩn còn đủ người kiểm tra')
        text.append(table(['Số lượt đăng ký','Chuẩn L2','Thử theo giờ',*models],
            [[k[6:],' '.join(g['ref']),' '.join(g['queries']),*[g['results'][m] for m in models]]
             for k,g in groups.items() if k.startswith('prefix') and not k.endswith('_control')]))
        text.append('### Chọn hai lượt Q cao nhất mỗi người rồi đảo vai trò')
        text.append(table(['Chuẩn','Thử','Chuẩn đo trước cả ba',*models],
            [[' '.join(g['ref']),' '.join(g['queries']),'Có' if g['live'] else 'Không',*[g['results'][m] for m in models]]
             for k,g in groups.items() if k.startswith('pair')]))
        g=groups['L2']
        text.append('### So trên cùng truy vấn sau khi khóa bộ chuẩn')
        text.append('Các cột đầu, Q cao nhất, L2 dùng cùng lượt thử **'+' '.join(g['queries'])+'**. Chuẩn đầu là D1 P1 T1, Q cao nhất là '+' '.join(groups['best']['ref'])+', L2 là '+' '.join(g['ref'])+'. Cột Q ≥ 2 chỉ chấm các truy vấn '+' '.join(groups['L2_clear']['queries'])+'. Hai cột cuối tính trên tám cách đảo vai trò ở bảng trên.')
        records=[]
        for m in g['results']:
            pairs=[hits(groups['pair'+str(i)],m) for i in range(8)]
            records.append([m,*[fraction(groups[k],m) for k in ('L2_control','best','L2','L2_clear')],g['results'][m],str(sum(pairs))+'/24',str(pairs.count(3))+'/8'])
        text.append(table(['Cấu hình','Đầu','Q cao nhất','L2','L2 và thử Q ≥ 2','Dự đoán L2','Đảo vai','Trọn bộ'],records))
    (DOCS/'ROBONOSE_MAU_DEP_CHI_TIET.md').write_text('\n\n'.join(text)+'\n',encoding='utf8')


if __name__=='__main__':
    data=load(OUT/'results.json')
    details(data)
    plot(data['19'])
    print('OK: 3 sessions, 85 configurations, 5-channel figure')
