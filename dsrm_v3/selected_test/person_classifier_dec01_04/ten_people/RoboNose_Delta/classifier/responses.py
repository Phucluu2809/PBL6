"""Trial-local responses. Only the training folds are allowed to fit a scaler."""
import numpy as np

FLOOR = np.array([.000375]*4 + [.001, .05])
CONFIGS = {k:[(k,"012345",1.)] for k in
           ("D30","D60","V1M","L3F36","PSTD","MSTD","PMAD","LOG","FUSE","ROB")}
for source in ("D30","L3F36","LOG","FUSE","PSTD"):
    CONFIGS["K_"+source]=CONFIGS[source]


def anchor(block):
    # Gas is already in log space. For V1 and V5 take the median in ohms first.
    ref = np.median(block,axis=0)
    ref[4] = np.log(np.median(np.exp(block[:,4])))
    return ref


def response(key, signal):
    b,e,pre = signal
    if b.shape!=(60,6) or e.shape!=(120,6):
        raise ValueError("Expected 60 baseline and 120 exposure samples")
    if key in ("D30","D60"):
        return e-b[-int(key[1:]):].mean(0)
    if key=="LOG":
        ref=b[-30:].mean(0)
        ref[4]=np.log(np.exp(b[-30:,4]).mean())
        x=e-ref
        x[:,[0,2,3]]=np.log(e[:,[0,2,3]]/ref[[0,2,3]])
        return x
    if key in ("V1M","L3F36"):
        x=e-anchor(b[-30:])
    else:
        ref=anchor(b if key in ("MSTD","ROB") else (pre if pre is not None else b[-30:]))
        if key in ("PMAD","ROB"):
            noise=1.4826*np.median(abs(b-np.median(b,axis=0)),axis=0)
        elif key in ("PSTD","MSTD"):
            noise=b.std(0)
        else:
            raise ValueError("Unknown response")
        x=(e-ref)/np.maximum(noise,FLOOR)
    if key in ("L3F36","ROB"):
        x[1:-1]=(x[:-2]+6*x[1:-1]+x[2:])/8
    return x


def features(key, signal):
    key=key.removeprefix("K_")
    if key=="FUSE":
        return np.concatenate([features(k,signal) for k in ("LOG","MSTD","PSTD")])
    x=response(key,signal)
    if key in ("L3F36","ROB"):
        t=np.linspace(-1,1,120)
        q10,q90=np.quantile(x,[.1,.9],axis=0)
        windows=np.median(x.reshape(4,30,6),axis=1)
        return np.vstack([windows,q90-q10,(t@x)/(t@t)]).T.ravel()
    return x.reshape(8,15,6).mean(1).ravel()
