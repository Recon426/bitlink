"""minimal BVH reader -> world rotations / positions in character space (metres, x = left, -y = forward, z = up)"""
import numpy as np
from scipy.spatial.transform import Rotation as Ro
C=np.array([[1,0,0],[0,0,-1],[0,1,0]],float) # Y-up -> Z-up
def read(path):
    tk=iter(open(path,errors='ignore').read().split()); names=[];par=[];off=[];ch=[];st=[]
    for w in tk:
        if w in('ROOT','JOINT'): names.append(next(tk)); par.append(st[-1] if st else -1); off.append(None); ch.append([]); cur=len(names)-1
        elif w=='End': next(tk); names.append(names[cur]+'_end'); par.append(cur); off.append(None); ch.append([]); cur=len(names)-1
        elif w=='{': st.append(cur)
        elif w=='}': st.pop(); cur=st[-1] if st else 0
        elif w=='OFFSET': off[cur]=[float(next(tk)) for _ in range(3)]
        elif w=='CHANNELS': ch[cur]=[next(tk) for _ in range(int(next(tk)))]
        elif w=='MOTION': break
    next(tk); n=int(next(tk)); next(tk);next(tk); dt=float(next(tk)); D=np.array([float(x) for x in tk]); D=D.reshape(-1,sum(map(len,ch))); n=min(n,len(D)); D=D[:n]
    G=np.zeros((n,len(names),3,3));P=np.zeros((n,len(names),3)); k=0
    for i in range(len(names)):
        c=ch[i]; X=D[:,k:k+len(c)]; k+=len(c); o=np.tile(off[i],(n,1)).astype(float); rot=[(q[0],X[:,j]) for j,q in enumerate(c) if 'rot' in q]; pos=[X[:,j] for j,q in enumerate(c) if 'pos' in q]
        if pos: o=np.stack(pos,1)
        L=Ro.from_euler(''.join(a for a,_ in rot),np.stack([v for _,v in rot],1),degrees=True).as_matrix() if rot else np.tile(np.eye(3),(n,1,1)); p=par[i]
        if p<0: G[:,i]=L;P[:,i]=o
        else: G[:,i]=G[:,p]@L; P[:,i]=P[:,p]+np.einsum('nij,nj->ni',G[:,p],o)
    return dict(n={a:i for i,a in enumerate(names)},G=C@G,P=(P@C.T)*.01,dt=dt,par=par)
