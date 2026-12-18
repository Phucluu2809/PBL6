"""Pair verifier learned only from pairs belonging to different sessions."""
import numpy as np

def compare(a,b):
    # The first four branches have one column per sensor, the last uses 15 sensor pairs.
    delta=abs(a-b)
    blocks=[]
    for u,v in ((0,72),(72,144),(144,216),(216,270)):
        blocks.append(np.log1p(delta[:,u:v].reshape(len(delta),-1,6).mean(1)))
    blocks.append(np.log1p(delta[:,270:].reshape(len(delta),3,15).mean(1)))
    return np.hstack(blocks)

def learn(z,ids,items,weights):
    from sklearn.linear_model import LogisticRegression
    session=np.array([r["session"] for r in items])
    i,j=np.triu_indices(len(z),1)
    mask=session[i]!=session[j]
    i,j=i[mask],j[mask]
    same=ids[i]==ids[j]
    w=weights[i]*weights[j]
    for t in [True,False]:
        w[same==t]*=.5*len(w)/w[same==t].sum()
    features=compare(z[i],z[j])
    clf=LogisticRegression(C=.1,max_iter=500,solver="lbfgs",tol=1e-8)
    clf.fit(features,same,sample_weight=w)
    votes=np.eye(ids.max()+1)[ids]*weights[:,None]
    votes/=votes.sum(0)
    return dict(gallery=z.tolist(),beta=clf.coef_[0].tolist(),intercept=float(clf.intercept_[0]),
                votes=votes.tolist(),n_positive=int(same.sum()),n_negative=int((~same).sum()))

def verify(m,q):
    g=np.asarray(m["gallery"])
    vote=np.asarray(m["votes"])
    result=[]
    for x in q:
        logit=compare(g,x)@np.asarray(m["beta"])+m["intercept"]
        result.append(np.log(np.exp(2*logit)@vote)/2)
    return np.vstack(result)
