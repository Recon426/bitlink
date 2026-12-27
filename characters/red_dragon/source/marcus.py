"""Marcus = base + landmark-fitted face + sculpted martial-artist arms."""
import numpy as np, base
from scipy.spatial.distance import cdist
S=3000.
def mp(fx,py,sx): return np.array([fx/S, -(sx-450)/S-.05, 1.65-(py-450)/S])
EYE_M=mp(98,387,745); EYE_T=np.array([.0330,-.1452,1.671])
R=26.0 # reference pixels (3x crop) per cm
def tg(dx,dz,dy): # ref px : x from midline, z below eye, y forward of cornea
    return np.array([dx/R*.01, EYE_T[1]-dy/R*.01, EYE_T[2]-dz/R*.01])
LM=[ # model(fx,py,sx) -> ref(dx,dz,dy)
 ((0,325,798),(0,-28,66)), ((0,385,765),(0,0,44)), ((0,440,797),(0,48,72)),
 ((0,505,830),(0,90,98)), ((0,540,790),(0,120,58)), ((0,585,800),(0,155,64)), ((0,602,775),(0,172,52)),
 ((0,620,785),(0,190,58)), ((0,650,766),(0,212,46)), ((0,690,776),(0,252,56)), ((0,742,740),(0,286,24)),
 ((48,518,765),(47,108,42)), ((73,607,750),(70,172,28)),
 ((98,374,742),(87,-11,-3)), ((98,398,740),(87,12,-6)), ((56,390,733),(55,5,-8)), ((133,388,715),(121,-1,-22)),
 ((98,325,775),(85,-31,42)), ((45,335,795),(38,-22,60)), ((150,330,735),(136,-30,8)),
 ((150,450,715),(140,62,-10)),            # cheekbone front
 ((205,430,620),(180,50,-90)),             # zygomatic side
 ((195,602,590),(168,170,-120)),           # masseter
 ((180,690,530),(136,238,-120)),           # jaw angle
 ((95,725,690),(66,272,-12)),              # chin side
 ((130,600,690),(118,176,-40)),            # cheek hollow
 ((225,320,600),(182,-60,-90)),            # temple
 ((150,130,690),(120,-215,-30)), ((0,120,700),(0,-215,-15)),
 ((222,365,450),(196,-46,-215)), ((222,530,490),(190,98,-200)), # ear root top / bottom
 ((262,380,420),(226,-44,-250)),((235,520,470),(205,92,-215)),
]
ANCH=[(0,60,450),(0,60,350),(0,250,150),(0,400,160),(0,600,240),(160,100,350),(220,250,300),(200,350,200),
      (0,850,580),(150,800,450),(0,820,215),(130,850,300),(170,760,420),(0,900,560),(300,860,400),(0,1000,600),(0,1000,200),(500,900,400)]
def _rbf():
    P=[];Q=[]
    for m,t in LM:
        p=mp(*m); q=tg(*t); P.append(p);Q.append(q)
        if m[0]:
            P.append(p*[-1,1,1]);Q.append(q*[-1,1,1])
    for m in ANCH:
        p=mp(*m); P.append(p);Q.append(p)
        if m[0]: P.append(p*[-1,1,1]);Q.append(p*[-1,1,1])
    P=np.array(P);D=np.array(Q)-P
    K=cdist(P,P)-np.eye(len(P))*.004 # smoothing
    A=np.block([[K,np.c_[np.ones(len(P)),P]],[np.c_[np.ones(len(P)),P].T,np.zeros((4,4))]])
    c=np.linalg.solve(A,np.r_[D,np.zeros((4,3))])
    return P,c
_R=_rbf()
def warp(x):
    P,c=_R; z=x[:,2]; w=np.clip((z-1.50)/.06,0,1)*np.clip((.13-np.abs(x[:,0]))/.03,0,1); w=w*w*(3-2*w)
    o=x.copy(); k=w>0
    if k.any():
        d=cdist(x[k],P)@c[:-4]+np.c_[np.ones(k.sum()),x[k]]@c[-4:]; o[k]+=d*w[k][:,None]
    return o
def arm_coords(p,J,side):
    """t along upper(0..1)/fore(1..2) arm, phi (deg): 0 front,90 outer,180 back,-90 inner; radius"""
    s,e,h=J; out_t=np.zeros(len(p)); phi=np.zeros(len(p)); r=np.zeros(len(p))
    ax1=(e-s); L1=np.linalg.norm(ax1); ax1=ax1/L1; ax2=h-e; L2=np.linalg.norm(ax2); ax2/=L2
    t1=((p-s)@ax1)/L1; t2=((p-e)@ax2)/L2
    bis=ax1+ax2; fore=((p-e)@bis)>0
    w=lambda t:np.exp(-(t/.22)**2); db=(p-e)@bis/(ax1@bis); t1=1+(t1-1)*(1-w(t1-1))+w(t1-1)*db/L1; t2=t2*(1-w(t2))+w(t2)*db/L2 # continuous through the elbow mitre
    for m,o,a,t,off in((~fore,s,ax1,t1,0),(fore,e,ax2,t2,1)):
        q=p[m]-o; q=q-(q@a)[:,None]*a
        f=np.array([0,-1.,0]); f=f-(f@a)*a; f/=np.linalg.norm(f)
        l=np.cross(a,f)*side; l=l if l[2]>0 else -l
        phi[m]=np.degrees(np.arctan2(q@l,q@f)); r[m]=np.linalg.norm(q,axis=1); out_t[m]=np.clip(t[m],-.6,1.6)+off
    return out_t,phi,r
def adiff(a,b): return (a-b+180)%360-180
def bump(t,phi,t0,p0,st,sp,pw=2.): 
    d=(np.abs((t-t0)/st)**pw+np.abs(adiff(phi,p0)/sp)**pw); return np.exp(-d)
def arm_height(t,phi,sharp=1.):
    """muscle relief in metres (used for both mesh sculpt and normal map)"""
    h=0*t; e=2.*sharp
    # deltoid : wide at shoulder tapering to a point at t~.5
    w=np.clip(1-(t+.05)/.60,0.001,1)**.75*95; u=np.abs(adiff(phi,88))/w
    d=1/(1+np.exp(np.clip((u-.92)*9*sharp,-40,40))); d*=1/(1+np.exp(np.clip((t-.50)*22,-40,40))); h+=.0085*d*np.clip((t+.35)/.3,0,1)
    h+=.0100*bump(t,phi,.60,2,.27,44,e)             # biceps
    h+=.0070*bump(t,phi,.72,72,.17,18,e)            # brachialis
    h+=.0095*bump(t,phi,.46,138,.24,30,e)           # triceps lateral
    h+=.0095*bump(t,phi,.50,206,.27,34,e)           # triceps long
    h-=.0040*bump(t,phi,.78,172,.13,22,e)           # tendon plate
    h+=.0105*bump(t,phi,1.16,58,.24,34,e)           # brachioradialis
    h+=.0085*bump(t,phi,1.22,-48,.26,46,e)          # flexors
    h+=.0075*bump(t,phi,1.25,135,.26,36,e)          # extensors
    h-=.0035*bump(t,phi,1.02,0,.07,40,e)            # elbow pit
    return h
def vnormals(v,f):
    n=np.zeros_like(v)
    for k in range(2):
        a=f[:,[0,1,2]] if k==0 else f[:,[0,2,3]]
        fn=np.cross(v[a[:,1]]-v[a[:,0]],v[a[:,2]]-v[a[:,0]])
        for i in range(3): np.add.at(n,a[:,i],fn)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
_c=None
def get():
    global _c
    if _c is not None: return _c
    for s in 'lr':
        base.W+=[(f'arms/{s}-upperarm-scale-depth-incr',.35),(f'arms/{s}-upperarm-scale-horiz-incr',.25),(f'arms/{s}-lowerarm-scale-depth-incr',.2)]
    B=base.build(); v=B['v']; J={}
    for s,n in((1,'l'),(-1,'r')): J[n]=[base.joint(v,f'joint-{n}-{k}') for k in('shoulder','elbow','hand')]
    body=np.array([q for q,g in zip(B['f'],B['g']) if g=='body'])
    N=vnormals(v,body)
    for s,n in((1,'l'),(-1,'r')):
        m=(v[:,0]*s>.13)&(v[:,2]>1.0); m[13380:]=False
        t,ph,r=arm_coords(v[m],J[n],s)
        k=np.clip((v[m][:,0]*s-.15)/.05,0,1)*np.clip((1.75-t)/.3,0,1)
        a,b,c_=J[n]; q=v[m]; axp=np.where((t<1)[:,None],a+(b-a)*t[:,None],b+(c_-b)*(t-1)[:,None]); 
        g=.17*np.clip((t-.0)/.3,0,1)*np.clip((1.15-t)/.3,0,1)+.13*np.clip((t-.85)/.3,0,1)*np.clip((1.85-t)/.5,0,1)
        v[m]+=(q-axp)*g[:,None]+N[m]*(arm_height(t,ph,1.45)*2.35*k)[:,None]
        # bigger, blockier hands
        ax=(c_-b)/np.linalg.norm(c_-b); al=(v-c_)@ax; hm=(v[:,0]*s>.30)&(al>-.02); gg=.11*np.clip((al[hm]+.02)/.03,0,1); v[hm]+=(v[hm]-c_)*gg[:,None]
    B['pre']=v.copy(); v[:]=warp(v); B['J']=J; B['body']=body; _c=B; return B
