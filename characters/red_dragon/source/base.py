"""Marcus Diaz anatomical base: MakeHuman CC0 base mesh + tuned CC0 morph targets."""
import numpy as np, gzip, json, os, glob
import os
D=os.path.join(os.environ.get('MPFB2_DIR','mpfb2'),'src/mpfb/data/')
_T={}
def target(path):
    if path in _T: return _T[path]
    i=[];d=[]
    with gzip.open(D+'targets/'+path+'.target.gz','rt') as f:
        for l in f:
            p=l.split()
            if len(p)==4 and p[0][0]!='#':
                i.append(int(p[0])); d.append([float(x) for x in p[1:]])
    d=np.array(d) if d else np.zeros((0,3))
    _T[path]=(np.array(i,int),d); return _T[path]
def load_obj():
    v=[];vt=[];f=[];ft=[];g=[];cur=''
    for l in open(D+'3dobjs/base.obj'):
        p=l.split()
        if not p: continue
        if p[0]=='v': v.append([float(x) for x in p[1:4]])
        elif p[0]=='vt': vt.append([float(x) for x in p[1:3]])
        elif p[0]=='g': cur=p[1]
        elif p[0]=='f':
            a=[q.split('/') for q in p[1:]]
            f.append([int(q[0])-1 for q in a]); ft.append([int(q[1])-1 if len(q)>1 and q[1] else 0 for q in a]); g.append(cur)
    return np.array(v),np.array(vt),f,ft,g
W=[ # (target, weight)
 ('macrodetails/caucasian-male-young',.70),('macrodetails/african-male-young',.12),('macrodetails/asian-male-young',.18),
 ('macrodetails/universal-male-young-maxmuscle-averageweight',.80),
 ('macrodetails/universal-male-young-averagemuscle-averageweight',.20),
 ('macrodetails/proportions/male-young-maxmuscle-averageweight-idealproportions',.45),
 # physique
 ('torso/torso-vshape-incr',.35),('torso/torso-muscle-dorsi-incr',.35),('torso/torso-muscle-pectoral-incr',.3),
 ('stomach/stomach-tone-incr',.6),
 # face : square jaw, strong brow, straight nose
 ('head/head-square',.35),('head/head-rectangular',.35),('head/head-fat-decr',.35),('head/head-age-incr',.12),
 ('chin/chin-width-incr',.35),('chin/chin-bones-incr',.45),('chin/chin-prominent-incr',.25),('chin/chin-jaw-drop-incr',.15),
 ('eyebrows/eyebrows-trans-down',.55),('eyebrows/eyebrows-trans-forward',.55),('eyebrows/eyebrows-angle-down',.35),
 ('nose/nose-hump-incr',.35),('nose/nose-width1-incr',.25),('nose/nose-width2-incr',.15),('nose/nose-point-width-incr',.15),
 ('mouth/mouth-scale-horiz-incr',.15),('mouth/mouth-angles-down',.25),
 ('neck/neck-scale-horiz-incr',.35),('neck/neck-scale-depth-incr',.2),
 ]
for s in 'lr':
    W+=[(f'cheek/{s}-cheek-bones-incr',.45),(f'cheek/{s}-cheek-inner-decr',.35),(f'cheek/{s}-cheek-volume-decr',.35),
        (f'arms/{s}-upperarm-shoulder-muscle-incr',.35),(f'arms/{s}-upperarm-muscle-incr',.25),(f'arms/{s}-lowerarm-muscle-incr',.25),
        (f'eyes/{s}-eye-height1-decr',.3),(f'eyes/{s}-eye-height2-decr',.35),(f'eyes/{s}-eye-eyefold-down',.3),(f'hands/{s}-hand-scale-incr',.15)]
def conv(v): # MH decimetre y-up -> metre z-up, facing -Y, +X = character left
    return np.stack([v[:,0],-v[:,2],v[:,1]],1)*.1
_OBJ=None
def build(W=W):
    global _OBJ
    if _OBJ is None: _OBJ=load_obj()
    v0,vt,f,ft,g=_OBJ; v=v0.copy()
    for t,w in W:
        i,d=target(t); v[i]+=w*d
    m=conv(v); body=m[:13380]; zmin=body[:,2].min(); h=body[:,2].max()-zmin
    s=1.78/h; m[:,2]-=zmin; m*=s
    return dict(v=m,uv=vt,f=f,ft=ft,g=g,scale=s)
def expr(name,scale): # expression unit delta in final space
    out=np.zeros((19158,3))
    for e,w in (('caucasian',.70),('african',.12),('asian',.18)):
        i,d=target(f'expression/units/{e}/{name}'); out[i]+=w*d
    return np.stack([out[:,0],-out[:,2],out[:,1]],1)*.1*scale
def weights():
    w=json.load(open(D+'rigs/standard/weights.default.json'))['weights']; return w
def groups(): return json.load(open(D+'mesh_metadata/basemesh_vertex_groups.json'))
def joint(m,name):
    G=groups()[name]; idx=[]
    for a in G:
        idx+=list(range(a[0],a[1]+1)) if isinstance(a,list) else [a]
    return m[idx].mean(0)
