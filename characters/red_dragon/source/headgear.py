"""Hair, beard, brows, eyes, mouth interior, skin mesh, mask."""
import numpy as np, marcus, geo, garb
from geo import *
EYE=marcus.EYE_T
def tris_count(P): return sum(len(q)-2 for q in P.f)
def hc(p): # head coords in cm relative to the eye line: x lateral, d down, f forward
    return np.abs(p[:,0])*100,(EYE[2]-p[:,2])*100,(EYE[1]-p[:,1])*100
def sst(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def scalp_mask(p):
    """>0 inside hair"""
    x,d,f=hc(p) # hairline height above eye as a function of forward position
    u=-d
    front=np.interp(f,[-30,-13.2,-12.2,-8.6,-7.6,-6.2,-4.8,-3.5,4],[-7.6,-7.2,-1.0,3.2,-1.3,-1.3,3.2,5.2,6.4]) # nape, behind ear, over ear, sideburn, temple, forehead
    return u-front
def beard_mask(p):
    x,d,f=hc(p); ch=np.interp(f,[-12,-7.8,-5.8,-3,-.5,1.2],[0,.6,2.6,5.0,6.1,6.6]) # upper cheek line (down) front->back
    cheek=sst(d-ch,-.3,1.0)*sst(-f,-1.2,.2)*sst(x,2.9,3.6)
    ul=np.interp(f,[-9.5,-8,-4.6,.8,3],[4.2,5.8,9.9,11.9,12.2]); under=1-sst(d,ul-.5,ul+.5); side=sst(f,-9.3,-8.4)
    front=sst(d,7.35,8.0)*(1-.0*x); soul=sst(d,7.2,7.5)*(1-sst(x,.7,1.3))
    must=sst(d-.12*x+.10,5.0,5.3)*(1-sst(d-.20*x,5.45,5.75))*sst(x+.55*sst(d,5.2,5.5),.22,.55)*sst(3.6-x,0,.5)*sst(f,0.2,1.0); must=np.maximum(must,sst(x,2.7,3.05)*(1-sst(x,3.6,4.3))*sst(d,5.1,5.6)*sst(f,-1.6,-.6))
    return np.clip(np.maximum.reduce([cheek,front,soul,must]),0,1)*under*side
def headsurf():
    B=marcus.get(); v=B['v'][:13380]; F=[list(q) for q in B['body'] if v[q,2].min()>1.44 and abs(v[q,0]).max()<.14]; return Surf(v,F)
def skin():
    """visible body only: head+neck+upper chest, arms down into the wraps, fingers"""
    B=marcus.get(); v=B['v'][:13380]; W=garb.W0[:13380]; F=[list(q) for q in B['body']]; T=[t for t,g in zip(B['ft'],B['g']) if g=='body']; J=B['J']
    hz=W[:,[BI[b] for b in BI if b.startswith(('thigh','calf','foot','ball','pelvis','knee'))]].sum(1)
    keep=np.zeros(len(v),bool); ax=np.abs(v[:,0]); arm=garb.arm_s(v)<.072; keep|=arm&(v[:,2]>.9)
    keep|=(garb.neck_z(v)-v[:,2])<.035
    for s,n in((1,'l'),(-1,'r')):
        e,h=J[n][1:]; t=((v-e)@(h-e))/((h-e)@(h-e)); m=v[:,0]*s>.3; keep[m&(t>.52)]=False
        for k in range(5):
            fw=W[:,[BI[f'{FING[k]}_{i:02d}_{n}'] for i in(1,2,3)]].sum(1)>.5
            a=base.joint(B['v'],f'joint-{n}-finger-{k+1}-1' if k else f'joint-{n}-finger-1-2'); b=base.joint(B['v'],f'joint-{n}-finger-{k+1}-2' if k else f'joint-{n}-finger-1-3'); d=b-a
            keep[fw&((((v-a)@d)/(d@d))>(.12 if k else .02))]=True
    keep&=hz<.5
    fi=[i for i,q in enumerate(F) if keep[q].any()]; f=[F[i] for i in fi]; u=[[tuple(B['uv'][k]) for k in T[i]] for i in fi]
    ids=np.unique(np.concatenate(f)); m=-np.ones(13380,int); m[ids]=np.arange(len(ids)); f=[list(m[q]) for q in f]
    P=Part('Body',v[ids],f,W[ids],'skin',u); P.ids=ids
    # zone 0 head island, 1 arms/neck/hands
    P.zone=np.array([0 if np.mean([a[0] for a in t])>.62 and np.mean([a[1] for a in t])>.14 and abs(P.v[q,0]).max()<.13 and P.v[q,2].min()>1.44 else 1 for q,t in zip(f,u)]); sc=B['scale']; cav=[np.mean([a[0] for a in t])>.74 and np.mean([a[1] for a in t])<.14 for t in u]
    for q,c in zip(f,[c and abs(P.v[q,0]).max()<.10 for q,c in zip(f,cav)]):
        if c: P.loc[q,0]=1.
    import base as b
    U=lambda *n:sum(b.expr(x,sc)*w for x,w in n)[ids]
    lr=lambda s:[(s%'left',1.),(s%'right',1.)]
    P.shapes={'blink_L':U(('eye-left-closure',1)),'blink_R':U(('eye-right-closure',1)),
      'brow_down':U(('eyebrows-left-down',1),('eyebrows-right-down',1)),'brow_up':U(('eyebrows-left-up',1),('eyebrows-right-up',1)),'brow_inner_up':U(('eyebrows-left-inner-up',1),('eyebrows-right-inner-up',1)),
      'squint':U(('eye-left-slit',.8),('eye-right-slit',.8)),'eyes_wide':U(('eye-left-opened-up',1),('eye-right-opened-up',1)),
      'mouth_open':U(('mouth-open',1)),'snarl':U(('mouth-upward-retraction',.8),('nose-left-elevation',.8),('nose-right-elevation',.8)),'teeth_grit':U(('mouth-part-later',1)),
      'mouth_frown':U(('mouth-depression',1)),'mouth_smile':U(('mouth-corner-puller',1)),'mouth_press':U(('mouth-compression',1)),'mouth_pucker':U(('mouth-pursing',1)),'nose_flare':U(('nose-left-dilatation',1),('nose-right-dilatation',1)),
      'neck_tense':U(('neck-platysma',1))}
    s=P.shapes
    for k in('blink_L','blink_R'): d=np.linalg.norm(s[k],axis=1); s[k]=s[k]+(d/d.max())[:,None]*np.array([0,-.0022,0])
    s['EXPR_Angry']=s['brow_down']*.9+s['snarl']*.75+s['teeth_grit']*.75+s['squint']*.3+s['nose_flare']*.6
    s['EXPR_Focused']=s['brow_down']*.75+s['squint']*.55+s['mouth_press']*.5
    s['EXPR_Hurt']=s['brow_down']*.5+s['brow_inner_up']*.6+U(('eye-left-closure',.45))+s['squint']*.5+s['mouth_frown']*.8+s['teeth_grit']*.3
    s['EXPR_Shout']=s['mouth_open']*1.0+s['brow_down']*.9+s['snarl']*.6+s['nose_flare']*.8+s['neck_tense']*.8+s['squint']*.4
    return P
def attach(P,sk,ss=None):
    """copy skin weights and shape deltas from nearest skin surface"""
    i,b,_=ss.near(P.v); t=ss.t[i]; P.W=(sk.W[t]*b[...,None]).sum(1); P.shapes={k:(d[t]*b[...,None]).sum(1) for k,d in sk.shapes.items()}; return P
def lock(root,nrm,dr,L,w,rng,surf,curl=.5,lift=.6,grav=.25,n=6,minh=.003,thick=.45,seg=4,lay=None,cd=None):
    p=np.array(root); d=nrm*lift+dr; d/=np.linalg.norm(d); st=L/n; pts=[p-nrm*.004]; axis=np.cross(d,nrm); axis/=np.linalg.norm(axis)+1e-9; sg=cd if cd is not None else rng.choice([-1,1]); nn=[nrm]
    for k in range(n):
        t=(k+1)/n; q=surf.b.find_nearest(Vector(p)); sn=np.array(q[1]); side=np.cross(d,sn); side/=np.linalg.norm(side)+1e-9
        d=d+side*sg*curl*(np.cos(t*np.pi*1.75) if thick>.40 else np.sin(t*np.pi*1.35+.2)*.55)-sn*(.34*lift+.10)*t+np.array([0,0,-grav*t]); d/=np.linalg.norm(d); p=p+d*st
        q=surf.b.find_nearest(Vector(p)); c=np.array(q[0]); sn=np.array(q[1]); h=(p-c)@sn
        if h<minh: p=c+sn*minh
        pts.append(p.copy()); nn.append(sn)
    pts=np.array(pts); nn=np.array(nn); s=np.linspace(0,1,n+1); W=w*np.interp(s,[0,.18,.45,.75,1],([.75,1.,.98,.72,.06] if thick>.40 else [.55,.95,1.,.62,.03]))
    P=tube(pts,W/2,seg=seg,mat='hair',name='lock',zone=110,nrm=nn,flat=thick,cap=False)
    P.uv=[[(0,0)]*4]*0; R=len(pts); strip=rng.randint(0,8)
    for r in range(R-1):
        for j in range(seg):
            a=[(j/seg,s[r]),((j+1)/seg,s[r]),((j+1)/seg,s[r+1]),(j/seg,s[r+1])]; P.uv.append([((strip+.04+.92*x)/8,.02+.96*y) for x,y in a])
    if (normals(P.v,P.f)*(P.v-np.repeat(pts,seg,0))).sum()<0: P.f=[q[::-1] for q in P.f];P.uv=[t[::-1] for t in P.uv]
    P.loc=np.c_[np.tile(np.arange(seg)/seg,R),np.repeat(s,seg)]; return P
def poisson(p,rad,rng):
    o=[]; 
    for i in rng.permutation(len(p)):
        if all(np.linalg.norm(p[i]-p[j])>(rad[i]) for j in o): o.append(i)
    return o
def sample(surf,n,rng):
    a=surf.v[surf.t]; ar=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1); i=rng.choice(len(a),n,p=ar/ar.sum()); u=rng.rand(n,2); m=u.sum(1)>1; u[m]=1-u[m]; b=np.c_[1-u.sum(1),u]; 
    return (a[i]*b[...,None]).sum(1),(surf.n[surf.t[i]]*b[...,None]).sum(1)
def hair(hs):
    rng=np.random.RandomState(11); P0,N0=sample(hs,9000,rng); N0/=np.linalg.norm(N0,axis=1,keepdims=True); m=scalp_mask(P0)>.25; P0,N0=P0[m],N0[m]
    x,d,f=hc(P0); u=-d; ear=((x>7.0)&(np.abs(f+9.8)<2.6)&(u<3.6))|((x>5.6)&(f>-12.5)&(u<1.2)); P0,N0=P0[~ear],N0[~ear]; x,d,f=hc(P0);u=-d
    top=sst(u,3.6,6.8); back=sst(-f,12.5,15.5); top=top*(1-.75*back); rad=.0125+.0035*top; idx=poisson(P0,rad,rng); out=[]
    crown=np.array([.010,EYE[1]+.135,EYE[2]+.105]); wv=lambda p,k:np.sin(p@np.array([53.,37,41])+k)+np.sin(p@np.array([-31.,59,27])*1.3+2*k)
    for i in idx:
        if top[i]<.10: continue # sides and nape stay a short fade
        p,n=P0[i],N0[i]; tp=max(top[i],.45); sg=1 if p[0]>-.004 else -1; ff=f[i]
        flow=p-crown; flow[2]*=.6; flow/=np.linalg.norm(flow)+1e-9
        if tp>.5: dr=flow*1.0+np.array([sg*.5,-.40 if ff>-12 else .3,0])
        else: dr=np.array([0,.60 if ff<-6.5 else .12,-1.])
        a=.36*tp*wv(p,1.)+rng.normal(0,.14+.16*tp); dr=dr-(dr@n)*n; dr/=np.linalg.norm(dr); dr=dr*np.cos(a)+np.cross(n,dr)*np.sin(a)
        front=tp>.3 and ff>-6.8
        L=(.030+.044*tp)*rng.uniform(.85,1.25); cd=np.sign(wv(p,4.)) if rng.rand()<.75 else rng.choice([-1,1])
        out.append(lock(p,n,dr,L,(.0150+.0050*tp)*rng.uniform(.75,1.35),rng,hs,curl=.06+.62*tp,lift=.02+.62*tp*rng.uniform(.4,1.4),grav=.10+.16*front,n=6 if tp>.4 else 3,minh=.0028+.013*tp*rng.rand(),thick=.42 if tp>.4 else .30,seg=4,cd=cd))
    # flyaway curls on the silhouette
    k=[i for i in range(len(P0)) if top[i]>.9]; 
    for i in rng.choice(k,min(10,len(k)),replace=False):
        p,n=P0[i],N0[i]; dr=np.cross(n,rng.normal(size=3)); dr/=np.linalg.norm(dr); q=p+n*.014; out.append(lock(q,n,dr,.034*rng.uniform(.8,1.2),.0075,rng,hs,curl=.9,lift=.7,grav=.08,n=5,minh=.012,thick=.45,seg=3))
    # hand-placed fringe falling over the brow
    for k,(xx,L,yaw,c) in enumerate([(-.054,.036,-.55,1),(-.041,.036,-.50,-1),(-.028,.038,-.55,1),(-.014,.040,-.60,-1),(.004,.050,.55,1),(.017,.062,.42,-1),(.030,.056,.30,1),(.043,.052,.30,-1),(.055,.046,.30,1)]):
        z=EYE[2]+.079-abs(xx)*.17+.004*np.sin(k*2.1); h,n=hs.ray((xx,-.5,z),(0,1,0)); n=np.array(n); dr=np.array([np.sin(yaw),-.35,-.9]); out.append(lock(h,n,dr,L,.0150,rng,hs,curl=.62,lift=.80,grav=.34,n=6,minh=.006,thick=.42,seg=4,cd=c))
    return join('Hair',out,'hair'),len(out)
def scalpcap(hs):
    v,f=hs.v,[list(t) for t in hs.t]; B=marcus.get(); v=B['v'][:13380]; F=[list(q) for q in B['body'] if v[q,2].min()>1.5 and abs(v[q,0]).max()<.12]; s=scalp_mask(v)/100; x,d,f=hc(v); 
    s=np.where((x>7.4)&(np.abs(f+9.6)<2.7)&(-d<3.4),-.01,s); n=normals(v,F); v2,f2,_=cut(v+n*(.0002+.0030*sst(s*100,.25,1.6))[:,None],F,np.zeros((len(v),1)),s,.3); P=Part('cap',v2,f2,None,'hair',None,111); 
    P.uv=[[( .06+.8*((v2[i,0]/.2+.5)%1)/2.2, .60+.38*((v2[i,2]-1.55)/.25)) for i in q] for q in f2]; return P
def beard_h(p):
    x,d,f=hc(p); m=beard_mask(p); chin=sst(d,7.6,9.4)*sst(f,-5.0,-1.2); must=np.exp(-((d-5.5)/.75)**2)*sst(4.4-x,0,1.2)*sst(f,-1.2,.4); return m,sst(m,.25,.95)*(.0006+.0018*chin+.0010*must+.0006*sst(d,7.0,9.))
def beard(hs):
    rng=np.random.RandomState(3); B=marcus.get(); v=B['v'][:13380]; F=[list(q) for q in B['body'] if v[q,2].min()>1.5 and abs(v[q,0]).max()<.1 and v[q,1].max()<EYE[1]+.115]
    v,F,_=compact(v,F,None); x,d,f=hc(v); w=np.zeros((len(v),1))
    inside=(np.abs(v[:,0])<.032)&(v[:,1]>EYE[1]+.004)&(v[:,2]>EYE[2]-.095); m,h=beard_h(v); x,d,f=hc(v); low=sst(d-np.interp(f,[-9,-6,-3,0],[5.2,6.2,7.0,7.2]),-.5,.5); mst=(d<6.3)&(x<4.3)&(f>-.8); s=np.where(inside,-.2,np.where(mst,m-.30,np.minimum(m-.30,low-.4))); v2,F2,_=cut(v,F,np.zeros((len(v),1)),s,.35)
    import scipy.sparse.csgraph as cg; nc,l=cg.connected_components(adj(len(v2),F2)); c=np.bincount(l); F2=[q for q in F2 if c[l[q[0]]]>25]; v2,F2,_=compact(v2,F2,None)
    n=normals(v2,F2); m,h=beard_h(v2); P=Part('bshell',v2+n*(h-.0006)[:,None],F2,None,'beard',None,112); out=[]
    P0,N0=sample(hs,16000,rng); N0/=np.linalg.norm(N0,axis=1,keepdims=True); m=beard_mask(P0); x,d,f=hc(P0); chin=sst(d,7.8,9.6)*sst(f,-5.,-1.); must=(d<6.2)&(x<4.2)&(f>-1); edge=sst(d+.12*np.minimum(f,0)*0,8.6+.0*f,10.)
    jaw=sst(d-np.interp(f,[-9,-6,-3,0],[4.6,6.0,7.2,7.6]),0,.8); ok=(m>.55)&(f>-4.6)&~must&((d>9.0)&(chin>.35)|(jaw>.5)&(d>8.6)); P0,N0,x,d,f,chin,must=[a[ok] for a in(P0,N0,x,d,f,chin,must)]
    for i in []:
        p,n=P0[i],N0[i]; sg=1 if p[0]>0 else -1
        if must[i]: dr=np.array([sg*(.65+.22*x[i]),0,-.75]); L=.0120+.002*rng.rand(); w=.0078; li=.01; mh=.0006
        else: dr=np.array([-sg*.22*chin[i],-.10,-1.]); L=.018+.004*rng.rand()+.004*chin[i]; w=.0135; li=.03+.03*chin[i]; mh=.0010+.0022*chin[i]
        dr=dr-(dr@n)*n; dr/=np.linalg.norm(dr)+1e-9; a=rng.normal(0,.16); dr=dr*np.cos(a)+np.cross(n,dr)*np.sin(a)
        out.append(lock(p,n,dr,L,w*rng.uniform(.8,1.2),rng,hs,curl=.12,lift=li,grav=.02,n=3,minh=mh,thick=.34,seg=4))
    for xx,w,L in(): # three chin planes
        h_,n_=hs.ray((xx,-.5,EYE[2]-.099+.12*abs(xx)),(0,1,0))
        if h_ is not None: out.append(lock(h_,np.array(n_),np.array([-xx*3,0,-1.]),L,w,rng,hs,curl=.0,lift=.05,grav=.0,n=2,minh=.0022,thick=.24,seg=4))
    J=join('Beard',[rigid(P,('head',1.))]+[rigid(o,('head',1.)) for o in out],'hair'); J.zone[:len(P.f)]=112; J.uv=[[(((np.arctan2(J.v[i,0],-(J.v[i,1]+.06))*.09/.16)%1 if 0 else (np.arctan2(J.v[i,0],-(J.v[i,1]+.06))*1.1+.5)),np.clip((1.66-J.v[i,2])/.13,0,1)*.12+.60) for i in q] if J.zone[k]==112 else J.uv[k] for k,q in enumerate(J.f)]; return J,len(out)
def brows(hs):
    rng=np.random.RandomState(5); out=[]
    for sg in(1,-1):
        for row,(oy,th) in enumerate(((.08,1.),(.42,.9))):
            for t in np.linspace(0,1,6):
                x=(.88+4.2*t+.12*row)*.01; up=(.26+1.46*np.clip(t/.78,0,1)**.85-1.1*np.clip(t-.78,0,1)/.22*.42+oy*(1-.45*t))*.01; h,n=hs.ray((sg*x,-.5,EYE[2]+up),(0,1,0))
                if h is None: continue
                dr=np.array([sg*1.,0,(.62-.35*row) if t<.7 else -.45-.1*row]); out.append(lock(h,np.array(n),dr,.0175,.0085*(1-.35*t),rng,hs,curl=.04,lift=.03,grav=.0,n=2,minh=.0010,thick=.24,seg=3))
    return join('Brows',out,'hair')
def eyes():
    B=marcus.get(); o=[]
    for s,n in((1,'l'),(-1,'r')):
        c=np.array([s*EYE[0],EYE[1]+.0122+.0012,EYE[2]+.0002]); r=.0122; th=np.linspace(0,np.pi*.62,12); th=np.r_[0.02,th[1:]]; S=24; an=np.arange(S)/S*2*np.pi; G=[]
        for a in th:
            rr=r*(1+.045*np.exp(-(a/.42)**4)); G.append([c+np.array([np.sin(a)*np.cos(q)*rr,-np.cos(a)*rr,np.sin(a)*np.sin(q)*rr]) for q in an])
        P=loft(np.array(G),mat='eyes',name='eye',zone=120,cap=False); f0=[j for j in range(S)]; P.f.append(f0); P.uv=[]
        A=np.repeat(th,S);Q=np.tile(an,len(th)); U=np.c_[.5+.49*A/np.pi/.62*np.cos(Q),.5+.49*A/np.pi/.62*np.sin(Q)]; P.uv=[[tuple(U[i]) for i in q] for q in P.f]; P.zone=np.full(len(P.f),120)
        if (normals(P.v,P.f)*(P.v-c)).sum()<0: P.f=[q[::-1] for q in P.f];P.uv=[t[::-1] for t in P.uv]
        rigid(P,('eye_'+n,1.)); o.append(P)
    return join('Eyes',o,'eyes')
def mouth():
    B=marcus.get(); o=[]; W=garb.W0
    for g,z in(('helper-upper-teeth',122),('helper-lower-teeth',122),('helper-tongue',123)):
        F=[(list(q),t) for q,t,gg in zip(B['f'],B['ft'],B['g']) if gg==g]
        ids=np.unique(np.concatenate([q for q,_ in F])); m={k:i for i,k in enumerate(ids)}; P=Part(g,B['v'][ids],[[m[i] for i in q] for q,_ in F],None,'eyes',None,z); P.uv=[[(0,0)]*len(q) for q in P.f]
        n=normals(P.v,P.f); P.v=P.v+np.array([0,.0015,0]); bone='jaw' if 'upper' not in g else 'head'; rigid(P,(bone,1.)); mo=base.expr('mouth-open',B['scale'])[ids]; P.shapes={'mouth_open':mo,'EXPR_Shout':mo}; o.append(P)
    P=join('Mouth',o,'eyes'); 
    for k in('mouth_open','EXPR_Shout'): P.shapes[k]=np.vstack([q.shapes[k] for q in o])
    return P
def mask(sk):
    hs=headsurf(); nu,nv=45,15; an=np.radians(np.linspace(-104,104,nu)); vv=np.linspace(0,1,nv); cy=-.050
    deg=np.abs(np.degrees(an)); top=np.interp(deg,[0,10,24,50,80,104],[1.75,2.0,3.0,3.5,3.3,3.2]); bot=np.interp(deg,[0,25,55,85,104],[11.6,11.4,9.8,7.4,6.0])
    R=np.zeros((nv,nu)); Z=np.zeros((nv,nu))
    for i,t in enumerate(vv):
        for j,a in enumerate(an):
            z=EYE[2]-.01*(top[j]+(bot[j]-top[j])*t); c=np.array([0,cy,z]); d=np.array([np.sin(a),-np.cos(a),0]); h,_=hs.ray(c+d*.3,-d,.3); R[i,j]=np.linalg.norm(h-c) if h is not None else np.nan; Z[i,j]=z
    for i in range(nv): k=np.isnan(R[i]); R[i,k]=np.interp(np.flatnonzero(k),np.flatnonzero(~k),R[i,~k]) if k.any() else 0
    import scipy.ndimage as nd; Q=nd.maximum_filter(R,(3,3),mode='nearest'); Q=nd.gaussian_filter(Q,(1.6,1.5),mode='nearest'); Q=np.maximum(Q,R)
    Q=nd.gaussian_filter(Q,(.9,.9),mode='nearest'); Q=np.maximum(Q,R+.0005); A,Vv=np.meshgrid(an,vv); dg=np.degrees(np.abs(A))
    off=.0085*np.clip((112-dg)/45,.35,1); keel=np.exp(-(dg/7)**2)*np.clip(1-abs(Vv-.38)/.5,0,1)*.0035; vent=np.exp(-((dg-33)/9)**2-((Vv-.60)/.17)**2)*.0035
    Rr=Q+off+keel+vent; lower=np.clip((Vv-.82)/.18,0,1); G=np.stack([np.sin(A)*Rr,cy-np.cos(A)*Rr,Z],-1)
    P=loft(G,closed_u=False,mat='mask',name='Mask',zone=130); n=normals(P.v,P.f)
    if n[7*nu+22]@np.array([0,-1,0])<0: P.f=[q[::-1] for q in P.f];P.uv=None
    P.uv=None; P.W=bw_(P.v); P.rest=P.v.copy(); P.disp=np.zeros(len(P.v)); rim(P,.0045); o=[P]
    pts=[]
    for a in np.radians(np.linspace(98,262,24)):
        dz=-.046+.026*np.sin((a-np.radians(98))/np.radians(164)*np.pi); c=np.array([0,-.055,EYE[2]+dz]); dd=np.array([np.sin(a),-np.cos(a),0]); h,n=hs.ray(c+dd*.25,-dd,.25); pts.append((c,dd,np.linalg.norm(h-c)))
    r=np.array([q[2] for q in pts]); r=np.array([np.max(r[max(0,i-1):i+2]) for i in range(len(r))]); r=nd.gaussian_filter1d(r,1.); add=np.interp(np.linspace(0,1,24),[0,.2,.8,1],[.0045,.0085,.0085,.0045])
    G=np.array([[c+dd*(q+of+e)+np.array([0,0,w]) for (c,dd,_),q,e in zip(pts,r,add)] for of,w in((-.0015,-.0095),(.0008,-.0088),(.0008,.0088),(-.0015,.0095))]); S=loft(G,closed_u=False,mat='mask',name='mstrap',zone=131)
    if (normals(S.v,S.f)[36]@pts[12][1])<0: S.f=[q[::-1] for q in S.f]
    S.uv=None; rigid(S,('head',1.)); o.append(S); return o
def bw_(p): w=garb.bw(p); return w
def build():
    sk=skin(); hs=headsurf(); ss=Surf(sk.v,sk.f); O={'Body':sk}; h,nl=hair(hs); cap=scalpcap(hs); rigid(h,('head',1.)); rigid(cap,('head',1.)); O['Hair']=join('Hair',[h,cap],'hair')
    b,nb=beard(hs); O['Beard']=attach(b,sk,ss); O['Brows']=attach(brows(hs),sk,ss); O['Eyes']=eyes(); O['Mouth']=mouth(); m=mask(sk)
    a=[attach(m[0],sk,ss)]; a[0].shapes={k:d*.35 for k,d in a[0].shapes.items() if k in('mouth_open','EXPR_Shout')}; M=join('Mask',m,'mask'); M.shapes={k:np.vstack([d,np.zeros((len(M.v)-len(d),3))]) for k,d in a[0].shapes.items()}; O['Mask']=M
    print('locks',nl,nb); return O
