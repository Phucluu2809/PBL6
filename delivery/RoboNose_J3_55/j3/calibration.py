"""Fixed non-overlapping windows for one J3 only_time variant."""
import numpy as np
from .features import response


def boundaries(count):
    if not 1 <= count <= 120:
        raise ValueError("Expected 1 to 120 nonempty windows")
    return np.rint(np.linspace(0,120,count+1)).astype(int)


def medians(signals, count):
    cuts=boundaries(count)
    b,e=signals
    if b.shape!=(5,60) or e.shape!=(5,120):
        # Test recordings use the same calibrated windows, with no resampling.
        if b.shape[0]!=5 or b.shape[1]<30 or e.shape[0]!=5 or e.shape[1]<cuts[1]:
            raise ValueError("Không đủ dữ liệu cho đoạn J3 đầu tiên.")
        anchor=np.median(b[:,-30:],axis=1)
        y=e-anchor[:,None]
        y[4]=100*np.log(e[4]/anchor[4])
        out=np.full((5,count),np.nan)
        for j,(lo,hi) in enumerate(zip(cuts,cuts[1:])):
            if hi<=y.shape[1]:
                out[:,j]=np.median(y[:,lo:hi],axis=1)
        return out.ravel()
    y=response(signals,5)['y']
    if 120 % count:
        return np.stack([np.median(y[:,a:b],axis=1) for a,b in zip(cuts,cuts[1:])],axis=1).ravel()
    return np.median(y.reshape(5,count,120//count),axis=2).ravel()


def transform(signals,cal):
    f=medians(signals,cal['windows'])
    return f,(f-np.asarray(cal['center'],float))/np.asarray(cal['scale'],float)
