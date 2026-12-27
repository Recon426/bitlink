import sys; sys.path.insert(0,'src')
import garb,headgear,geo,rnd,pickle,numpy as np,bpy,marcus
from geo import *
def unwrap(P,label):
    """Blender ABF unwrap with seams between panels of different label"""
    c=np.array([P.v[q].mean(0) for q in P.f]); L=label(c,P); 
    me=bpy.data.meshes.new('u'); me.from_pydata([tuple(x) for x in P.v],[],P.f); me.update(); o=bpy.data.objects.new('u',me); bpy.context.scene.collection.objects.link(o); me.uv_layers.new(name='UVMap')
    ef={}
    for i,q in enumerate(P.f):
        for a,b in zip(q,q[1:]+q[:1]): ef.setdefault((min(a,b),max(a,b)),[]).append(i)
    for e in me.edges:
        f=ef.get((min(e.vertices),max(e.vertices)),[]); e.use_seam=bool(len(f)==2 and L[f[0]]!=L[f[1]])
    bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='ANGLE_BASED',margin=.01); bpy.ops.object.mode_set(mode='OBJECT')
    u=np.zeros(len(me.loops)*2,'f'); me.uv_layers[0].data.foreach_get('uv',u); u=u.reshape(-1,2); k=0; P.uv=[]
    for q in P.f: P.uv.append([tuple(x) for x in u[k:k+len(q)]]); k+=len(q)
    bpy.data.objects.remove(o)
def lab_zone(f): # rims inherit their neighbour panel by position
    return f
def vestL(c,P): return (c[:,1]>-.022).astype(int)
def pantsL(c,P): sd,ph,r,z=garb.leg(c); return (np.abs(ph)>88).astype(int)+2*(c[:,0]>0)
def gloveL(c,P):
    n=normals(P.v,P.f); fn=np.array([n[q].mean(0) for q in P.f]); _,nn,up,_,_=garb.hand_frame(); s=np.where(c[:,0]>0,1,-1); return ((fn*[1,1,1])*np.stack([s,s*0+1,s*0+1],1)@nn>0).astype(int)
def pack(parts,margin=.004,rot=True):
    """average + pack all islands of one texture set"""
    v=np.vstack([p.v for p in parts]); f=[];o=0;uv=[]
    for p in parts: f+=[[i+o for i in q] for q in p.f]; uv+=p.uv; o+=len(p.v)
    me=bpy.data.meshes.new('k'); me.from_pydata([tuple(x) for x in v],[],f); me.update(); l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.array([t for q in uv for t in q],'f').ravel())
    ob=bpy.data.objects.new('k',me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active=ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=margin,rotate=rot,shape_method='CONCAVE',margin_method='FRACTION'); bpy.ops.object.mode_set(mode='OBJECT')
    u=np.zeros(len(me.loops)*2,'f'); me.uv_layers[0].data.foreach_get('uv',u); u=u.reshape(-1,2); k=0; bpy.data.objects.remove(ob); print('uv range',u.min(0),u.max(0))
    for p in parts:
        for i,q in enumerate(p.f): p.uv[i]=[tuple(x) for x in u[k:k+len(q)]]; k+=len(q)
SETS={'body':['Body'],'upper':['Vest','Hood','Zipper'],'lower':['Pants','Pockets'],'gear':['Belt','Gloves','Wraps','KneeGuards'],'boots':['Boots'],'sash':['Sash'],'mask':['Mask']}
if __name__=='__main__':
    rnd.reset(); O=garb.costume(); O.update(headgear.build()); rnd.reset()
    unwrap(O['Vest'],vestL); unwrap(O['Pants'],pantsL)
    G=O['Gloves']; 
    k=[i for i,u in enumerate(G.uv) if u is None]; g=Part('g',G.v,[G.f[i] for i in k]); unwrap(g,gloveL)
    for i,u in zip(k,g.uv): G.uv[i]=u
    M=O['Mask']; unwrap(M,lambda c,P:P.zone//131)
    b=O['Body']; # split skin into head set and body set, both re-packed from the MakeHuman islands
    for set_,ps in SETS.items():
        if set_=='body': continue
        pack([O[n] for n in ps],.003 if set_ in('gear','boots') else .005)
    H=[i for i in range(len(b.f)) if b.zone[i]==0]; A=[i for i in range(len(b.f)) if b.zone[i]==1]
    for ids in(H,A):
        t=Part('t',b.v,[b.f[i] for i in ids],uv=[b.uv[i] for i in ids]); pack([t],.004)
        for i,u in zip(ids,t.uv): b.uv[i]=u
    import stylize; stylize.midpoly(O,marcus.EYE_T)
    B=marcus.get(); O['_meta']={'J':B['J'],'SASHP':garb.SASHP,'joints':{n:__import__('base').joint(B['v'],n) for n in __import__('base').groups() if n.startswith('joint')},'KC':garb.KC}
    pickle.dump(O,open('out/parts.pkl','wb')); print({k:sum(len(q)-2 for q in p.f) for k,p in O.items() if k[0]!='_'}, sum(sum(len(q)-2 for q in p.f) for k,p in O.items() if k[0]!='_'))
