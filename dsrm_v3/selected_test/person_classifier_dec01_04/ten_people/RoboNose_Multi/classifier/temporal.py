"""Small temporal residual classifier. PyTorch is required only to train it."""
import numpy as np
from model import FLOOR

def sequence(s):
    b,e,p=s
    near=np.median(p if p is not None else b[-30:],axis=0)
    x=e.reshape(60,2,6).mean(1)
    a=x-np.median(b[-30:],axis=0)
    # No absolute baseline, no read-ahead across trial boundaries.
    return np.hstack([a,x-near,x-np.vstack([x[:1],x[:-1]])])

def fit_temporal(x,ids,weights,classes):
    import torch
    from torch import nn
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    scale=np.maximum(np.median(np.abs(x),axis=(0,1)),np.tile(FLOOR,3))
    z=torch.tensor(np.arcsinh(x/scale).transpose(0,2,1),dtype=torch.float32).contiguous()
    target=torch.tensor(ids,dtype=torch.long)
    weight=torch.tensor(weights,dtype=torch.float32)
    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.proj=nn.Conv1d(18,16,5,padding=2)
            self.context=nn.Conv1d(16,16,5,padding=4,dilation=2)
            self.dropout=nn.Dropout(.25)
            self.out=nn.Linear(16*5,len(classes))
        def forward(self,z):
            a=torch.tanh(self.proj(z))
            y=a+torch.tanh(self.context(a))
            pool=torch.cat([y.reshape(len(z),16,4,15).mean(3),y.amax(2,keepdim=True)],2)
            return self.out(self.dropout(pool.flatten(1)))
    nets=[]
    ref=[]
    for seed in (86,137):
        torch.manual_seed(seed)
        net=Net()
        opt=torch.optim.AdamW(net.parameters(),lr=.007,weight_decay=.025)
        for step in range(42):
            gain=1+.13*torch.randn(len(z),6,1).repeat(1,3,1)
            noisy=z*gain+.035*torch.randn_like(z)
            logits=net(noisy)
            loss=(nn.functional.cross_entropy(logits,target,reduction="none",label_smoothing=.08)*weight).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
        net.eval()
        with torch.no_grad():ref.append(net(z).numpy())
        nets.append({k:v.detach().numpy().tolist() for k,v in net.state_dict().items()})
    m=dict(key="TCN",classes=classes,nets=nets,amplitude=scale.tolist())
    np.testing.assert_allclose(infer(m,x[:4]),np.mean(ref,0)[:4],atol=1e-5)
    return m

def conv(x,params,key,d):
    w=np.asarray(params[key+".weight"])
    padded=np.pad(x,((0,0),(2*d,2*d),(0,0)))
    return sum(padded[:,i*d:i*d+60]@w[:,:,i].T for i in range(5))+params[key+".bias"]

def infer(m,x):
    z=np.arcsinh(np.reshape(x,(-1,60,18))/m["amplitude"])
    result=[]
    for params in m["nets"]:
        a=np.tanh(conv(z,params,"proj",1))
        y=a+np.tanh(conv(a,params,"context",2))
        means=y.reshape(-1,4,15,16).mean(2)
        feat=np.concatenate([means,y.max(1,keepdims=True)],axis=1).transpose(0,2,1).reshape(-1,80)
        result.append(feat@np.asarray(params["out.weight"]).T+params["out.bias"])
    return np.mean(result,axis=0)
