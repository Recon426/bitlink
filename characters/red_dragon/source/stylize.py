"""mid-poly art direction: chisel sculpted forms into readable planes, then reduce triangles (weights, UVs, shapes and paint attributes survive)"""
import bpy,numpy as np
from geo import Part,tris
def planarize(P,sr=.30,sc=1.6,it=10,vit=12,k=1.,mask=None):
    v0=P.v.copy(); t=tris(P.f); v=v0.copy(); nt=len(t)
    # face adjacency through shared vertices
    import scipy.sparse as S
    I=np.repeat(np.arange(nt),3); VF=S.csr_matrix((np.ones(nt*3),(t.ravel(),I)),(len(v),nt)); FF=(VF.T@VF).tocoo(); i,j=FF.row,FF.col
    c=v[t].mean(1); fn=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); a=np.linalg.norm(fn,axis=1)+1e-14; n=fn/a[:,None]; dc=np.linalg.norm(c[i]-c[j],axis=1); s=dc[i!=j].mean()*sc; wc=a[j]*np.exp(-dc**2/(2*s*s))
    for _ in range(it):
        w=wc*np.exp(-((n[i]-n[j])**2).sum(1)/(2*sr*sr)); m=np.zeros_like(n)
        for d in range(3): m[:,d]=np.bincount(i,w*n[j,d],nt)
        n=m/(np.linalg.norm(m,axis=1,keepdims=True)+1e-12)
    e=np.sort(np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1); u,cn=np.unique(e,axis=0,return_counts=True); fix=np.zeros(len(v),bool); fix[u[cn==1].ravel()]=True
    vi=t.ravel(); cnt=np.maximum(np.bincount(vi,minlength=len(v)),1)
    for _ in range(vit):
        c=v[t].mean(1); d=np.zeros_like(v); q=n[I]*((n[I]*(c[I]-v[vi])).sum(1))[:,None]
        for x in range(3): d[:,x]=np.bincount(vi,q[:,x],len(v))/cnt
        d[fix]=0; v+=d
    o=v-v0; L=np.linalg.norm(o,axis=1); cap=.007; o*=np.minimum(1,cap/(L+1e-9))[:,None]; g=k if mask is None else k*mask; P.v=v0+o*(g if np.isscalar(g) else g[:,None]); return P
def decimate(P,ratio,sym=False):
    me=bpy.data.meshes.new('d'); me.from_pydata([tuple(x) for x in P.v],[],P.f); l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.array([t for q in P.uv for t in q],'f').ravel()); zs=np.unique(P.zone); 
    A={}
    def put(k,x):
        a=me.attributes.new(k,'FLOAT','POINT'); a.data.foreach_set('value',np.ascontiguousarray(x,'f'))
    cols=[('bd',P.bd[:,None]),('loc',P.loc)]
    n=len(P.v)
    if P.rest is not None: cols.append(('rest',np.vstack([P.rest,P.v[len(P.rest):]])))
    if P.disp is not None: cols.append(('disp',np.r_[P.disp,np.zeros(n-len(P.disp))][:,None]))
    use=np.flatnonzero(P.W.any(0)); cols.append(('W',P.W[:,use]))
    for s,d in P.shapes.items(): cols.append(('S'+s,d))
    for k,x in cols:
        for c in range(x.shape[1]): put(f'{k}#{c}',x[:,c])
    z=me.attributes.new('zid','INT','FACE'); z.data.foreach_set('value',np.searchsorted(zs,P.zone).astype('i'))
    o=bpy.data.objects.new('d',me); bpy.context.scene.collection.objects.link(o); m=o.modifiers.new('d','DECIMATE'); m.ratio=ratio; m.use_collapse_triangulate=False; m.use_symmetry=sym; e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    V=np.empty(len(e.vertices)*3,'f'); e.vertices.foreach_get('co',V); Q=Part(P.name,V.reshape(-1,3),[list(p.vertices) for p in e.polygons],None,P.mat); u=np.empty(len(e.loops)*2,'f'); e.uv_layers[0].data.foreach_get('uv',u); u=u.reshape(-1,2); Q.uv=[[tuple(u[i]) for i in p.loop_indices] for p in e.polygons]
    zi=np.empty(len(e.polygons),'i'); e.attributes['zid'].data.foreach_get('value',zi); Q.zone=zs[zi]
    def get(k,c): x=np.empty(len(e.vertices),'f'); e.attributes[f'{k}#{c}'].data.foreach_get('value',x); return x.astype(float)
    R={k:np.stack([get(k,c) for c in range(x.shape[1])],1) for k,x in cols}
    Q.bd=R['bd'][:,0]; Q.loc=R['loc']; Q.rest=R.get('rest'); Q.disp=R['disp'][:,0] if 'disp' in R else None; Q.W=np.zeros((len(V)//3,P.W.shape[1])); Q.W[:,use]=np.clip(R['W'],0,1); Q.W/=Q.W.sum(1,keepdims=True); Q.shapes={s:R['S'+s] for s in P.shapes}
    for a in('ids','tag'): 
        if hasattr(P,a): pass
    bpy.data.objects.remove(o); return Q
def midpoly(O,eye):
    b=O['Body']; v=b.v; d=(eye[2]-v[:,2])*100; x=np.abs(v[:,0])*100; f=-(v[:,1]-eye[1])*100; ss=lambda t:np.clip(t,0,1)
    head=v[:,2]>1.50; eyes=np.exp(-((x-eye[0]*100)/2.3)**4-(d/1.25)**4)*(f>-4); lips=np.exp(-(x/3.2)**4-((d-6.6)/1.2)**4)*(f>-4); ear=((x>7.0)&(np.abs(f+9.6)<3.2)&head)*1.; nos=np.exp(-(x/2.3)**4-((d-4.3)/.8)**4)*(f>0)
    hand=(x>45)*1.; cav=(b.loc[:,0]>0)*1.; m=1-np.clip(np.maximum.reduce([eyes,lips,ear*.7,nos*.6,cav]),0,1)
    planarize(b,.34,1.6,14,16,1.,m*(1-.8*hand))
    for n,s,k in(('Vest',.26,1.),('Hood',.30,1.),('Pants',.24,1.),('Sash',.30,.6),('Mask',.28,.8)): planarize(O[n],s,1.6,10,12,k)
    O['Pants']=decimate(O['Pants'],.30)
    from geo import normals
    G=O['Gloves']; G.v=G.v+normals(G.v,G.f)*.0010
    return O
