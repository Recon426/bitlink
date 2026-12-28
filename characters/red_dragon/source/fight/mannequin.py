"""featureless male opponents : MakeHuman CC0 body, face removed, chiselled into planes, same skeleton as Marcus -> out/mannequin.pkl"""
import sys; sys.path.insert(0,'src')
import garb,geo,marcus,stylize,rnd,pickle,bpy,numpy as np
from geo import *
from scipy.spatial import cKDTree
def smin(a,b): return np.minimum(a,b)
def build(bulk=0.,hair=False):
    B=marcus.get(); v=B['v'][:13380].copy(); F=[list(q) for q in B['body']]; W0=garb.W0[:13380]; n=normals(v,F)
    # ---- blank head : radius around the skull centre, low-pass filtered, everything (nose, ears, sockets, lips) lands on that egg
    c=np.array([0,-.045,1.665]); h=v[:,2]>1.52; d=v-c; r=np.linalg.norm(d,axis=1); u=d/np.maximum(r,1e-9)[:,None]
    g=np.random.default_rng(1).normal(size=(6000,3)); g/=np.linalg.norm(g,axis=1,keepdims=True); S=Surf(v,F); rr=np.full(len(g),np.nan)
    for i,q in enumerate(g):
        x=S.b.ray_cast(Vector(c+q*.4),Vector(-q),.4)
        if x[0] is not None: rr[i]=np.linalg.norm(np.array(x[0])-c)
    ear=(np.abs(g[:,0])>.80)&(np.abs(g[:,2]+.1)<.45); ok=np.isfinite(rr)&(rr<.17)&~ear; g,rr=g[ok],rr[ok]
    w=np.exp((u[h]@g.T-1)/.035); R=(w*np.minimum(rr,.128)).sum(1)/w.sum(1); k=np.clip((v[h,2]-1.545)/.035,0,1); jaw=np.clip((v[h,1]+.02)/.05,0,1)*np.clip((1.60-v[h,2])/.04,0,1); k=k*(1-jaw); k=k*k*(3-2*k)
    v[h]=v[h]*(1-k[:,None])+(c+u[h]*R[:,None])*k[:,None]
    # ---- plain clothes : slightly thicker skin over trunk and legs, simple shoes
    ax=np.abs(v[:,0]); hands=W0[:,[BI[b] for b in BI if b.startswith(('hand','thumb','index','middle','ring','pinky'))]].sum(1); foot=W0[:,[BI[b] for b in BI if b.startswith(('foot','ball'))]].sum(1); leg=W0[:,[BI[b] for b in BI if b.startswith(('thigh','calf','knee','pelvis'))]].sum(1)*(1-foot)
    neck=np.clip((garb.neck_z(v)-.02-v[:,2])/.008,0,1); J=B['J']; sl=np.zeros(len(v))
    for s,m in((1,'l'),(-1,'r')): e,q=J[m][1:]; t=((v-e)@(q-e))/((q-e)@(q-e)); sl=np.maximum(sl,np.where(v[:,0]*s>.3,t,0))
    sleeve=np.clip((.18-sl)/.03,0,1); shirt=neck*sleeve*(hands<.5)*(leg<.99); off=.007*shirt+(.013+.010*np.clip((.75-v[:,2])/.5,0,1))*leg+.010*foot+bulk*(1-hands)*(v[:,2]<1.5)
    v=v+normals(v,F)*off[:,None]; f=foot>.4; lo=v[:,2]; v[f,2]=np.where(lo[f]<.035,np.minimum(lo[f],.0),lo[f]); v[:,2]=np.maximum(v[:,2],0)
    # ---- one clean skin
    me=bpy.data.meshes.new('m'); me.from_pydata([tuple(x) for x in v],[],F); o=bpy.data.objects.new('m',me); bpy.context.scene.collection.objects.link(o); m=o.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=.0042; m.adaptivity=0
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); V=np.empty(len(e.vertices)*3,'f'); e.vertices.foreach_get('co',V); V=V.reshape(-1,3).astype(float); Q=[list(p.vertices) for p in e.polygons]; bpy.data.objects.remove(o)
    # biggest shell only (no mouth cavity)
    import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
    a=np.array([(q[i],q[(i+1)%len(q)]) for q in Q for i in range(len(q))]); l=cc(sp.coo_matrix((np.ones(len(a)),(a[:,0],a[:,1])),(len(V),)*2),False)[1]; b=np.argmax([ (np.ptp(V[l==i],0).prod() if (l==i).sum()>50 else 0) for i in range(l.max()+1)]); m=-np.ones(len(V),int); ids=np.flatnonzero(l==b); m[ids]=np.arange(len(ids)); Q=[[int(m[i]) for i in q] for q in Q if l[q[0]]==b]; V=V[ids]; V=smooth(V,adj(len(V),Q),3)
    S0=Surf(v,F); W=np.vstack([S0.interp(V[i:i+20000],W0) for i in range(0,len(V),20000)]); W/=W.sum(1,keepdims=True); W=smooth(W,adj(len(V),Q),4); W/=W.sum(1,keepdims=True)
    P=Part('Mannequin',V,Q,W,'plain',[[(0,0)]*len(q) for q in Q]); hd=W[:,[BI[b] for b in BI if b.startswith(('hand','thumb','index','middle','ring','pinky'))]].sum(1)
    sh=np.clip((1.50-V[:,2])/.03,0,1); stylize.planarize(P,.30,2.6,22,18,1.6,(1-.75*np.clip(hd*2,0,1))*(.45+.55*sh)); 
    # keep fingers and head denser than the rest : decimate twice
    P=stylize.decimate(P,11000/len(P.f))
    # ---- crisp material borders
    f=[list(q) for q in P.f]; ax=lambda v:np.abs(v[:,0])
    def zones(v):
        s=0*v[:,0]; 
        for sg,m in((1,'l'),(-1,'r')): e_,q=J[m][1:]; t=((v-e_)@(q-e_))/((q-e_)@(q-e_)); s=np.maximum(s,np.where(v[:,0]*sg>.3,t,-9)) if sg==1 else np.maximum(s,np.where(v[:,0]*sg>.3,t,-9))
        return dict(sleeve=s-.16,neck=v[:,2]-(garb.neck_z(v)-.012),waist=1.015-v[:,2]-9*(ax(v)>.27),shoe=.105-v[:,2],hair=(v[:,2]-1.665)*1.0+(v[:,1]+.055)*.62-.0)
    v=P.v; A=P.W
    for k in(['sleeve','neck','waist','shoe']+(['hair'] if hair else [])):
        v,f,A=geo.slice_(v,f,A,zones(v)[k],.0)
    f=[list(map(int,q)) for q in f]; ce=np.array([v[q].mean(0) for q in f]); z=zones(ce); zone=np.zeros(len(f),int); zone[z['neck']<0]=1; zone[z['sleeve']>0]=0; zone[z['waist']>0]=2; zone[z['shoe']>0]=3
    if hair: zone[(z['hair']>0)&(ce[:,2]>1.55)]=4
    A=A/A.sum(1,keepdims=True); print('tris',sum(len(q)-2 for q in f),'zones',np.bincount(zone),'minz',v[:,2].min(),'height',v[:,2].max()); return dict(v=v,f=f,W=A,zone=zone)
if __name__=='__main__':
    rnd.reset(); garb.init(); pickle.dump(dict(A=build(.004),B=build(0.,True)),open('out/mannequin.pkl','wb'))
