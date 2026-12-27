"""Art-directed fold / relief height fields (metres). Same function drives the mesh and the normal map."""
import numpy as np
rs=np.random.RandomState
def tri(x): # soft-crested, sharp-valley wave 0..1
    f=np.abs((x%1)*2-1); return np.sqrt(np.clip(1-f*f,0,1))
def noise(p,seed,n=7,fr=1.):
    r=rs(seed); h=0
    for i in range(n):
        k=r.normal(size=p.shape[1]); k/=np.linalg.norm(k); h=h+np.sin(p@k*fr*r.uniform(.6,1.7)*2*np.pi+r.uniform(0,6.28))
    return h/np.sqrt(n)
def g(x,c,s): return np.exp(-((x-c)/s)**2)
HIP=np.array([.112,.006,.956]);KNE=np.array([.153,-.029,.522]);ANK=np.array([.202,-.017,.074])
def leg(p):
    sd=np.where(p[:,0]>=0,1.,-1.); z=p[:,2]
    cx=np.interp(z,[.074,.522,.956],[.202,.153,.112]); cy=np.interp(z,[.074,.522,.956],[-.017,-.029,.006])
    x=np.abs(p[:,0])-cx; y=p[:,1]-cy; return sd,np.degrees(np.arctan2(x,-y)),np.hypot(x,y),z
def ridge(X,Y,pts,w,A,bias=.35):
    """one modelled fold: a wedge along a polyline, steep on its lower side, pinching out at both ends"""
    P=np.array(pts,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; best=np.full(len(X),9.); sg=np.zeros(len(X)); tt=np.zeros(len(X))
    for k in range(len(P)-1):
        a,e=P[k],P[k+1]-P[k]; l2=e@e; t=np.clip(((X-a[0])*e[0]+(Y-a[1])*e[1])/l2,0,1); dx=X-a[0]-t*e[0]; dy=Y-a[1]-t*e[1]; d=np.hypot(dx,dy); m=d<best; best[m]=d[m]; sg[m]=np.sign(dy)[m]; tt[m]=((L[k]+t*np.sqrt(l2))/L[-1])[m]
    ww=np.where(sg>0,w*(1+bias),w*(1-bias))*(.55+.45*np.sin(np.pi*np.clip(tt,.02,.98))**.5); return A*np.clip(1-best/ww,0,1)**.9*np.sin(np.pi*np.clip(tt*.88+.06,0,1))**.6
LEG=[ # (deg round the leg: 0 front, +out, height m), width, height
 ([(-78,.905),(-20,.865),(58,.80)],.046,.024),([(-82,.835),(-15,.785),(48,.70)],.044,.023),([(-80,.752),(-10,.705),(35,.655)],.034,.017),([(105,.945),(60,.90),(12,.885)],.032,.013),([(70,.775),(110,.735),(150,.70)],.034,.015),
 ([(-112,.885),(-175,.835),(-235,.80)],.044,.021),([(-108,.79),(-170,.735),(-230,.71)],.040,.019),
 ([(-95,.660),(-30,.628),(20,.640),(80,.612)],.024,.019),([(75,.645),(130,.610),(190,.628),(255,.600)],.030,.024),([(85,.575),(140,.552),(200,.565),(258,.540)],.026,.022),
 ([(-120,.500),(-60,.470),(0,.452),(55,.482),(115,.455),(170,.490)],.032,.028),([(-165,.462),(-110,.430),(-45,.418),(15,.408),(70,.430),(130,.402),(185,.440)],.031,.030),([(-180,.392),(-100,.376),(-20,.372),(60,.384),(150,.372),(180,.392)],.018,.012)]
def pants(p):
    sd,ph,r,z=leg(p); h=0*z; z2=z+.010*sd*np.sin(np.radians(ph)+.8)
    for pts,w,A in LEG:
        P=[(a/180*.33,b) for a,b in pts]; q=0*z
        for o in(-360,0,360): q=np.maximum(q,ridge((ph+o)/180*.33,z2,P,w,A))
        h=np.maximum(h,q)
    h-=.004*g(z,.44,.09); f=np.clip((1.03-z)/.05,0,1)*np.clip((z-.350)/.02,0,1); return h*f
def vest(p):
    x,y,z=p.T; a=np.arctan2(x,-y); q=np.c_[np.sin(a)*.9,np.cos(a)*.9,z*7]
    w1=noise(q,41,5,.6); w2=noise(q,43,6,1.0); h=0*z
    m=np.clip((1.24-z)/.10,0,1); h+=.0140*m*np.clip(.45+.55*w1,.05,1.1)*(tri(z/.074+.5*np.cos(2*a)*np.sign(z-1.12)*.5+.38*w2)-.5)
    # drag from armpit toward sternum / spine
    ax=np.abs(x); m=np.exp(-((z-1.285-.25*(ax-.15))/.055)**2)*np.clip((ax-.05)/.07,0,1); h+=.0115*m*np.clip(.6+.4*w2,0,1)*(tri((z+.55*ax)/.060+.2*w1)-.5)
    m=g(z,1.45,.05)*np.clip((ax-.06)/.04,0,1); h+=.003*m*(tri((z*.5+ax)/.034+.2*w2)-.5)
    c=np.maximum(noise(q,47,3,1.5),noise(q,53,3,1.6)); h+=0*c
    return h*np.clip((np.abs(x)-.012)/.02,.15,1)
def hood(u,v): # u 0..1 around rim, v 0..1 inner->outer
    q=np.c_[u*9,v*2.2]; w=noise(q,61,6,.6); b=np.exp(-((u-.5)/.22)**2); s=np.abs(u-.5)
    h=.017*np.clip((v-.40)/.15,0,1)*np.clip((1-v)/.12,0,1)*(tri(v*3.0-2.2*s+.15*w)-.5)*(.35+.65*b)
    h+=.008*np.clip((.36-v)/.08,0,1)*(tri(u*10+v*2+.4*w)-.5); return h
def boot(z,ph): return .0022*(tri(z/.032+.25*np.cos(np.radians(ph)*2))-.5)*g(z,.155,.03)
