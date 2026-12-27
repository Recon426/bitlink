import numpy as np, bpy, bmesh
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import marcus, base
# ---------- skeleton weight mapping ----------
DEF=['root','pelvis','spine_01','spine_02','spine_03','neck_01','neck_02','head','jaw','eye_l','eye_r']
FING=['thumb','index','middle','ring','pinky']
for s in 'lr':
    DEF+=[b+'_'+s for b in ['clavicle','upperarm_twist','upperarm','lowerarm','lowerarm_twist','hand','thigh_twist','thigh','calf','calf_twist','foot','ball','knee']]
    DEF+=[f'{f}_{k:02d}_{s}' for f in FING for k in(1,2,3)]
SASH=[f'sash_{n}_{k:02d}' for n in 'abcd' for k in range(1,6)]
DEF+=SASH; BI={b:i for i,b in enumerate(DEF)}
def _map(b):
    n,s=(b[:-2],'_'+b[-1].lower()) if b[-2:] in('.L','.R') else (b,'')
    d={'root':'pelvis','spine05':'pelvis','spine04':'spine_01','spine03':'spine_02','spine02':'spine_03','spine01':'spine_03','neck01':'neck_01','neck02':'neck_02','neck03':'neck_02','head':'head','pelvis':'pelvis','breast':'spine_03','jaw':'jaw','special04':'jaw','oris01':'jaw','oris02':'jaw','oris06':'head','oris07':'jaw'}
    if n=='oris06' and s: return 'jaw'
    if n.startswith('tongue'): return 'jaw'
    if n in d: return d[n]
    e={'clavicle':'clavicle','shoulder01':'clavicle','upperarm01':'upperarm_twist','upperarm02':'upperarm','lowerarm01':'lowerarm','lowerarm02':'lowerarm_twist','wrist':'hand','upperleg01':'thigh_twist','upperleg02':'thigh','lowerleg01':'calf','lowerleg02':'calf_twist','foot':'foot','eye':'eye'}
    if n in e: return e[n]+s
    if n.startswith('metacarpal'): return 'hand'+s
    if n.startswith('toe'): return 'ball'+s
    if n.startswith('finger'): return f'{FING[int(n[6])-1]}_{int(n[8]):02d}'+s
    return 'head'
def base_weights():
    W=np.zeros((19158,len(DEF)))
    for b,l in base.weights().items():
        if not l: continue
        a=np.array(l); W[a[:,0].astype(int),BI[_map(b)]]+=a[:,1]
    return W/W.sum(1,keepdims=True)
# ---------- mesh helpers ----------
class Part:
    def __init__(s,name,v,f,W=None,mat='gear',uv=None,zone=0,loc=None,sharp=None):
        s.name=name; s.v=np.asarray(v,float); s.f=[list(map(int,q)) for q in f]; s.W=W; s.mat=mat; s.uv=uv # per loop list-of-lists
        s.zone=np.full(len(s.f),zone) if np.isscalar(zone) else np.asarray(zone); s.loc=loc if loc is not None else np.zeros((len(s.v),2)); s.shapes={}; s.sharp=sharp; s.bd=np.ones(len(s.v)); s.rest=None; s.disp=None
def tris(f):
    o=[]
    for q in f:
        for k in range(1,len(q)-1): o.append((q[0],q[k],q[k+1]))
    return np.array(o)
def normals(v,f):
    t=tris(f); fn=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); n=np.zeros_like(v)
    for k in range(3):
        for i in range(3): np.add.at(n[:,i],t[:,k],fn[:,i])
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-15)
class Surf:
    """BVH surface with barycentric attribute lookup"""
    def __init__(s,v,f): s.v=np.asarray(v); s.t=tris(f); s.b=BVHTree.FromPolygons([Vector(x) for x in s.v],[tuple(map(int,q)) for q in s.t]); s.n=normals(s.v,s.t)
    def near(s,p):
        idx=[];bc=[];d=[]
        for x in p:
            h=s.b.find_nearest(Vector(x)); idx.append(h[2]); d.append(h[3]); bc.append(s._bc(np.array(h[0]),h[2]))
        return np.array(idx),np.array(bc),np.array(d)
    def _bc(s,p,ti):
        a,b,c=s.v[s.t[ti]]; e0=b-a;e1=c-a;e2=p-a; d00=e0@e0;d01=e0@e1;d11=e1@e1;d20=e2@e0;d21=e2@e1; q=d00*d11-d01*d01
        if abs(q)<1e-20: return np.array([1,0,0.])
        y=(d11*d20-d01*d21)/q; z=(d00*d21-d01*d20)/q; w=np.clip([1-y-z,y,z],0,1); return w/w.sum()
    def interp(s,p,A): i,b,d=s.near(p); return (A[s.t[i]]*b[...,None]).sum(1)
    def ray(s,o,d,far=2.):
        h=s.b.ray_cast(Vector(o),Vector(d),far)
        return (None,None) if h[0] is None else (np.array(h[0]),np.array(h[1]))
def compact(v,f,*attrs):
    u=np.unique(np.concatenate([np.array(q) for q in f])); m=-np.ones(len(v),int); m[u]=np.arange(len(u))
    return (v[u],[list(m[q]) for q in f])+tuple(a[u] if a is not None else None for a in attrs)
def subdiv(v,f,A,smooth=True):
    """one Catmull-Clark (or linear) level, attributes A carried linearly"""
    f=[list(q) for q in f]; E={}; ef={}
    for fi,q in enumerate(f):
        for a,b in zip(q,q[1:]+q[:1]):
            k=(min(a,b),max(a,b)); E.setdefault(k,len(E)); ef.setdefault(k,[]).append(fi)
    n=len(v); ne=len(E); X=np.hstack([v,A]) ; d=v.shape[1]
    fp=np.array([X[q].mean(0) for q in f]); ek=np.array(list(E.keys())); em=(X[ek[:,0]]+X[ek[:,1]])/2; ep=em.copy(); vp=X.copy()
    if smooth:
        bnd=np.zeros(n,bool); F=np.zeros((n,d));cF=np.zeros(n);Rm=np.zeros((n,d));cR=np.zeros(n);Bm=np.zeros((n,d))
        for k,i in E.items():
            fs=ef[k]
            if len(fs)==2: ep[i,:d]=(em[i,:d]*2+fp[fs[0],:d]+fp[fs[1],:d])/4
            else:
                for a,b in(k,k[::-1]): bnd[a]=True; Bm[a]+=X[b,:d]
            for a in k: Rm[a]+=em[i,:d]; cR[a]+=1
        for fi,q in enumerate(f):
            for a in q: F[a]+=fp[fi,:d]; cF[a]+=1
        c=np.maximum(cF,1)[:,None]; g=~bnd&(cF>0)
        vp[g,:d]=((F/c+2*Rm/np.maximum(cR,1)[:,None]+(c-3)*X[:,:d])/c)[g]; vp[bnd,:d]=X[bnd,:d]*.75+Bm[bnd]*.125
    V=np.vstack([vp,ep,fp]); nf=[]
    for fi,q in enumerate(f):
        L=len(q)
        for k in range(L):
            a=q[k];b=q[(k+1)%L];z=q[k-1]
            nf.append([a,n+E[(min(a,b),max(a,b))],n+ne+fi,n+E[(min(a,z),max(a,z))]])
    return V[:,:d],nf,V[:,d:]
def cut(v,f,A,s,snap=.3):
    """keep s>0, splitting polygons along the s=0 isoline; near verts are snapped so no slivers"""
    v=v.copy();A=A.copy();s=s.copy(); mv={}
    for q in f:
        for a,b in zip(q,q[1:]+q[:1]):
            if s[a]*s[b]<0:
                t=s[a]/(s[a]-s[b])
                for x,y,u in((a,b,t),(b,a,1-t)):
                    if u<snap and (x not in mv or u<mv[x][1]): mv[x]=(y,u)
    v0=v.copy();A0=A.copy()
    for x,(y,u) in mv.items(): v[x]=v0[x]+(v0[y]-v0[x])*u; A[x]=A0[x]+(A0[y]-A0[x])*u; s[x]=0
    V=list(v);AA=list(A);new={};nf=[]
    for q in f:
        if all(s[i]<=0 for i in q): continue
        if all(s[i]>=0 for i in q): nf.append(list(q)); continue
        o=[]
        for a,b in zip(q,q[1:]+q[:1]):
            if s[a]>=0: o.append(a)
            if s[a]*s[b]<0:
                k=(min(a,b),max(a,b))
                if k not in new: t=s[a]/(s[a]-s[b]); new[k]=len(V); V.append(v[a]+(v[b]-v[a])*t); AA.append(A[a]+(A[b]-A[a])*t)
                o.append(new[k])
        if len(o)>=3: nf.append(o)
    v,f,A=compact(np.array(V),nf,np.array(AA)); return v,f,A
def slice_(v,f,A,s,snap=.22):
    """insert an edge loop along s=0, keeping both sides"""
    v=v.copy();A=A.copy();s=s.copy(); mv={}
    for q in f:
        for a,b in zip(q,q[1:]+q[:1]):
            if s[a]*s[b]<0:
                t=s[a]/(s[a]-s[b])
                for x,y,u in((a,b,t),(b,a,1-t)):
                    if u<snap: mv[x]=1
    for x in mv: s[x]=0
    V=list(v);AA=list(A);new={};nf=[]
    for q in f:
        if all(s[i]<=0 for i in q) or all(s[i]>=0 for i in q): nf.append(list(q)); continue
        P=[];N=[]
        for a,b in zip(q,q[1:]+q[:1]):
            if s[a]>=0: P.append(a)
            if s[a]<=0: N.append(a)
            if s[a]*s[b]<0:
                k=(min(a,b),max(a,b))
                if k not in new: t=s[a]/(s[a]-s[b]); new[k]=len(V); V.append(v[a]+(v[b]-v[a])*t); AA.append(A[a]+(A[b]-A[a])*t)
                P.append(new[k]);N.append(new[k])
        for o in(P,N):
            if len(o)>=3: nf.append(o)
    return np.array(V),nf,np.array(AA)
def adj(n,f):
    import scipy.sparse as sp
    e=set()
    for q in f:
        for a,b in zip(q,list(q[1:])+[q[0]]): e.add((a,b)); e.add((b,a))
    e=np.array(list(e)); M=sp.csr_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)); d=np.asarray(M.sum(1)).ravel(); return sp.diags(1/np.maximum(d,1))@M
def smooth(x,M,it=5,l=.5,mask=None):
    x=x.copy()
    for _ in range(it):
        y=x+l*(M@x-x); x=y if mask is None else np.where(mask[:,None],y,x)
    return x
def loops(f):
    """ordered boundary loops"""
    nx={};es=set()
    for q in f:
        for a,b in zip(q,list(q[1:])+[q[0]]): es.add((a,b))
    for a,b in es:
        if (b,a) not in es: nx[a]=b
    out=[]
    while nx:
        s=next(iter(nx)); l=[s]; c=nx.pop(s)
        while c!=s and c in nx: l.append(c); c=nx.pop(c)
        out.append(l)
    return out
def rim(P,depth,idx=None):
    """fold garment edges inward so openings read as real cloth thickness"""
    n=normals(P.v,P.f)
    for l in loops(P.f):
        if idx is not None and not idx(P.v[l]): continue
        m=len(l); c=P.v[l]; b=len(P.v); P.v=np.vstack([P.v,c-n[l]*depth]); P.W=np.vstack([P.W,P.W[l]]); P.loc=np.vstack([P.loc,P.loc[l]]); P.bd=np.r_[P.bd,P.bd[l]]
        for i in range(m): P.f.append([l[(i+1)%m],l[i],b+i,b+(i+1)%m]); P.zone=np.append(P.zone,9)
        for k in P.shapes: P.shapes[k]=np.vstack([P.shapes[k],P.shapes[k][l]])
def tube(path,r,W=None,closed=False,seg=6,mat='gear',name='tube',zone=0,flat=1.,nrm=None,cap=True,taper=None):
    p=np.asarray(path,float); n=len(p)
    t=np.roll(p,-1,0)-np.roll(p,1,0) if closed else np.gradient(p,axis=0); t/=np.maximum(np.linalg.norm(t,axis=1,keepdims=True),1e-12)
    N=np.zeros_like(p); ref=np.array([0,0,1.]) if abs(t[0,2])<.9 else np.array([1.,0,0])
    for i in range(n):
        r0=nrm[i] if nrm is not None else (N[i-1] if i else ref); q=r0-(r0@t[i])*t[i]; N[i]=q/max(np.linalg.norm(q),1e-9)
    Bn=np.cross(t,N); a=np.arange(seg)/seg*2*np.pi; rr=np.full(n,r) if np.isscalar(r) else np.asarray(r)
    V=(p[:,None]+rr[:,None,None]*(np.cos(a)[None,:,None]*N[:,None]*flat+np.sin(a)[None,:,None]*Bn[:,None]))
    return loft(V,W,closed_u=True,closed_v=closed,mat=mat,name=name,zone=zone,cap=cap and not closed)
def loft(V,W=None,closed_u=True,closed_v=False,mat='gear',name='loft',zone=0,cap=False,flip=False):
    """V (R,S,3). uv metric: x around, y along"""
    R,Sg=V.shape[:2]; v=V.reshape(-1,3); f=[];uv=[];z=[]
    du=np.linalg.norm(np.diff(np.concatenate([V,V[:,:1]],1),axis=1),axis=2).mean(0); u=np.r_[0,np.cumsum(du)]
    dv=np.linalg.norm(np.diff(np.concatenate([V,V[:1]],0),axis=0),axis=2).mean(1); w=np.r_[0,np.cumsum(dv)]
    zz=np.asarray(zone) if not np.isscalar(zone) else None
    for i in range(R if closed_v else R-1):
        for j in range(Sg if closed_u else Sg-1):
            i2=(i+1)%R;j2=(j+1)%Sg
            q=[i*Sg+j,i*Sg+j2,i2*Sg+j2,i2*Sg+j]; t=[(u[j],w[i]),(u[j+1],w[i]),(u[j+1],w[i+1]),(u[j],w[i+1])]
            if flip: q=q[::-1];t=t[::-1]
            f.append(q);uv.append(t); z.append(zone if zz is None else (zz[i] if zz.ndim==1 else zz[i,j]))
    if cap:
        for r,rev in((0,True),(R-1,False)):
            q=[r*Sg+j for j in range(Sg)]; c=v[q].mean(0); e1=v[q[0]]-c; e1/=np.linalg.norm(e1)+1e-12; nn=np.cross(v[q[0]]-c,v[q[Sg//4]]-c); nn/=np.linalg.norm(nn)+1e-12; e2=np.cross(nn,e1)
            t=[((v[k]-c)@e1+u[-1]*(.25 if rev else .75),(v[k]-c)@e2+(-.6*u[-1] if rev else w[-1]+.6*u[-1])) for k in q]
            if rev!=flip: q=q[::-1];t=t[::-1]
            f.append(q);uv.append(t);z.append(zone if zz is None else zz.ravel()[-1])
    loc=np.stack(np.meshgrid(np.arange(Sg)/(Sg if closed_u else Sg-1),np.arange(R)/max(R-1,1)),-1).reshape(-1,2)
    P=Part(name,v,f,W,mat,uv,0,loc); P.zone=np.array(z); return P
def rigid(P,*bw):
    P.W=np.zeros((len(P.v),len(DEF)))
    for b,w in bw: P.W[:,BI[b]]=w
    return P
def join(name,parts,mat=None):
    v=[];f=[];W=[];uv=[];z=[];l=[];o=0
    for p in parts:
        v.append(p.v);W.append(p.W);z.append(p.zone);l.append(p.loc);f+=[[i+o for i in q] for q in p.f]; uv+=p.uv if p.uv is not None else [None]*len(p.f); o+=len(p.v)
    P=Part(name,np.vstack(v),f,np.vstack(W),mat or parts[0].mat,uv,0,np.vstack(l)); P.bd=np.concatenate([p.bd if len(p.bd)==len(p.v) else np.ones(len(p.v)) for p in parts]); P.zone=np.concatenate(z); return P
def mirror(P,name=None,rename=True):
    v=P.v*[-1,1,1]; W=P.W.copy()
    if rename:
        for b,i in BI.items():
            if b.endswith('_l'): j=BI[b[:-2]+'_r']; W[:,i]=P.W[:,j]; W[:,j]=P.W[:,i]
    Q=Part(name or P.name,v,[q[::-1] for q in P.f],W,P.mat,[t[::-1] for t in P.uv] if P.uv is not None else None,0,P.loc.copy()); Q.bd=P.bd.copy(); Q.zone=P.zone.copy(); return Q
def catmull(P,n,closed=False):
    """resample control points (K,D) to n via Catmull-Rom"""
    P=np.asarray(P,float);K=len(P); t=np.linspace(0,K if closed else K-1,n,endpoint=not closed); i=np.floor(t).astype(int); 
    if not closed: i=np.minimum(i,K-2)
    u=(t-i)[:,None]; g=(lambda k:P[k%K]) if closed else (lambda k:P[np.clip(k,0,K-1)])
    a,b,c,d=g(i-1),g(i),g(i+1),g(i+2)
    return .5*((2*b)+(-a+c)*u+(2*a-5*b+4*c-d)*u**2+(-a+3*b-3*c+d)*u**3)
def tomesh(P,mat=None):
    me=bpy.data.meshes.new(P.name); me.from_pydata([tuple(x) for x in P.v],[],P.f); me.update(); me.shade_smooth()
    o=bpy.data.objects.new(P.name,me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o
