from itertools import combinations
import numpy as np
from .config import CHANNELS, GROUPS

AMP=['max','min','absmax','mean','median','late','auc+','auc-']
KIN=['slope0','slope45','slope90','maxDiff','minDiff','peakTime']


def columns(n):
    out=[]
    def add(g,ids,name,unit,window,formula):
        label='-'.join(CHANNELS[i] for i in ids)+'.'+name
        out.append(dict(name=label,group=g,ids=ids,unit=unit,window=window,formula=formula))
    for g in GROUPS[:3]:
        for i in range(n):
            u='mV' if i<4 else ('100 ln(R/R0)' if i==4 else '%RH')
            if g=='amp':
                for j,name in enumerate(AMP):
                    add(g,[i],name,u+(' s' if j>=6 else ''),'90:120' if j==5 else '0:120',
                        ['max Y','min Y','max |Y|','mean Y','median Y','median Y',
                         'trapz(max(Y,0))','trapz(max(-Y,0))'][j])
            elif g=='time':
                for j in range(0,120,20):
                    add(g,[i],'t'+str(j),u,f'{j}:{j+20}','median Y')
            else:
                for j,name in enumerate(KIN):
                    k=[0,45,90,0,0,0][j]
                    add(g,[i],name,'s' if j==5 else u+'/s',f'{k}:{k+30}' if j<3 else '0:120',
                        (['OLS slope']*3+['max diff(B)/5','min diff(B)/5','5 argmax |B|+2'])[j])
    for i,j in combinations(range(n),2):
        add('rel',[i,j],'rho','1','0:120','Pearson(Bi,Bj)')
        add('rel',[i,j],'contrast','1','90:120','(ai-aj)/(|ai|+|aj|+eps)')
    return out


def slope(x):
    w=np.arange(x.shape[-1])-(x.shape[-1]-1)/2
    return x@w/(w@w)


def response(signals,n=5):
    b,e=[np.array(a[:n],dtype=float,copy=True) for a in signals]
    if b.shape!=(n,60) or e.shape!=(n,120):
        raise ValueError('phase shape')
    ok=np.isfinite(b).all(1)&np.isfinite(e).all(1)
    ok[4] &= (b[4]>0).all() and (e[4]>0).all()
    b[~ok]=np.nan
    e[~ok]=np.nan
    anchor=np.median(b[:,-30:],1)
    y=e-anchor[:,None]
    if ok[4]:
        y[4]=100*np.log(e[4]/anchor[4])
        b[4]=100*np.log(b[4])
    return dict(y=y,blocks=np.median(y.reshape(n,24,5),2),anchor=anchor,
                std=b.std(1,ddof=1),slope=slope(b),late=np.median(y[:,-30:],1))


def extract(t,h):
    y,b=t['y'],t['blocks']
    trap=lambda x: (x[:,1:-1].sum(1)+(x[:,0]+x[:,-1])/2)
    amp=np.stack([y.max(1),y.min(1),abs(y).max(1),y.mean(1),np.median(y,1),t['late'],
                  trap(y.clip(min=0)),trap((-y).clip(min=0))],1)
    time=np.median(y.reshape(len(y),6,20),2)
    diff=np.diff(b,axis=1)/5
    peak=np.where(np.ptp(b,axis=1)>t['std'],5*np.argmax(abs(b),1)+2,np.nan)
    kin=np.stack([slope(y[:,k:k+30]) for k in (0,45,90)]+[diff.max(1),diff.min(1),peak],1)
    a=t['late']/np.asarray(h,float)
    z=b-b.mean(1,keepdims=True)
    sd=b.std(1)
    rel=[]
    for i,j in combinations(range(len(y)),2):
        rho=z[i]@z[j]/(24*sd[i]*sd[j]) if sd[i]>1e-12 and sd[j]>1e-12 else np.nan
        rel.extend([rho,(a[i]-a[j])/(abs(a[i])+abs(a[j])+1e-12)])
    return np.concatenate([amp.ravel(),time.ravel(),kin.ravel(),rel])
