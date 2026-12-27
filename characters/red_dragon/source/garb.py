import numpy as np, marcus, geo, folds
from geo import *
from folds import leg
C=.01
def init():
    global B,V,W0,BS,TV,TF,TW,TS
    B=marcus.get(); V=B['v']; W0=base_weights(); BS=Surf(V[:13380],B['body'])
    F=[q for q,g in zip(B['f'],B['g']) if g=='helper-tights']; TV,TF,TW=compact(V,F,W0); TS=Surf(TV,TF)
def tw(p,it=0,f=None):
    w=TS.interp(p,TW)
    if it: w=smooth(w,adj(len(p),f),it)
    return w/w.sum(1,keepdims=True)
def bw(p): w=BS.interp(p,W0[:13380]); return w/w.sum(1,keepdims=True)
def finish(P,H,sub=None):
    """store rest surface, displace mesh by the height field"""
    n=normals(P.v,P.f); P.rest=P.v.copy(); P.disp=H(P.v); P.v=P.v+n*P.disp[:,None]; return P
# ------------------------------------------------------------------ vest
def arm_s(p):
    ax=np.abs(p[:,0]); n=np.array([.985,.17]); return -( (ax-.178)*n[0]+(p[:,2]-1.45)*n[1] )-.10*np.clip(-(p[:,1]+.03),0,1)*np.clip((p[:,2]-1.32)/.1,0,1)
def neck_z(p):
    psi=np.degrees(np.abs(np.arctan2(p[:,0],-(p[:,1]-.0)))); return np.interp(psi,[0,14,36,70,100,180],[1.408,1.447,1.505,1.540,1.545,1.535])
def torso(v,n):
    """pec shelf, lat wedge, ribcage plane and a less pinched waist under the vest"""
    ax=np.abs(v[:,0]); z=v[:,2]; fr=np.clip(-n[:,1]*1.6,0,1); bk=np.clip(n[:,1]*1.6,0,1); sdw=np.clip(np.abs(n[:,0])*1.4-.15,0,1); st=lambda t:1/(1+np.exp(-np.clip(t,-30,30)))
    pec=st((z-1.305-.10*(ax-.08))/.006)*st((1.425-z)/.016)*st((ax-.018)/.007)*st((.150-ax)/.012)*fr; lat=np.exp(-((z-1.290)/.060)**2)*np.clip(sdw+.6*bk*(ax>.08),0,1); wa=np.exp(-((z-1.115)/.060)**2)*sdw; sc=np.exp(-((z-1.40)/.05)**2-((ax-.095)/.05)**2)*bk; ab=np.exp(-((z-1.19)/.05)**2-(ax/.06)**4)*fr
    return v+n*(.013*pec+.010*lat+.012*wa+.007*sc+.004*ab)[:,None]
def vest():
    s=np.minimum(np.minimum(arm_s(TV)+.03,TV[:,2]-.97),1.60-TV[:,2]); v,f,w=cut(TV,TF,TW,s)
    v,f,w=subdiv(v,f,w); M=adj(len(v),f); sm=smooth(v,M,10); v=sm*.45+v*.55; v=v+normals(v,f)*.0075; v=torso(v,normals(v,f))
    v,f,w=cut(v,f,w,np.minimum(arm_s(v),np.minimum(neck_z(v)-v[:,2],v[:,2]-1.0)))
    P=Part('Vest',v,f,w/w.sum(1,keepdims=True),'upper'); finish(P,folds.vest); r=P.rest;d=P.disp; n0=len(P.v); rim(P,.012)
    P.rest=np.vstack([r,P.v[n0:]]); P.disp=np.r_[d,np.zeros(len(P.v)-n0)]; return P
def piping(P,rad=.0032,zone=20,cond=None,name='Piping'):
    out=[]
    for l in loops(P.f): pass
    return out
# ------------------------------------------------------------------ hood
KEY=np.array([ # A inner seam, I inner dip, R rim, O outer, U under, B bottom  (cm)
 [( .2,-14.0,140.0),( .5,-14.6,140.4),( .9,-15.3,140.8),(1.6,-15.2,140.4),(2.1,-14.9,139.8),(2.3,-14.0,139.4)],
 [(2.6,-12.0,144.5),(3.2,-13.0,145.0),(4.2,-14.6,146.2),(5.8,-14.7,145.4),(6.8,-14.0,144.0),(7.0,-12.6,143.0)],
 [(5.6, -6.5,149.0),(6.9,-8.2,150.5),(8.3,-11.4,151.8),(10.6,-11.2,151.0),(11.8,-9.6,149.2),(11.6,-7.8,147.4)],
 [(6.8, -1.0,151.5),(8.8,-2.2,153.0),(12.0,-4.2,156.6),(14.4,-3.6,154.6),(15.2,-2.6,151.8),(14.3,-1.8,148.8)],
 [(6.0,  4.0,152.0),(8.6, 4.8,152.8),(12.2, 5.0,158.8),(15.0, 6.8,155.4),(15.2, 7.4,150.8),(12.8, 6.4,147.0)],
 [(3.6,  6.5,152.0),(5.4, 8.6,152.0),(7.6, 9.4,159.6),(9.8,13.2,155.4),(9.6,13.4,147.6),(7.6, 9.6,143.8)],
 [( .0,  7.0,152.0),( .0, 9.4,151.6),( .0,10.6,159.8),( .0,15.2,155.6),( .0,15.6,146.4),( .0,10.4,141.6)]],float)*C
def hood(nu=65,nv=19):
    K=np.concatenate([KEY*[-1,1,1],KEY[-2::-1]],0) # right V -> back -> left V
    rows=np.stack([catmull(K[:,k],nu) for k in range(K.shape[1])],1) # nu,6,3
    G=np.stack([catmull(rows[i],nv) for i in range(nu)],0) # nu,nv,3
    P=loft(np.transpose(G,(1,0,2)),None,closed_u=False,mat='upper',name='Hood',flip=False); v=P.v
    n=normals(v,P.f); 
    if (n[ nv//2*nu+nu//2 ]@np.array([0,0,1]))<0: P.f=[q[::-1] for q in P.f]; P.uv=[t[::-1] for t in P.uv]
    n=normals(P.v,P.f); P.rest=P.v.copy(); P.disp=folds.hood(P.loc[:,0],P.loc[:,1]); P.v=P.v+n*P.disp[:,None]
    w=tw(P.v,4,P.f); w*=.45; w[:,BI['spine_03']]+=.55; P.W=w; P.zone[:]=1; return P
# ------------------------------------------------------------------ pants
def pants():
    s=np.minimum(np.minimum(1.045-TV[:,2],TV[:,2]-.335),.30-np.abs(TV[:,0])); v,f,W=cut(TV,TF,TW,s); v,f,W=subdiv(v,f,W)
    lo=(v[:,2]<.72); M=adj(len(v),f); sm=smooth(v,M,14); n=normals(sm,f)
    d=np.interp(v[:,2],[.30,.345,.365,.40,.44,.48,.53,.60,.72,.85,.95,1.0,1.04],[.010,.018,.031,.036,.036,.030,.025,.027,.030,.028,.019,.011,.005])
    inner=np.clip(1-(np.abs(sm[:,0])-.012)/.05,0,1)*np.clip((v[:,2]-.55)/.1,0,1); d*=1-.72*inner
    p=sm*.6+v*.4+n*d[:,None]
    # extra loop density where the fabric bunches
    pw=np.hstack([W])
    for zz in np.arange(.372,.70,.0205): p,f,pw=slice_(p,f,pw,p[:,2]-zz)
    W=pw
    p,f,W=subdiv(p,f,W)
    P=Part('Pants',p,f,W/W.sum(1,keepdims=True),'lower'); zc=np.array([p[q,2].mean() for q in f]); 
    P=finish(P,folds.pants); return P
def patch_place(surf,center_fn):
    pass
# ------------------------------------------------------------------ generic slab
def slab(w,h,d,r=.004,nx=3,ny=3,place=None,mat='gear',zone=0,name='slab',corner=.35,dome=0.,shape=None):
    def ax(L,n): i=np.linspace(-L/2+r,L/2-r,n+1); return np.r_[-L/2,-L/2,i,L/2,L/2]
    a=ax(w,nx);b=ax(h,ny); NX,NY=len(a),len(b); A,Bb=np.meshgrid(a,b); H=np.full(A.shape,d); H[1:-1,[1,-2]]=d-r;H[[1,-2],1:-1]=d-r; H[[0,-1],:]=0;H[:,[0,-1]]=0
    for i in(0,1,2):
        for j in(0,1,2):
            for si in(1,-1):
                for sj in(1,-1):
                    y=i if sj>0 else NY-1-i; x=j if si>0 else NX-1-j
                    if i<2 and j<2: A[y,x]+=si*r*corner; Bb[y,x]+=sj*r*corner
    H=H+dome*(1-(2*A/w)**2)*(1-(2*Bb/h)**2)*(H>=d-1e-9)
    if shape: A,Bb,H=shape(A,Bb,H)
    ua=np.r_[-w/2-d,a[1:-1],w/2+d]; ub=np.r_[-h/2-d,b[1:-1],h/2+d]; U,Vv=np.meshgrid(ua,ub)
    p=np.array([place(x,y,z) for x,y,z in zip(A.ravel(),Bb.ravel(),H.ravel())]); f=[];uv=[]
    for i in range(NY-1):
        for j in range(NX-1):
            q=[i*NX+j,i*NX+j+1,(i+1)*NX+j+1,(i+1)*NX+j]; f.append(q); uv.append([(U.ravel()[k],Vv.ravel()[k]) for k in q])
    P=Part(name,p,f,None,mat,uv,zone,np.c_[A.ravel()/w+.5,Bb.ravel()/h+.5]); P.bd=np.minimum(w/2-np.abs(A.ravel()),h/2-np.abs(Bb.ravel())); 
    m=len(f)//2; c=p.mean(0); o=np.array(place(0,0,1.))-np.array(place(0,0,0.)); n=normals(p,f)
    if (n@o).sum()<0: P.f=[q[::-1] for q in P.f];P.uv=[t[::-1] for t in P.uv]
    return P
def frame(o,n,up=(0,0,1)):
    n=np.asarray(n,float);n/=np.linalg.norm(n); up=np.asarray(up,float); up=up-(up@n)*n; up/=np.linalg.norm(up); t=np.cross(up,n); o=np.asarray(o)
    return lambda a,b,h: o+t*a+up*b+n*h
# ------------------------------------------------------------------ belt
def waist(z,off,n=48,surf=None):
    a=np.arange(n)/n*2*np.pi; o=[]
    for t in a:
        d=np.array([np.sin(t),-np.cos(t),0]); h,_=surf.ray(np.array([0,-.02,z])+d*.5,-d); o.append(np.linalg.norm(h-np.array([0,-.02,z])))
    r=np.array(o); 
    for _ in range(6): r=(np.roll(r,1)+2*r+np.roll(r,-1))/4
    return a,r+off
BZ=1.066
def belt(under):
    s=Surf(*under); a,r=waist(BZ,.004,48,s); a2,rl=waist(BZ-.028,.004,48,s); a3,rh=waist(BZ+.028,.004,48,s); r=np.maximum(np.maximum(r,rl),rh)
    prof=[(-.002,-.030),(.0065,-.030),(.0085,-.027),(.0085,.027),(.0065,.030),(-.002,.030)]
    G=np.array([[(np.sin(t)*(q+o),-.02-np.cos(t)*(q+o),BZ+z) for t,q in zip(a,r)] for o,z in prof]); L=loft(G,mat='gear',name='Belt',zone=30); L.loc[:,0]=np.tile(a/(2*np.pi),len(prof))
    if (normals(L.v,L.f)[3*48]@np.array([0,-1,0]))<0: L.f=[q[::-1] for q in L.f];L.uv=[t[::-1] for t in L.uv]
    global BR; BR=lambda t:(np.interp(t%(2*np.pi),np.r_[a,2*np.pi],np.r_[r,r[0]]))
    parts=[L]
    def at(t): 
        e=.05; p=lambda q:np.array([np.sin(q)*(BR(q)+.0085),-.02-np.cos(q)*(BR(q)+.0085),BZ]); d=p(t+e)-p(t-e); n=np.cross(d,[0,0,1.]); n/=np.linalg.norm(n); n=n if n@(p(t)-np.array([0,-.02,BZ]))>0 else -n; return p(t),n
    def pouch(deg,w,h=.094,d=.034,dz=-.002):
        o,n=at(np.radians(deg)); o=o+np.array([0,0,dz])-n*.003; F=frame(o,n); out=[slab(w,h,d,.005,1,1,F,'gear',31,'pouch',.5,.002)]
        fl=lambda a,b,q:(F(0,.0245,0)-o)+F(a,b,q)
        def tap(A,Bb,H): # flap lower edge comes to a shallow point
            k=np.clip((.02-Bb)/.04,0,1); return A,Bb-k*.006*(1-np.abs(2*A/w)),H
        out.append(slab(w+.005,.048,d+.005,.004,2,1,fl,'gear',32,'flap',.4,.002,tap)); out.append(slab(.010,.026,.005,.0015,1,2,lambda a,b,q:F(a,b+.002,d+.0045+q),'gear',33,'tab',.3)); return out
    for deg,w in((40,.043),(63,.056),(94,.060),(124,.052),(149,.050)):
        for s_ in(1,-1): parts+=pouch(s_*deg,w)
    # side-release buckle, gunmetal
    o,n=at(0.); F=frame(o-n*.002,n)
    def waistd(A,Bb,H): return A*(1-.0*Bb),Bb*(1-.24*np.exp(-(A/.013)**2)),H
    parts.append(slab(.072,.068,.013,.0035,4,2,F,'gear',40,'Buckle',.6,.001,waistd))
    for s_ in(1,-1): parts.append(slab(.012,.050,.017,.003,1,3,lambda a,b,q:F(a+s_*.024,b,q),'gear',41,'prong',.5))
    parts.append(slab(.018,.026,.0155,.003,2,2,F,'gear',41,'core',.7))
    for p in parts: rigid(p,('pelvis',.55),('spine_01',.45))
    J=join('Belt',parts,'gear'); return J,at
# ------------------------------------------------------------------ sash
def ribbon(path,width,wdir,n=26,m=7,zone=50,tip=.10,fold=.012,seed=0,W=None,name='tail',ph=0.):
    p=catmull(path,n); wd=catmull(wdir,n); wd/=np.linalg.norm(wd,axis=1,keepdims=True); t=np.gradient(p,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); nn=np.cross(t,wd); nn/=np.linalg.norm(nn,axis=1,keepdims=True)
    s=np.linspace(0,1,n); wi=catmull(np.asarray(width)[:,None],n)[:,0]; x=np.linspace(-1,1,m); G=np.zeros((n,m,3))
    for i in range(n):
        env=np.clip(s[i]*6,0,1)*(1-.55*s[i])+.25
        y=fold*env*(np.sin(x*np.pi*1.15+ph+s[i]*1.6)+.45*np.sin(x*np.pi*2.3+1.7*ph-s[i]*2.2)); G[i]=p[i]+np.outer(x*wi[i]/2,wd[i])+np.outer(y,nn[i])
    # diagonal cut tip
    L=np.linalg.norm(np.diff(p,axis=0),axis=1).sum(); d=(x+1)/2*tip; 
    for j in range(m):
        k=1-(d[j]/L); q=k*s*(n-1); i=np.minimum(np.floor(q).astype(int),n-2); u=(q-i)[:,None]; G[:,j]=(G[i,j]*(1-u)+G[i+1,j]*u)
    P=loft(G,closed_u=False,mat='sash',name=name,zone=zone); return P
def chain_w(P,ch,anchor,n=5):
    P.W=np.zeros((len(P.v),len(DEF))); t=P.loc[:,1]*n; P.W[:,BI[anchor]]=np.clip(1-t/.6,0,1)
    c=np.clip(t-.5,0,n-1); i=np.floor(c).astype(int); u=c-i; rest=1-P.W[:,BI[anchor]]
    for k in range(n): P.W[:,BI[f'sash_{ch}_{k+1:02d}']]+=rest*(np.where(i==k,1-u,0)+np.where(i+1==k,u,0))
    return P
SASHP={}
def sash(at):
    parts=[]
    # band over the belt between the rear pouches + knot
    ts=np.radians(np.linspace(152,208,15)); rows=[]
    for k,z in enumerate(np.linspace(-.021,.021,7)):
        r=[]
        for t in ts:
            o,n=at(t); q=abs(np.degrees(t)-180)/28; sq=.42+.58*np.clip(q*1.5,0,1); r.append(o+n*(.0055+.0022*np.cos(k*2.4+3*q)+.004*(1-q))+np.array([0,0,z*sq+.002]))
        rows.append(r)
    b=loft(np.array(rows),closed_u=False,mat='sash',name='band',zone=51); b.f=[q[::-1] for q in b.f] if (normals(b.v,b.f)[50]@np.array([0,1,0]))<0 else b.f; parts.append(rigid(b,('pelvis',.55),('spine_01',.45)))
    o,n=at(np.pi); th=np.linspace(0,np.pi,9);ph=np.arange(14)/14*2*np.pi; G=np.zeros((9,14,3))
    for i,a in enumerate(th):
        for j,c in enumerate(ph): 
            tw_=1+.07*np.sin(3*c+a*2.5); G[i,j]=o+n*.017+np.array([.0215*np.sin(a)*np.cos(c)*tw_,0,0])+n*(.0165*np.sin(a)*np.sin(c)*tw_)+np.array([0,0,.0245*np.cos(a)*tw_])
    k=loft(G,mat='sash',name='knot',zone=52); 
    if (normals(k.v,k.f)*(k.v-(o+n*.017))).sum()<0: k.f=[q[::-1] for q in k.f];k.uv=[t[::-1] for t in k.uv]
    parts.append(rigid(k,('pelvis',.55),('spine_01',.45)))
    yb=o[1]+.018; z0=BZ-.012
    # back view: viewer-left tail (char left, +x) and viewer-right tail
    tails={'a':([(.004,yb,z0),(.022,yb+.018,.98),(.040,yb+.030,.86),(.056,yb+.034,.72),(.052,yb+.030,.55)],[.022,.055,.082,.088,.082],[(1,-.1,0)]*5,.13,.3),
           'b':([(-.004,yb,z0),(-.026,yb+.016,.985),(-.050,yb+.026,.87),(-.074,yb+.032,.74),(-.092,yb+.034,.62)],[.022,.055,.080,.082,.075],[(1,.1,.12)]*5,-.11,1.9)}
    o2,n2=at(np.radians(-112)); q=o2+n2*.010; x0,y0=q[0],q[1]
    tails['c']=([(x0+.01,y0,BZ-.03),(x0-.045,y0+.012,.93),(x0-.115,y0+.030,.76),(x0-.190,y0+.040,.58),(x0-.205,y0+.040,.38)],[.040,.072,.098,.098,.080],[(.75,.62,.25),(.75,.62,.3),(.8,.5,.3),(.85,.45,.2),(.85,.45,.1)],.17,.9)
    tails['d']=([(x0+.012,y0+.012,BZ-.03),(x0-.012,y0+.045,.92),(x0-.050,y0+.085,.74),(x0-.095,y0+.110,.52),(x0-.120,y0+.115,.29)],[.038,.062,.080,.078,.062],[(.6,.78,.2),(.6,.78,.2),(.7,.68,.2),(.75,.62,.15),(.75,.62,.1)],.15,2.6)
    for c,(p,w,wd,tip,phs) in tails.items():
        r=ribbon(p,w,np.array(wd,float),16,6,50+0*ord(c),abs(tip),.0105,W=None,ph=phs); 
        if tip<0: pass
        chain_w(r,c,'pelvis'); parts.append(r); SASHP[c]=catmull(p,6)
    return join('Sash',parts,'sash')
# ------------------------------------------------------------------ gloves & wraps (left; mirrored)
def fingerw(): return [ [BI[f'{f}_{k:02d}_l'] for k in(1,2,3)] for f in FING]
def glove():
    J=B['J']['l']; e,h=J[1],J[2]; body=[list(q) for q in B['body']]; w=W0[:13380]; p=V[:13380]
    s=np.full(len(p),.4); ax=h-e;L=np.linalg.norm(ax);ax/=L
    for k,ids in enumerate(fingerw()):
        fw=w[:,ids].sum(1)>.5; a=base.joint(V,f'joint-l-finger-{k+1}-1' if k else 'joint-l-finger-1-2');b=base.joint(V,f'joint-l-finger-{k+1}-2' if k else 'joint-l-finger-1-3'); d=b-a; t=((p-a)@d)/(d@d); s[fw]=np.minimum(s[fw],(.52-t[fw]) if k else (.42-t[fw]))
    s=np.minimum(s,((p-e)@ax/L-.86)*4); s[p[:,0]<.3]=-1
    v,f,ww=cut(p,body,w,s,.35); n=normals(v,f); v=v+n*.0028; ww=ww/ww.sum(1,keepdims=True)
    P=Part('glove',v,f,ww,'gear',None,60); P.rest=v.copy(); P.disp=np.zeros(len(v)); rim(P,.003); return P
def hand_frame():
    j=lambda n:base.joint(V,n); k2=j('joint-l-finger-2-1');k5=j('joint-l-finger-5-1');wr=B['J']['l'][2]; m=(k2+k5)/2; up=wr-m; a=k2-k5; n=np.cross(up,a); n/=np.linalg.norm(n)
    c=(m*.55+wr*.45); h1,_=BS.ray(c+n*.08,-n); h2,_=BS.ray(c-n*.08,n); return c,n,up/np.linalg.norm(up),h1,h2
def back_place(c,n,up,off,rad=.055):
    t=np.cross(up,n); t/=np.linalg.norm(t)
    def P(a,b,h):
        x=c+t*a+up*b; hit,_=BS.ray(x+n*.07,-n,.14); q=hit if hit is not None else x-n*abs(a)*.4; return q+n*(off+h)
    return P
def glove_plates():
    c,n,up,h1,h2=hand_frame()
    # back of hand = side away from the thumb pad: pick normal that points outward/up (+x,+z)
    if n[0]+n[2]<0: n=-n
    t=np.cross(up,n); pl=back_place(c,n,up,.0035); o=[]
    o.append(slab(.076,.060,.0060,.0022,4,3,lambda a,b,q:pl(a,b-.010,q),'gear',61,'plate',.5))
    for i in(-1,0,1): o.append(slab(.0195,.048,.0042,.0016,1,2,lambda a,b,q,i=i:pl(a+i*.0230,b-.010,q+.0052),'gear',62,'rib',.5))
    o.append(slab(.074,.018,.0066,.0018,4,1,lambda a,b,q:pl(a,b+.032,q),'gear',63,'strap',.5))
    for i in o: rigid(i,('hand_l',1.))
    return o
def wrap():
    e,h=B['J']['l'][1:]; ax=h-e; L=np.linalg.norm(ax); ax=ax/L; fr=np.array([0,-1.,0]);fr-=(fr@ax)*ax;fr/=np.linalg.norm(fr); sd=np.cross(ax,fr); sd=sd if sd[2]>0 else -sd
    S=20; an=np.arange(S)/S*2*np.pi; ts=np.linspace(.30,1.06,20); Rr=[]
    for t in ts:
        c=e+ax*L*t; Rr.append([np.linalg.norm(BS.ray(c,np.cos(a)*fr+np.sin(a)*sd,.2)[0]-c) for a in an])
    Rr=np.array(Rr); Rr=(np.roll(Rr,1,1)+2*Rr+np.roll(Rr,-1,1))/4
    rad=lambda t:np.array([np.interp(t,ts,Rr[:,j]) for j in range(S)]); prof=[(.335,-.004),(.335,.0030),(.345,.0050),(.385,.0058),(.40,.0052),(.415,.0050)]
    z=[70]*6; k=[.43,.545,.66,.775,.885]
    for i,t in enumerate(k):
        w=[.112,.080,.104,.084,.100][i]; prof+=[(t,.0056),(t+.006,.0128),(t+w-.010,.0082),(t+w,.0050)]; z+=[71,72,71,71]
    prof+=[(.99,.0065),(1.005,.0085),(1.03,.0085),(1.045,.0025)]; z+=[70,70,70,70]
    def skew(t,q):
        i=min(range(5),key=lambda i:abs(k[i]+.045-t)); T=t+(np.array([.030,-.026,.032,-.028,.020])[i]*np.sin(an+.7*i))*np.clip((t-.40)/.05,0,1)*np.clip((.985-t)/.04,0,1); R_=np.array([np.interp(T[j],ts,Rr[:,j]) for j in range(S)]); return R_ if q else T
    G=np.array([[e+ax*L*t+(np.cos(a)*fr+np.sin(a)*sd)*(r+o) for a,r,t in zip(an,skew(t0,1),skew(t0,0))] for t0,o in prof]); P=loft(G,mat='gear',name='wrap',zone=np.array(z)); 
    if (normals(P.v,P.f)[5*S]@(P.v[5*S]-(e+ax*L*.4)))<0: P.f=[q[::-1] for q in P.f];P.uv=[t[::-1] for t in P.uv]
    P.loc[:,1]=np.repeat([t for t,_ in prof],S); w=np.zeros((len(P.v),len(DEF))); t=P.loc[:,1]; u=np.clip((t-.45)/.5,0,1); w[:,BI['lowerarm_l']]=1-u; w[:,BI['lowerarm_twist_l']]=u; hnd=np.clip((t-.985)/.05,0,1)*.6; w*=(1-hnd)[:,None]; w[:,BI['hand_l']]+=hnd; P.W=w
    o=[P]
    for i,t in enumerate(k[:0]):
        a=np.radians(78); c=e+ax*L*(t+.045); r=np.interp(a,an,rad(t+.045)); d=np.cos(a)*fr+np.sin(a)*sd; F=frame(c+d*(r+.0098),d,-ax)
        b=slab(.020,.017,.0045,.0015,2,2,F,'gear',73,'buckle',.6); b.W=np.repeat(P.W[[ (6+4*i+1)*S ]],len(b.v),0); o.append(b)
    return o
# ------------------------------------------------------------------ knee guard (left)
KC=np.array([.153,-.029,.522])
def poly8(P):
    P=np.array(P,float); c=np.arctan2(P[:,1],P[:,0])%(2*np.pi); an=np.sort(np.r_[c-.055,c+.055]%(2*np.pi))
    def o(t):
        d=np.array([np.cos(t),np.sin(t)]); best=9.
        for i in range(len(P)):
            a,e=P[i],P[(i+1)%len(P)]-P[i]; de=d[0]*e[1]-d[1]*e[0]
            if abs(de)<1e-9: continue
            s=(a[0]*e[1]-a[1]*e[0])/de; u=(a[0]*d[1]-a[1]*d[0])/de
            if s>0 and -1e-6<=u<=1+1e-6: best=min(best,s)
        return d*best
    return o,an
def polar(outline,rings,place,mat,zone,name,S=32,an=None):
    """rings: (scale, height, zone)"""
    a=np.arange(S)/S*2*np.pi if an is None else an; S=len(a); O=np.array([outline(t) for t in a]); G=np.array([[place(x*s,y*s,h) for x,y in O] for s,h,_ in rings]); P=loft(G,mat=mat,name=name,zone=np.array([z for *_,z in rings]))
    uv=[]; pos=np.array([[ (x*s*(1+.0)+0,y*s) for x,y in O] for s,h,_ in rings]); ext=np.array([sum(abs(rings[i][1]-rings[i+1][1])for i in range(k,len(rings)-1)) for k in range(len(rings))])
    U=pos+ (O/np.linalg.norm(O,axis=1,keepdims=True))[None]*0; sc=np.array([r[0] for r in rings]); cum=np.r_[0,np.cumsum(np.hypot(np.diff(sc)*.07,np.diff([r[1] for r in rings])))][::-1]; cum=cum-cum.min()
    # radial arc-length uv keeps the walls from collapsing
    U=(O/np.abs(O).max())[None]*np.array([cum[0]-c if False else c for c in (cum.max()-np.r_[0,np.cumsum(np.hypot(np.diff(sc)*.07,np.diff([r[1] for r in rings])))])])[:,None,None]
    U=U.reshape(-1,2); P.uv=[[tuple(U[i]) for i in q] for q in P.f]
    q=[(len(rings)-1)*S+j for j in range(S)]
    P.f.append(q);P.uv.append([tuple(U[i]) for i in q]);P.zone=np.append(P.zone,rings[-1][2]); P.loc=np.c_[np.tile(a/(2*np.pi),len(rings)),np.repeat(sc,S)]; P.bd=np.repeat((1-sc)*.07,S)
    c=place(0,0,0);d=place(0,0,.1)-c
    if (normals(P.v,P.f)@d).sum()<0: P.f=[q[::-1] for q in P.f];P.uv=[t[::-1] for t in P.uv]
    return P
def kneeguard():
    c=KC+np.array([.004,-.004,.008]); R=.094; Rz=.155
    out_dir=np.radians(3)
    def place(a,b,h):
        t=a/R+out_dir; d=np.array([np.sin(t),-np.cos(t),0]); lean=b*.05; y=-(b*b)/(2*Rz); r=R+y+h
        return c+np.array([0,0,b])+d*r+np.array([.02*b*0,-lean*0,0])
    def outer(t):
        x,y=np.cos(t),np.sin(t); w=.079; hh=.099 if y>0 else .104; n=9.; q=(abs(x/w)**n+abs(y/hh)**n+((abs(x/w)+abs(y/hh))/1.44)**n)**(-1/n); X,Y=x*q,y*q; return X*(1-.26*np.clip(-Y/.104,0,1))*(1-.10*np.clip(Y/.099,0,1)),Y
    def inner(t):
        P=1.27*np.array([(-.026,.052),(.026,.052),(.043,.012),(.033,-.040),(.017,-.057),(-.017,-.057),(-.033,-.040),(-.043,.012)])
        d=np.array([np.cos(t),np.sin(t)]); best=1.
        for i in range(8):
            a,b=P[i],P[(i+1)%8]; e=b-a; de=d[0]*-e[1]+e[0]*d[1]
            if abs(de)<1e-9: continue
            s=(a[0]*-e[1]+e[0]*a[1])/de; u=(d[0]*a[1]-d[1]*a[0])/de
            if s>0 and -1e-6<=u<=1+1e-6: best=min(best,s)
        return d*best
    outer,ao_=poly8([(-.046,.100),(.046,.100),(.078,.034),(.066,-.050),(.034,-.106),(-.034,-.106),(-.066,-.050),(-.078,.034)]); inner,ai_=poly8(1.27*np.array([(-.026,.052),(.026,.052),(.043,.012),(.033,-.040),(.017,-.057),(-.017,-.057),(-.033,-.040),(-.043,.012)]))
    o=[polar(outer,[(.93,-.034,80),(1.,-.006,80),(1.,.009,81),(.96,.0145,81),(.87,.0145,81),(.83,.007,82),(.60,.009,82)],place,'gear',80,'kg',32,ao_),
       polar(inner,[(1.02,.004,83),(1.0,.0165,83),(.93,.0205,84),(.52,.0300,84),(.48,.0300,85),(.2,.0305,85)],place,'gear',83,'kgi',32,ai_)]+[slab(.024,.036,.012,.003,1,1,lambda a,b,h,s=s:place(a+s*.090,b+.004,h-.012),'gear',86,'anchor',.5) for s in(1,-1)]
    for p in o: rigid(p,('knee_l',1.))
    # strap round the back of the knee
    return o
def straps(psurf):
    o=[]
    for z,hw in((.541,.0150),):
        S=28; an=np.arange(S)/S*2*np.pi; c=np.array([.155,-.026,z]); r=[]
        for a in an:
            d=np.array([np.sin(a),-np.cos(a),0]); h,_=psurf.ray(c+d*.2,-d,.2); r.append(np.linalg.norm(h-c) if h is not None else .085)
        r=np.array(r); r=np.array([np.percentile(np.take(r,range(i-3,i+4),mode='wrap'),50) for i in range(S)]); r=(np.roll(r,1)+2*r+np.roll(r,-1))/4
        G=np.array([[c+np.array([np.sin(a)*(q+of),-np.cos(a)*(q+of),dz]) for a,q in zip(an,r)] for of,dz in((-.012,-hw),(.0025,-hw),(.0045,-hw*.8),(.0045,hw*.8),(.0025,hw),(-.012,hw))]); P=loft(G,mat='gear',name='kstrap',zone=86)
        if (normals(P.v,P.f)[3*S]@np.array([0,-1.,0]))<0: P.f=[q[::-1] for q in P.f];P.uv=[t[::-1] for t in P.uv]
        P.W=tw(P.v); o.append(P)
    return o
# ------------------------------------------------------------------ boots (left)
def boot_frame():
    j=lambda n:base.joint(V,n); a=j('joint-l-ankle'); t=j('joint-l-toe-3-1'); d=(t-a)*[1,1,0]; d/=np.linalg.norm(d); c_,s_=np.cos(np.radians(9)),np.sin(np.radians(9)); d=np.array([d[0]*c_-d[1]*s_,d[0]*s_+d[1]*c_,0]); return np.array([a[0],a[1],0]),d,np.array([-d[1],d[0],0])
RINGS=np.array([ # F(fwd,up) K(fwd,up) halfwidth  cm
 (6.8,35.4,-8.4,35.4,6.6),(7.8,35.6,-9.4,35.6,7.5),(7.9,36.6,-9.6,36.6,7.6),(7.7,35.9,-9.4,35.9,7.5),(7.5,33.5,-9.3,33.5,7.35),(7.2,30,-9.0,30,7.0),(6.8,26,-8.4,26,6.4),(6.4,22,-7.6,22,5.9),(6.3,19.5,-7.0,18.5,5.6),(6.6,17.2,-6.9,15,5.45),
 (7.6,15.2,-7.1,11.5,5.4),(9.4,13.6,-7.9,7.6,5.35),(11.4,12.3,-8.6,4.4,5.3),(13.4,11.4,-7.5,2.9,5.25),(15.2,10.9,-3.0,2.9,5.35),(17.0,10.7,2.5,2.9,5.6),(18.8,10.6,7.6,2.9,5.85),(20.3,10.4,12,2.7,6.0),(21.8,9.9,16,2.7,5.9),(23.0,8.9,19.3,2.7,5.5),(23.7,7.0,21.8,2.9,4.6)])*C
def bootpt(q,a,ct,d,sd):
    fx,fz,kx,kz,w=q; m=np.array([(fx+kx)/2,(fz+kz)/2]); hv=np.array([(fx-kx)/2,(fz-kz)/2]); c,s=np.cos(a),np.sin(a); n=2.35; k=(abs(c)**n+abs(s)**n)**(-1/n); u=m+hv*c*k; z=max(u[1],.0265)
    sh=np.clip((z-.10)/.26,0,1); lat=sh*(np.interp(.36,[.074,.522],[ct[0],KC[0]])-ct[0]); la=sh*(np.interp(.36,[.074,.522],[ct[1],KC[1]])-ct[1])
    return ct+d*u[0]+sd*(w*s*k)+np.array([lat,la,z])
def half(u): # sole outline half width vs fwd (cm)
    return np.interp(u,[-9.6,-9.2,-8,-6,-3,1,5,9,13,16,19,21.5,23.2,24.2,24.6],[0,3.0,4.6,5.2,5.3,5.1,5.1,5.7,6.25,6.4,6.3,5.8,4.9,3.0,0])
def boot():
    ct,d,sd=boot_frame(); S=20; an=np.arange(S)/S*2*np.pi; o=[]
    R=catmull(RINGS[3:],18); R=np.vstack([RINGS[:3],R]); G=np.array([[bootpt(q,a,ct,d,sd) for a in an] for q in R]); P=loft(G,mat='boots',name='boot',zone=90,cap=False); S1=len(R)
    q=[(S1-1)*S+j for j in range(S)]; cc=len(P.v); P.v=np.vstack([P.v,G[-1].mean(0)+d*.004]); P.loc=np.vstack([P.loc,[0,1]])
    ul=P.uv[-1][2][1]
    for j in range(S): P.f.append([q[j],q[(j+1)%S],cc]);a0=2*np.pi*j/S;a1=2*np.pi*(j+1)/S;P.uv.append([(.03*np.cos(a0)+.05,ul+.05+.03*np.sin(a0)),(.03*np.cos(a1)+.05,ul+.05+.03*np.sin(a1)),(.05,ul+.05)]);P.zone=np.append(P.zone,90)
    if (normals(P.v,P.f)[6*S]@d)<0: P.f=[q[::-1] for q in P.f];P.uv=[t[::-1] for t in P.uv]
    o.append(P)
    # sole
    us=(np.cos(np.linspace(np.pi,0,17))*17.1+7.5); L=[(u,half(u)) for u in us]+[(u,-half(u)) for u in us[1:-1][::-1]]; L=np.array(L)*C; cen=np.array([.075,0]); n=len(L)
    def ring(sc,z,arch=0): 
        r=[]
        for x,y in L:
            q=cen+(np.array([x,y])-cen)*sc; zz=z+arch*.019*np.exp(-((x-.020)/.034)**4)*(z<.012); r.append(ct+d*q[0]+sd*q[1]+np.array([0,0,zz+.012*np.clip((x-.17)/.07,0,1)**1.6*(z<.02)])) 
        return r
    So=loft(np.array([ring(.72,.041),ring(.955,.0480),ring(.985,.0430),ring(.985,.0370),ring(1.0,.0325),ring(1.0,.006,1),ring(.97,.0,1)]),mat='boots',name='sole',zone=np.array([95,95,95,96,96,96,96]),cap=False)
    b=[6*n+j for j in range(n)]; u0=So.uv[-1][2][1]
    for j in range(1,n//2): # bottom strip of quads
        a_,b_,c_,e_=6*n+j,6*n+j+1 if j+1<=n//2 else 0,6*n+(n-j-1)%n if (n-j-1)>=n//2 else 6*n+n//2,6*n+n-j
        if j+1<=n//2 and n-j-1>=n//2:
            q=[a_,b_,c_,e_] if len({a_,b_,c_,e_})==4 else list(dict.fromkeys([a_,b_,c_,e_])); So.f.append(q); So.uv.append([(L[k-6*n][0]+.1,L[k-6*n][1]+u0+.08) for k in q]); So.zone=np.append(So.zone,97)
    q=[6*n,6*n+1,6*n+n-1]; So.f.append(q); So.uv.append([(L[k-6*n][0]+.1,L[k-6*n][1]+u0+.08) for k in q]); So.zone=np.append(So.zone,97)
    wn=normals(So.v,So.f)[4*n+n//2]
    if wn@d<0: So.f=[q[::-1] for q in So.f];So.uv=[t[::-1] for t in So.uv]
    o.append(So)
    RR=catmull(RINGS[3:],200)
    def on(t,a,off): # point on boot upper at ring param t
        i=t*199; q=np.array([np.interp(i,range(200),RR[:,k]) for k in range(5)]); p=bootpt(q,a,ct,d,sd); e=.03
        i2=min(i+3,199);i1=max(i-3,0); qa=np.array([np.interp(i2,range(200),RR[:,k]) for k in range(5)]);qb=np.array([np.interp(i1,range(200),RR[:,k]) for k in range(5)])
        nn=np.cross(bootpt(q,a+e,ct,d,sd)-bootpt(q,a-e,ct,d,sd),bootpt(qa,a,ct,d,sd)-bootpt(qb,a,ct,d,sd)); nn/=np.linalg.norm(nn); m=np.mean([bootpt(q,x,ct,d,sd) for x in(0,np.pi)],0); nn=nn if nn@(p-m)>0 else -nn; return p+nn*off,nn
    global boot_on; boot_on=on
    # two buckled straps
    for t,hw in((.070,.036),(.195,.036),(.318,.034),(.455,.022)):
        G=[]; 
        for of,dt in((-.002,-1),(.0052,-1),(.0072,-.85),(.0072,.85),(.0052,1),(-.002,1)):
            G.append([on(t+dt*hw/.62*.62/.36*.30,a,of)[0] for a in np.arange(20)/20*2*np.pi])
        Q=loft(np.array(G),mat='boots',name='bstrap',zone=91)
        if (normals(Q.v,Q.f)[3*20]@d)<0: Q.f=[q[::-1] for q in Q.f];Q.uv=[t_[::-1] for t_ in Q.uv]
        o.append(Q)
        for a in(np.radians(72),):
            p,nn=on(t,a,.0062); F=frame(p,nn); o.append(slab(.032,.044,.0065,.0020,1,1,F,'boots',92,'bk',.5)); o.append(slab(.015,.020,.0090,.0015,1,1,F,'boots',91,'bk2',.4))
    def plate(t0,t1,a0,a1,off,nt,na,zone=94):
        ta=np.r_[t0,np.linspace(t0+.006,t1-.006,nt),t1]; aa=np.r_[a0,np.linspace(a0+.05,a1-.05,na),a1]; G=np.array([[on(np.clip(t,0,1),a,-.0015 if (i in(0,len(ta)-1) or j in(0,len(aa)-1)) else off)[0] for j,a in enumerate(aa)] for i,t in enumerate(ta)]); Q=loft(G,closed_u=False,mat='boots',name='plate',zone=zone)
        n0=normals(Q.v,Q.f); c_,nn=on((t0+t1)/2,(a0+a1)/2,0.)
        if n0[(len(ta)//2)*len(aa)+len(aa)//2]@nn<0: Q.f=[q[::-1] for q in Q.f];Q.uv=[t_[::-1] for t_ in Q.uv]
        Q.bd=np.array([0. if (i in(0,len(ta)-1) or j in(0,len(aa)-1)) else .001 if (i in(1,len(ta)-2) or j in(1,len(aa)-2)) else .012 for i in range(len(ta)) for j in range(len(aa))]); return Q
    o.append(plate(.01,.375,-.62,.62,.0052,5,4)); o.append(plate(.835,.985,-1.75,1.75,.0040,4,8)); 
    for s_ in(1,-1): o.append(plate(.385,.560,min(s_*1.05,s_*2.15),max(s_*1.05,s_*2.15),.0050,3,4))
    # laces
    for t in np.linspace(.50,.76,5):
        pa=[on(t+.012*np.sign(x)*0+.010*abs(x),x*.62,.0035+.0025*(1-x*x))[0] for x in np.linspace(-1,1,6)]; o.append(tube(pa,.0036,seg=4,mat='boots',zone=93))
        for s_ in(1,-1): p,nn=on(t+.010,s_*.66,.001); o.append(slab(.010,.010,.0035,.0012,1,1,frame(p,nn),'boots',92,'eye',.8))
    for p in o:
        w=np.zeros((len(p.v),len(DEF))); q=(p.v-ct)@d; z=p.v[:,2]; sh=np.clip((z-.10)/.075,0,1); sh=sh*sh*(3-2*sh); ball=np.clip((q-.115)/.045,0,1)*(1-sh); tw_=np.clip((.24-z)/.10,0,1)
        w[:,BI['calf_l']]=sh*(1-tw_); w[:,BI['calf_twist_l']]=sh*tw_; w[:,BI['ball_l']]=ball; w[:,BI['foot_l']]=1-sh-ball; p.W=w
    return o
# ------------------------------------------------------------------ cargo pocket on pants
def pocket(prest):
    s=Surf(*prest)
    def place(a,b,h,off=0.):
        z=.775+b; c=np.array([np.interp(z,[.522,.956],[.153,.112]),np.interp(z,[.522,.956],[-.029,.006]),z]); t=np.radians(76)-a/.112; 
        d=np.array([np.sin(t),-np.cos(t),0]); r=[]
        for dz in(-.05,0,.05):
            q=c+[0,0,dz]; hit,_=s.ray(q+d*.25,-d,.25); r.append(np.linalg.norm(hit-q) if hit is not None else .1)
        return c+d*(np.mean(r)+h+off-.002)
    o=[slab(.150,.185,.026,.006,6,7,place,'lower',100,'pocket',.5,.004)]
    def tap(A,Bb,H): return A,Bb,H
    o.append(slab(.160,.068,.034,.005,6,3,lambda a,b,h:place(a,b+.066,h),'lower',101,'pflap',.5,.003))
    o.append(slab(.150,.012,.030,.004,6,1,lambda a,b,h:place(a,b-.088,h),'lower',102,'phem',.4))
    for p in o: rigid(p,('thigh_l',1.))
    for p in o:
        w=TS.interp(p.v,TW); w=np.repeat(w.mean(0)[None],len(w),0); p.W=w/w.sum(1,keepdims=True)
    return o
def zipper(vp):
    s=Surf(vp.v,vp.f); rows=[]
    zs=np.linspace(1.015,1.425,30); y=np.array([s.ray((0.004,-.6,min(z,1.405)),(0,1,0))[0][1] for z in zs]); y[-1]-=.004
    for z,yy in zip(zs,y): rows.append([(x,yy-h,z) for x,h in((-.0125,-.002),(-.0115,.0026),(-.005,.003),(-.0035,.0048),(.0035,.0048),(.005,.003),(.0115,.0026),(.0125,-.002))])
    P=loft(np.array(rows),closed_u=False,mat='upper',name='Zipper',zone=5)
    if (normals(P.v,P.f)[4*8+3]@np.array([0,-1,0]))<0: P.f=[q[::-1] for q in P.f];P.uv=[t[::-1] for t in P.uv]
    P.W=tw(P.v); yy=y[-2]-.005; F=frame((0,yy,1.400),(0,-1,0)); o=[P]
    for q in(slab(.012,.016,.006,.0015,1,1,F,'upper',6,'slider',.4),slab(.0075,.030,.003,.001,1,2,lambda a,b,h:F(a,b-.022,h+.003),'upper',6,'pull',.4)): q.W=np.repeat(tw(np.array([[0,yy,1.40]])),len(q.v),0); o.append(q)
    return o
def mir(ps): return ps+[mirror(p) for p in ps]
def costume():
    init(); out={}
    ve=vest(); pa=pants(); ho=hood()
    out['Vest']=ve; out['Hood']=ho; z=zipper(ve); out['Zipper']=join('Zipper',z,'upper'); out['Pants']=pa
    u=(np.vstack([ve.v,pa.v]),ve.f+[[i+len(ve.v) for i in q] for q in pa.f]); b,at=belt(u); out['Belt']=b; out['Sash']=sash(at)
    gl=glove(); out['Gloves']=join('Gloves',mir([gl]+glove_plates())); out['Wraps']=join('Wraps',mir(wrap()))
    ps=Surf(pa.v,pa.f); out['KneeGuards']=join('KneeGuards',mir(kneeguard()+straps(ps))); out['Boots']=join('Boots',mir(boot())); out['Pockets']=join('Pockets',mir(pocket((pa.rest,pa.f))))
    return out
