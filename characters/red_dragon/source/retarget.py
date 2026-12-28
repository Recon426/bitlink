"""ACCAD Male 2 martial arts mocap (CC BY 3.0) -> RIG_Marcus.  python src/retarget.py OUTDIR BVHDIR [clip ...]"""
import bpy,sys,os,glob,json,math,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bvh,rig
from mathutils import Matrix,Vector
from scipy.spatial.transform import Rotation as Ro
from scipy.ndimage import gaussian_filter1d as gf
N=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9); FPS=30
HI,SPS=['LeftHand','RightHand','LeftFoot','RightFoot'],{'l':'Left','r':'Right'}
class Src:
    def __init__(s,D):
        s.F={os.path.basename(f)[6:-4]:f for f in glob.glob(D+'/**/*.bvh',recursive=True)}; a=bvh.read(s.F['A1_Stand']); n=a['n']; s.n=n
        s.cal=np.stack([Ro.from_matrix(a['G'][:,i]).mean().as_matrix() for i in range(len(n))]); s.leg=sum(np.linalg.norm(a['P'][0,n[x]]-a['P'][0,n[y]]) for x,y in(('LeftUpLeg','LeftLeg'),('LeftLeg','LeftFoot'))); s.hip0=a['P'][:,[n['LeftUpLeg'],n['RightUpLeg']],2].mean(); s.ank0=a['P'][:,[n['LeftFoot'],n['RightFoot']],2].mean(); s.toe0=a['P'][:,[n['LeftToeBase'],n['RightToeBase']],2].mean(); y=N(a['P'][:,n['LeftUpLeg']].mean(0)-a['P'][:,n['RightUpLeg']].mean(0)); s.yaw=math.atan2(y[1],y[0])
        # flexion axis of elbow / knee, constant in the upper bone's frame : averaged over well-bent frames of several clips
        s.h={}
        for sd,S in SPS.items():
            for limb,u,l,e in(('arm','Arm','ForeArm','Hand'),('leg','UpLeg','Leg','Foot')):
                acc=np.zeros(3)
                for c in('E8_Bounce','E1_JabLeft','E2_JabRight','A7_Crouch','D1_StandToReady','E13_BlockRightHigh'):
                    b=bvh.read(s.F[c]); P,G=b['P'],b['G']; U=P[:,n[S+l]]-P[:,n[S+u]]; L=P[:,n[S+e]]-P[:,n[S+l]]; x=np.cross(N(U),N(L)); k=np.linalg.norm(x,axis=1)>.5; acc+=np.einsum('nji,nj->ni',G[:,n[S+u]],x)[k].sum(0)
                s.h[limb+sd]=acc/np.linalg.norm(acc)
    def clip(s,name,a=None,b=None):
        d=bvh.read(s.F[name]); st=round((1/FPS)/d['dt']); G,P=d['G'][::st],d['P'][::st]; return G[a:b],P[a:b]
def smooth_rot(R,sig):
    q=Ro.from_matrix(R).as_quat(); 
    for i in range(1,len(q)): q[i]*=1 if q[i]@q[i-1]>=0 else -1
    return Ro.from_quat(gf(q,sig,axis=0,mode='nearest')).as_matrix()
class Target:
    def __init__(s,R):
        s.R=R; s.ps=rig.Poser(R); r=s.rest=s.ps.rest; s.ps.solve({'ground':False}); p=lambda b:r[b][:3,3]; s.L={(l,k,d):np.linalg.norm(p(y+d)-p(x+d)) for d in('_l','_r') for l,k,x,y in(('arm',0,'upperarm','lowerarm'),('arm',1,'lowerarm','hand'),('leg',0,'thigh','calf'),('leg',1,'calf','foot'))}
        s.hipoff=(p('thigh_l')+p('thigh_r'))/2-p('pelvis'); s.sg={}
        for l,x,y,z in(('arm','upperarm','lowerarm','hand'),('leg','thigh','calf','foot')):
            for d in('_l','_r'): s.sg[l+d]=np.sign(np.cross(p(y+d)-p(x+d),p(z+d)-p(y+d))@r[x+d][:3,0])
        s.ps.thumb('_l'); s.ps.thumb('_r'); s.sup={} # support points of every bone's skin, for floor tests
        dr=np.random.default_rng(0).normal(size=(60,3))
        for o in bpy.data.objects:
            if o.type!='MESH' or o.find_armature() is not R or o.name.startswith(('FX','Loong')): continue
            V=np.array([o.matrix_world@v.co for v in o.data.vertices]); g=np.array([max(v.groups,key=lambda q:q.weight).group if v.groups else -1 for v in o.data.vertices])
            for vg in o.vertex_groups:
                if vg.name in s.rest and not vg.name.startswith('sash'):
                    p=V[g==vg.index]
                    if len(p): s.sup.setdefault(vg.name,[]).append(p[np.unique((p@dr.T).argmax(0))])
        s.sup={b:(np.linalg.inv(s.rest[b])@np.c_[np.concatenate(p),np.ones(sum(map(len,p)))].T) for b,p in s.sup.items()}
    def fk(s,W,loc,root,fist):
        """W: world rotations for driven bones ; everything else follows its parent"""
        M={}; r=s.rest
        for b in s.ps.order:
            p=s.ps.par[b]; D=M[p]@np.linalg.inv(r[p])@r[b] if p else r[b].copy()
            if b=='root': D[:2,3]+=root
            if b=='pelvis': D[:3,3]=loc
            if b in W: D[:3,:3]=W[b]
            elif b[:-2] in rig.FCH: D[:3,:3]=D[:3,:3]@s.ps.curl(b[:-2],fist,b[-2:])
            M[b]=D
        s.ps.M=M; return M
    def basis(s,M):
        r=s.rest; o={}
        for b in s.ps.order:
            p=s.ps.par[b]; base=M[p]@np.linalg.inv(r[p])@r[b] if p else r[b]; o[b]=np.linalg.inv(base)@M[b]
        return o
def fr(y,x): x=N(x-(x@y)*y); return np.stack([x,y,np.cross(x,y)],1)
def ik(h,t,A,B,kn0):
    v=t-h; D=min(np.linalg.norm(v),(A+B)*.9995); n=N(v); x=(A*A-B*B+D*D)/(2*D); e=kn0-h; e=N(e-(e@n)*n); return h+n*x+e*math.sqrt(max(A*A-x*x,0)),h+n*D
def retarget(S,T,G,P,fist=1.,smooth=.55,zadj=None):
    n,c=S.n,S.cal; F=len(G); Y=Ro.from_euler('z',-S.yaw).as_matrix(); sc=(T.L['leg',0,'_l']+T.L['leg',1,'_l'])/S.leg; r=T.rest
    G=np.stack([smooth_rot(G[:,i],smooth) for i in range(G.shape[1])],1); P=gf(P,smooth,axis=0,mode='nearest'); dl=lambda j:G[:,n[j]]@c[n[j]].T # world delta from the relaxed stand
    dl=(lambda f:lambda j:np.einsum('ij,njk,kl->nil',np.eye(3),f(j),Y.T))(dl) # the performer's stand was turned by yaw
    W={}
    for j,b in(('Hips','pelvis'),('ToSpine','spine_01'),('Spine','spine_02'),('Spine1','spine_03'),('Head','head')): W[b]=dl(j)@r[b][:3,:3]
    mid=lambda a,b,t:np.stack([(Ro.from_matrix(x)*Ro.from_rotvec((Ro.from_matrix(x).inv()*Ro.from_matrix(y)).as_rotvec()*t)).as_matrix() for x,y in zip(a,b)])
    dn=dl('Neck'); W['neck_01']=mid(dl('Spine1'),dn,.6)@r['neck_01'][:3,:3]; W['neck_02']=mid(dn,dl('Head'),.35)@r['neck_02'][:3,:3]
    for sd,SS in SPS.items():
        d='_'+sd; W['clavicle'+d]=mid(dl('Spine1'),dl(SS+'Shoulder'),.7)@r['clavicle'+d][:3,:3]
        for l,(u,m,e),(bu,bm,be) in(('arm',('Arm','ForeArm','Hand'),('upperarm','lowerarm','hand')),('leg',('UpLeg','Leg','Foot'),('thigh','calf','foot'))):
            U=N(P[:,n[SS+m]]-P[:,n[SS+u]]); Lw=N(P[:,n[SS+e]]-P[:,n[SS+m]]); x=np.cross(U,Lw); hc=G[:,n[SS+u]]@S.h[l+sd]; h=N(gf(x+hc*np.clip(.55-np.linalg.norm(x,axis=1),.03,.55)[:,None],.6,axis=0)); g=T.sg[l+d]
            W[bu+d]=np.stack([fr(a,b*g) for a,b in zip(U,h)]); W[bm+d]=np.stack([fr(a,b*g) for a,b in zip(Lw,h)])
        dh=G[:,n[SS+'Hand']]; out=Y.T@np.array([1. if sd=='l' else -1,0,0]); nl=c[n[SS+'Hand']].T@out; back=dh@nl; e=dh[:,:,0]; fw=W['lowerarm'+d][:,:,1]; e=N(.30*e*np.sign((e*fw).sum(1,keepdims=True))+.70*fw); bk=back-(back*e).sum(1,keepdims=True)*e
        W['hand'+d]=np.stack([np.stack([np.cross(a,N(b)),a,N(b)],1) for a,b in zip(e,bk)])
        hz=P[:,n[SS+'Hand'],2]; q=np.clip((.24-hz)/.12,0,1); q=gf(q*q*(3-2*q),1.,mode='nearest') # hands that reach the floor become flat palms
        if q.max()>.01:
            ch=dl('Spine1'); v=(ch@np.array([0,-1.,0])+ch@np.array([0,0,1.]))*[1,1,0]; v=N(v+1e-6); up=np.array([0,0,1.]); fl=np.stack([np.stack([np.cross(a,up),a,up],1) for a in v]); W['hand'+d]=np.stack([lerpR(a,b,t) for a,b,t in zip(W['hand'+d],fl,q)])
        W['foot'+d]=dl(SS+'Foot')@r['foot'+d][:3,:3]; W['ball'+d]=dl(SS+'ToeBase')@r['ball'+d][:3,:3]
    hip=(P[:,n['LeftUpLeg']]+P[:,n['RightUpLeg']])/2*sc; R0=np.einsum('nij,jk->nik',W['pelvis'],r['pelvis'][:3,:3].T); loc=hip-np.einsum('nij,j->ni',R0,T.hipoff); org=np.r_[loc[0,:2],0]; loc=loc-org+np.r_[r['pelvis'][:2,3],0]
    zt=(r['thigh_l'][2,3]+r['thigh_r'][2,3])/2-S.hip0*sc; loc[:,2]+=zt # standing height matches exactly
    # ---- contacts from the source feet
    con={}
    for sd,SS in SPS.items():
        a,t=P[:,n[SS+'Foot']],P[:,n[SS+'ToeBase']]; v=np.linalg.norm(np.gradient(t,axis=0),axis=1)*FPS; k=(t[:,2]<S.toe0+.035)&(v<.42)&(P[:,n['Hips'],2]>.33); k=np.convolve(k,np.ones(3),'same')>=2 if F>4 else k; con['_'+sd]=(k,a[:,2]<S.ank0+.030)
    root=np.zeros((F,2)); X=[]
    M=[T.fk({b:w[i] for b,w in W.items()},loc[i],root[i],fist) for i in range(F)]
    # feet: flat while the heel is down, ball flat while pushing off, ankles locked in plan during contact
    for d in('_l','_r'):
        k,hd=con[d]; kw=np.clip(gf(k.astype(float),1.),0,1); hw=np.clip(gf((k&hd).astype(float),1.),0,1)
        for i in range(F):
            f=W['foot'+d][i]; y=f[:,1]*[1,1,0]; q0=r['foot'+d][2,1]; fl=np.r_[N(y[:2])*math.sqrt(1-q0*q0),q0]; flat=T.ps._f(fl,(0,0,1.)); W['foot'+d][i]=(Ro.from_matrix(f)*Ro.from_rotvec((Ro.from_matrix(f).inv()*Ro.from_matrix(flat)).as_rotvec()*hw[i])).as_matrix()
            f=W['foot'+d][i]; b=W['ball'+d][i]; by=np.r_[N(f[:2,1]),0]; bf=T.ps._f(by,(0,0,1.)); foll=f@r['foot'+d][:3,:3].T@r['ball'+d][:3,:3]; W['ball'+d][i]=(Ro.from_matrix(foll)*Ro.from_rotvec((Ro.from_matrix(foll).inv()*Ro.from_matrix(bf)).as_rotvec()*kw[i]*np.clip((np.linalg.norm(f[:2,1])-.35)/.3,0,1))).as_matrix() # not when the foot points straight down
    so=T.ps.soles(); ri={b:np.linalg.inv(r[b]) for b in('foot_l','foot_r','ball_l','ball_r')}
    def sole(Mi,d): return min(((Mi[b+d]@ri[b+d]@q.T)[2]).min() for b,q in zip(('foot','ball'),so[d]))
    fkall=lambda:[T.fk({b:w[i] for b,w in W.items()},loc[i],root[i],fist) for i in range(F)]
    M=fkall(); lowz=np.array([[sole(m,d) for d in('_l','_r')] for m in M]); K=np.stack([con['_l'][0],con['_r'][0]],1)
    # pelvis height: average contact error removed smoothly, legs absorb the rest
    e=np.where(K,lowz,np.nan); has=K.any(1); er=np.full(F,np.nan); er[has]=np.nanmin(e[has],1); 
    if has.any(): er=np.interp(np.arange(F),np.flatnonzero(has),er[has]); loc[:,2]-=np.clip(gf(er,2.5,mode='nearest'),-.12,.12)
    M=fkall(); tgt={}
    for j,d in enumerate(('_l','_r')):
        a=np.array([m['foot'+d][:3,3] for m in M]); low=np.array([sole(m,d) for m in M]); k=con[d][0]; w=np.clip(gf(k.astype(float),1.1),0,1); t=a.copy(); i=0
        # ball of the foot is the pivot that stays put
        bl=np.array([m['ball'+d][:3,3] for m in M]); off=a-bl; lock=bl.copy(); 
        while i<F:
            if k[i]:
                q=i
                while q<F and k[q]: q+=1
                lock[i:q,:2]=np.median(bl[i:q,:2],0) if np.ptp(bl[i:q,:2],0).max()<.10 else gf(bl[i:q,:2],3,axis=0,mode='nearest'); i=q
            else: i+=1
        dx=np.where(k[:,None],lock-bl,0); 
        if k.any(): 
            ii=np.flatnonzero(k); fill=np.stack([np.interp(np.arange(F),ii,dx[ii,x]) for x in range(3)],1); t[:,:2]+=(fill*w[:,None])[:,:2]
        t[:,2]-=np.where(low<0,low,low*w); tgt[d]=t
    # hips drop if a planted leg cannot reach
    need=np.zeros(F)
    for d in('_l','_r'):
        h=np.array([m['thigh'+d][:3,3] for m in M]); Lm=(T.L['leg',0,d]+T.L['leg',1,d])*.996; v=tgt[d]-h; hz=np.linalg.norm(v[:,:2],axis=1); mx=np.sqrt(np.maximum(Lm**2-hz**2,.01)); need=np.maximum(need,np.where(con[d][0],np.maximum(-v[:,2]-mx,0),0))
    loc[:,2]-=np.maximum(gf(need,1.5),need*.0); M=fkall()
    for d in('_l','_r'):
        for i in range(F):
            h=M[i]['thigh'+d][:3,3]; kn,an=ik(h,tgt[d][i],T.L['leg',0,d],T.L['leg',1,d],M[i]['calf'+d][:3,3]); u,lw=N(kn-h),N(an-kn); g=T.sg['leg'+d]; x=np.cross(u,lw); x=x if np.linalg.norm(x)>.04 else W['thigh'+d][i][:,0]*g; x=N(x); W['thigh'+d][i]=fr(u,x*g); W['calf'+d][i]=fr(lw,x*g)
    root=gf(loc[:,:2]-r['pelvis'][:2,3],FPS*.25,axis=0,mode='nearest'); root=root-root[0]*np.linspace(1,0,F)[:,None]**8
    return dict(W=W,loc=loc,root=root,fist=np.full(F,fist),con={d:con[d][0] for d in con})
# ------------------------------------------------------------------ editing
def cut(c,a,b): return dict(W={k:v[a:b] for k,v in c['W'].items()},loc=c['loc'][a:b].copy(),root=c['root'][a:b].copy(),fist=c['fist'][a:b],con={d:v[a:b] for d,v in c['con'].items()})
def lerpR(A,B,t): A,B=Ro.from_matrix(A),Ro.from_matrix(B); return (A*Ro.from_rotvec((A.inv()*B).as_rotvec()*t)).as_matrix()
def shift(c,xy): c['loc'][:,:2]+=xy; c['root']+=xy; return c
def feet_loop(T,c):
    L=len(c['loc'])-1; tr=c['loc'][-1,:2]-c['loc'][0,:2]; q=dict(W={k:np.concatenate([v[:-1]]*3+[v[-1:]]) for k,v in c['W'].items()},loc=np.concatenate([c['loc'][:-1]+np.r_[tr*i,0] for i in range(3)]+[c['loc'][-1:]+np.r_[tr*2,0]]),root=np.concatenate([c['root'][:-1]+tr*i for i in range(3)]+[c['root'][-1:]+tr*2]),fist=np.r_[np.tile(c['fist'][:-1],3),c['fist'][-1:]],con={d:np.r_[np.tile(v[:-1],3),v[-1:]] for d,v in c['con'].items()})
    q=cut(feet(T,q),L,2*L+1); q['loc'][:,:2]-=tr; q['root']-=tr
    for v in q['W'].values(): v[-1]=v[0]
    q['loop']=True; return q
def ms(T,c): return [T.fk({b:w[i] for b,w in c['W'].items()},c['loc'][i],c['root'][i],c['fist'][i]) for i in range(len(c['loc']))]
def fade(A,B,w):
    """blend two rotation tracks ; the path between them may not switch sides from one frame to the next"""
    A,B=Ro.from_matrix(A),Ro.from_matrix(B); d=(A.inv()*B).as_rotvec()
    for i in range(1,len(d)):
        l=np.linalg.norm(d[i]); alt=d[i]*(1-2*np.pi/max(l,1e-9))
        if np.linalg.norm(alt-d[i-1])<np.linalg.norm(d[i]-d[i-1]): d[i]=alt
    return (A*Ro.from_rotvec(d*w[:,None])).as_matrix()
def join(T,a,b,x=6,pivot='_l',match=True):
    """crossfade b onto a.  The pivot foot stays planted through the blend, the other one takes a small step"""
    b=cut(b,0,None); na=len(a['loc'])
    if match: A=T.fk({k:v[na-x//2] for k,v in a['W'].items()},a['loc'][na-x//2],a['root'][na-x//2],1.)['ball'+pivot][:2,3].copy(); B=T.fk({k:v[x//2] for k,v in b['W'].items()},b['loc'][x//2],b['root'][x//2],1.)['ball'+pivot][:2,3]; shift(b,A-B)
    w=np.linspace(0,1,x+2)[1:-1]; w=w*w*(3-2*w); o={}
    o['W']={k:np.concatenate([a['W'][k][:-x],fade(a['W'][k][-x:],b['W'][k][:x],w),b['W'][k][x:]]) for k in a['W']}
    for d in('_l','_r'): # toes are blended relative to the foot
        for i in range(x): rl=lambda c,j:c['W']['foot'+d][j].T@c['W']['ball'+d][j]; o['W']['ball'+d][na-x+i]=o['W']['foot'+d][na-x+i]@lerpR(rl(a,na-x+i),rl(b,i),w[i])
    for k in('loc','root'): o[k]=np.concatenate([a[k][:-x],a[k][-x:]*(1-w[:,None])+b[k][:x]*w[:,None],b[k][x:]])
    o['fist']=np.concatenate([a['fist'][:-x],a['fist'][-x:]*(1-w)+b['fist'][:x]*w,b['fist'][x:]])
    o['con']={d:np.concatenate([a['con'][d][:-x],a['con'][d][-x:]&b['con'][d][:x] if d==pivot or not match else np.zeros(x,bool),b['con'][d][x:]]) for d in a['con']}
    o['steps']=a.get('steps',[])+([(na-x,na,'_r' if pivot=='_l' else '_l')] if match else []); return o
def feet(T,c):
    """after blending : plant the feet again (ball of the foot fixed, sole on the floor) with leg IK"""
    F=len(c['loc']); so=T.ps.soles(); r=T.rest; ri={b:np.linalg.inv(r[b]) for b in('foot_l','foot_r','ball_l','ball_r')}; W=c['W']; M=ms(T,c)
    for d in('_l','_r'):
        k=c['con'][d]; bl=np.array([m['ball'+d][:3,3] for m in M]); an=np.array([m['foot'+d][:3,3] for m in M]); low=np.array([min(((m[b+d]@ri[b+d]@q.T)[2]).min() for b,q in zip(('foot','ball'),so[d])) for m in M]); dx=np.zeros((F,2)); i=0
        while i<F:
            if k[i]:
                q=i
                while q<F and k[q]: q+=1
                dx[i:q]=(np.median(bl[i:q,:2],0) if np.ptp(bl[i:q,:2],0).max()<.12 else gf(bl[i:q,:2],3,axis=0,mode='nearest'))-bl[i:q,:2]; i=q
            else: i+=1
        if k.any(): ii=np.flatnonzero(k); f=np.stack([np.interp(np.arange(F),ii,dx[ii,j]) for j in(0,1)],1); w=np.maximum(gf(k.astype(float),1.),k)
        else: f=dx; w=np.zeros(F)
        t=an.copy(); t[:,:2]+=f*w[:,None]; t[:,2]-=np.where(low<0,low,low*w)
        for a,b,e in c.get('steps',[]):
            if e==d: 
                D=np.linalg.norm(bl[min(b,F-1)]-bl[max(a-1,0)]); n=b-a+2; t[a-1:b+1,2]+=min(.05,.35*D)*np.sin(np.linspace(0,np.pi,n))[:len(t[a-1:b+1])]
        for i in range(F):
            h=M[i]['thigh'+d][:3,3]; kn,e=ik(h,t[i],T.L['leg',0,d],T.L['leg',1,d],M[i]['calf'+d][:3,3]); u,lw=N(kn-h),N(e-kn); g=T.sg['leg'+d]; x=np.cross(u,lw); x=N(x) if np.linalg.norm(x)>.04 else W['thigh'+d][i][:,0]*g; W['thigh'+d][i]=fr(u,x*g); W['calf'+d][i]=fr(lw,x*g)
    return c
ARM=('hand','lowerarm','upperarm','thumb','index','middle','ring','pinky','clavicle'); FT=('foot','ball')
def body_low(T,m,arms=False): return min((m[b]@q)[2].min() for b,q in T.sup.items() if not b.startswith(FT) and b.startswith(ARM)==arms and b in m)
def floor(T,c):
    """keep knees, trunk, head and hands above the floor (feet are handled by IK)"""
    for _ in range(3):
      lo=np.array([body_low(T,m) for m in ms(T,c)])
      if lo.min()<-.0005: up=np.maximum(-lo,0); c['loc'][:,2]+=np.maximum(gf(np.maximum.reduce([np.roll(up,k) if k==0 else np.r_[np.full(max(k,0),up[0]),up[:len(up)-k]] if k>0 else np.r_[up[-k:],np.full(-k,up[-1])] for k in(-2,-1,0,1,2)]),1.,mode='nearest'),up); feet(T,c)
    M=ms(T,c); W=c['W']
    for d in('_l','_r'):
        q=[b for b in T.sup if b.endswith(d) and b.startswith(ARM[:1]+ARM[3:8])]; wr=np.array([min((m[b]@T.sup[b])[2].min() for b in q) for m in M]); up=np.maximum(-wr,0)
        if not up.any(): continue
        up=np.maximum(gf(up,1.,mode='nearest'),up)
        for i in np.flatnonzero(up>1e-4):
            h=M[i]['upperarm'+d][:3,3]; kn,an=ik(h,M[i]['hand'+d][:3,3]+[0,0,up[i]],T.L['arm',0,d],T.L['arm',1,d],M[i]['lowerarm'+d][:3,3]); u,lw=N(kn-h),N(an-kn); g=T.sg['arm'+d]; x=np.cross(u,lw); x=N(x) if np.linalg.norm(x)>.04 else W['upperarm'+d][i][:,0]*g; W['upperarm'+d][i]=fr(u,x*g); W['lowerarm'+d][i]=fr(lw,x*g)
    return c
def turn(c,a):
    Z=Ro.from_euler('z',a).as_matrix(); c=cut(c,0,None); c['W']={k:Z@v for k,v in c['W'].items()}; p=c['loc'][0,:2].copy(); o=p-c['root'][0]
    c['loc'][:,:2]=(c['loc'][:,:2]-p)@Z[:2,:2].T+p; c['root']=(c['root']-p+o)@Z[:2,:2].T+p-o; return c
def heading(c,i): x=c['W']['pelvis'][i][:,0]; return math.atan2(x[1],x[0])
def retime(c,n):
    F=len(c['loc']); t=np.linspace(0,F-1,n) if np.ndim(n)==0 else np.asarray(n,float); a=np.minimum(t.astype(int),F-2); w=t-a; L=lambda v:v[a]*(1-w.reshape(-1,*[1]*(v.ndim-1)))+v[a+1]*w.reshape(-1,*[1]*(v.ndim-1))
    return dict(W={k:np.stack([lerpR(v[i],v[i+1],q) for i,q in zip(a,w)]) for k,v in c['W'].items()},loc=L(c['loc']),root=L(c['root']),fist=L(c['fist']),con={d:v[np.round(t).astype(int)] for d,v in c['con'].items()})
def like(T,a,b,i=-4,j=3):
    """mirror b if that brings it closer to the end of a, and turn it to the same heading"""
    best=None
    for q in(b,mirror(T,b)):
        q=turn(q,heading(a,i)-heading(q,j)); e=sum(np.linalg.norm(a['W'][k][i]-q['W'][k][j]) for k in('thigh_l','thigh_r','calf_l','calf_r','spine_03','upperarm_l','upperarm_r'))
        if best is None or e<best[0]: best=(e,q)
    return best[1]
def react(T,c,kind,at=2,gain=1.):
    """HAND MADE : an impact added on top of a captured stance.  x = his left, blows travel towards +y"""
    F=len(c['loc']); t=np.arange(F)-at; env=lambda d,rise=2.5,fall=8.:np.where(t<d,0,np.where(t<d+rise,np.sin(np.clip((t-d)/rise,0,1)*np.pi/2),np.exp(-np.maximum(t-d-rise-2,0)/fall)*np.cos(np.clip((t-d-rise-2)/fall,0,3.6)*.55)))
    #        pelvis(x,y,z rot)  chest          head            arms(l) arms(r)   move
    K=dict(front=((-4,0,0),(-15,0,3),(-34,0,4),(-6,6,0),(-6,-6,0),(0,.07,-.015)),left=((0,3,8),(-6,8,24),(-10,20,48),(0,8,8),(6,-4,14),(.05,.05,-.02)),right=((0,-3,-8),(-6,-8,-24),(-10,-20,-48),(6,4,-14),(0,-8,-8),(-.05,.05,-.02)),body=((9,0,0),(30,0,0),(24,0,0),(20,0,-16),(20,0,16),(0,.07,-.085)))[kind]
    E=lambda v,e:Ro.from_euler('xyz',np.outer(e,np.array(v)*gain),degrees=True).as_matrix(); P=E(K[0],env(0)); C3=E(K[1],env(.5)); H=E(K[2],env(0,2.)) if kind!='body' else E(K[2],env(2.)); W=c['W']; hf=lambda f,e:E(np.array(K[1])*f,e)
    W['pelvis']=P@W['pelvis']
    for b,f in(('spine_01',.35),('spine_02',.7)): W[b]=hf(f,env(.3))@W[b]
    W['spine_03']=C3@W['spine_03']
    for b,f in(('neck_01',.45),('neck_02',.75),('head',1.)): m=np.stack([lerpR(x,y,f) for x,y in zip(C3,H)]); W[b]=m@W[b]
    for d,k in(('_l',3),('_r',4)):
        A=C3@E(K[k],env(1.,3.,9.)); W['clavicle'+d]=C3@W['clavicle'+d]
        for b in('upperarm','lowerarm','hand'): W[b+d]=A@W[b+d]
    c['loc']=c['loc']+env(.3,3.)[:,None]*np.array(K[5])*gain; return feet(T,c)
def loop(c,x=8,lo=20,travel=None):
    """best cycle inside the clip, closed with a crossfade; travel is kept as linear root motion"""
    F=len(c['loc']); K=['pelvis','spine_03','upperarm_l','upperarm_r','lowerarm_l','lowerarm_r','thigh_l','thigh_r','calf_l','calf_r']; V=np.concatenate([c['W'][k].reshape(F,-1) for k in K]+[c['loc'][:,2:]*8],1); dV=np.gradient(V,axis=0)*3; best=(9e9,)
    for a in range(x,F-lo-1):
        for b in range(a+lo,F):
            t=np.linalg.norm(c['loc'][b,:2]-c['loc'][a,:2]); pen=t*12 if travel==0 else 9*max(travel-t,0) if travel else 0; best=min(best,(np.linalg.norm(V[a]-V[b])+np.linalg.norm(dV[a]-dV[b])+pen,a,b))
    _,a,b=best
    if travel==0: c=cut(c,0,None); d=(c['loc'][b,:2]-c['loc'][a,:2])/(b-a); c['loc'][:,:2]-=(np.arange(F)-a)[:,None]*d
    o=cut(c,a,b); tr=c['loc'][b,:2]-c['loc'][a,:2]; w=np.linspace(0,1,x+1)[1:]; w=w*w*(3-2*w); L=b-a # the last x frames fade into the frames before a
    for k in o['W']: 
        for i in range(x): o['W'][k][L-x+i]=lerpR(o['W'][k][L-x+i],c['W'][k][a-x+i],w[i])
    pre=c['loc'][a-x:a].copy(); pre[:,:2]+=tr; o['loc'][L-x:]=o['loc'][L-x:]*(1-w[:,None])+pre*w[:,None]; o['root']=o['loc'][:1,:2]+tr[None]*(np.arange(L)/L)[:,None]; end=cut(o,0,1); end['loc'][:,:2]+=tr; end['root']=end['root']+tr
    z=dict(W={k:np.concatenate([o['W'][k],end['W'][k]]) for k in o['W']},loc=np.concatenate([o['loc'],end['loc']]),root=np.concatenate([o['root'],end['root']]),fist=np.r_[o['fist'],end['fist']],con={d:np.r_[o['con'][d],end['con'][d]] for d in o['con']}); z['loop']=True; return z
def active(S,G,P,pre=5,post=9):
    """trim the waiting at both ends of a strike"""
    n=S.n; h=P[:,n['Hips']]; v=np.max([np.linalg.norm(np.gradient(gf(P[:,n[e]],1,axis=0),axis=0),axis=1)*FPS for e in HI],0); k=np.flatnonzero(v>max(.7,.16*v.max())); return max(k[0]-pre,0),min(k[-1]+post,len(P))
def sash(T,Ms,loop=False):
    """damped verlet cloth chains for the four ribbons"""
    r=T.rest; out=[{} for _ in Ms]; sub=6; dt=1/FPS/sub; ch='abcd'; rp={c:np.array([r[f'sash_{c}_{k+1:02d}'][:3,3] for k in range(5)]+[(r[f'sash_{c}_05']@[0,np.linalg.norm(T.R.data.bones[f'sash_{c}_05'].vector),0,1])[:3]]) for c in ch}; ip=np.linalg.inv(r['pelvis'])
    A=[m['pelvis']@ip for m in Ms]; tr=A[-1][:3,3]-A[0][:3,3] if loop else np.zeros(3); tr[2]=0; NL=len(Ms)-1
    def at(i):
        if not loop: return A[min(max(i,0),NL)]
        m=A[i%NL].copy(); m[:3,3]+=tr*(i//NL); return m
    tf=lambda M,p:p@M[:3,:3].T+M[:3,3]; warm=NL*max(2,int(np.ceil(90/NL))) if loop else FPS
    for c in ch:
        L=np.linalg.norm(np.diff(rp[c],axis=0),axis=1); p=tf(at(-warm-1),rp[c]); q=p.copy(); sf=np.linspace(1,.12,6)
        for it in range(-warm,len(Ms)):
            A1,A0=at(it),at(it-1)
            for s_ in range(sub):
                t=(s_+1)/sub; g=tf(A0,rp[c])*(1-t)+tf(A1,rp[c])*t; v=(p-q)*(1-2.6*dt); n_=p+v+np.array([0,0,-5.5])*dt*dt+(g-p)*(sf[:,None]*55)*dt*dt; q=p; p=n_; p[0]=g[0]; p[1]=g[1]*.6+p[1]*.4
                for _ in range(5):
                    for k in range(5): e=p[k+1]-p[k]; l=np.linalg.norm(e); f=e*(1-L[k]/l); p[k+1]-=f if k==0 else f*.5; p[k]+=0 if k==0 else f*.5
                    p[0]=g[0]; p[:,2]=np.maximum(p[:,2],.012)
                bk=A1[:3,:3]@np.array([0,1.,0]); s0=(p-g[0])@bk; lim=np.array([0,.0,.01,.02,.03,.03]); p+=np.outer(np.maximum(lim-s0,0)*.5,bk) # stay behind the hips
            if it>=0:
                for k in range(5): out[it][f'sash_{c}_{k+1:02d}']=p[k:k+2].copy()
        if loop:
            for k in range(5): out[-1][f'sash_{c}_{k+1:02d}']=out[0][f'sash_{c}_{k+1:02d}']+(A[-1][:3,3]-A[0][:3,3])
    return out
def bake(T,name,c,credit,face=None):
    R=T.R; F=len(c['loc']); Ms=[T.fk({b:w[i] for b,w in c['W'].items()},c['loc'][i],c['root'][i],c['fist'][i]) for i in range(F)]; sh=c.get('sash') or sash(T,Ms,c.get('loop',False)); Q={b:np.zeros((F,4)) for b in T.ps.order}; Lc={b:np.zeros((F,3)) for b in('root','pelvis')}
    for i,M in enumerate(Ms):
        for b in T.ps.order:
            if b in sh[i]: p=T.ps.par[b]; base=M[p]@np.linalg.inv(T.rest[p])@T.rest[b]; e=sh[i][b]; D=base.copy(); D[:3,:3]=T.ps._f(e[1]-e[0],base[:3,2]); M[b]=D
        for b,X in T.basis(M).items():
            q=np.array(Matrix(X[:3,:3].tolist()).to_quaternion()); Q[b][i]=q if i==0 or q@Q[b][i-1]>=0 else -q
            if b in Lc: Lc[b][i]=X[:3,3]
    a=bpy.data.actions.new(name); a.use_fake_user=True; a['source']=credit; ad=R.animation_data or R.animation_data_create(); ad.action=a; R.pose.bones['root'].keyframe_insert('location',frame=1); sl=ad.action_slot; bag=a.layers[0].strips[0].channelbag(sl)
    for f in list(bag.fcurves): bag.fcurves.remove(f)
    x=np.arange(1,F+1,dtype=float)
    def cv(path,i,v,grp):
        f=bag.fcurves.new(path,index=i); 
        if np.ptp(v)<1e-6: f.keyframe_points.insert(1,float(v[0])); return
        f.keyframe_points.add(F); f.keyframe_points.foreach_set('co',np.stack([x,v],1).ravel()); f.keyframe_points.foreach_set('interpolation',np.ones(F,'i')); f.update()
    for b in T.ps.order:
        for k in range(4): cv(f'pose.bones["{b}"].rotation_quaternion',k,Q[b][:,k],b)
        if b in Lc:
            for k in range(3): cv(f'pose.bones["{b}"].location',k,Lc[b][:,k],b)
    a.use_frame_range=True; a.frame_start=1; a.frame_end=F; a.use_cyclic=bool(c.get('loop'))
    # ---- numbers a reviewer can check
    lo=np.array([[T.ps.low(d) if not setattr(T.ps,'M',M) else 0 for d in('_l','_r')] for M in Ms]); sl_=[]
    for j,d in enumerate(('_l','_r')):
        k=c['con'][d][:F]; b=np.array([M['ball'+d][:2,3] for M in Ms]); v=np.linalg.norm(np.diff(b,axis=0),axis=1); kk=k[1:]&k[:-1]; sl_+=list(v[kk]*100)
    bl=np.array([[body_low(T,m),body_low(T,m,True)] for m in Ms]).min(0)*1000
    up=np.array([[M['foot'+d][2,3] for d in('_l','_r')] for M in Ms])
    pop=('',0,0)
    for b in T.ps.order: # sudden jumps : change of angular velocity between neighbouring frames, sash excluded
        if b.startswith(('sash','CTRL','MCH')) or F<4: continue
        q=Ro.from_quat(Q[b][:,[1,2,3,0]]); w=(q[:-1].inv()*q[1:]).as_rotvec(); j=np.linalg.norm(np.diff(w,axis=0),axis=1); i=int(j.argmax())
        if j[i]>pop[1]: pop=(b,j[i],i+2)
    return dict(clip=name,sharpest=[pop[0],round(float(np.degrees(pop[1])),1),pop[2]],frames=F,seconds=round((F-1)/FPS,2),loop=bool(c.get('loop')),source=credit,lowest_body_mm=round(bl[0],1),lowest_arm_mm=round(bl[1],1),lowest_sole_mm=round(lo.min()*1000,1),planted_sole_gap_mm=round(float(np.nanmax(np.where(np.stack([c['con'][d][:F] for d in('_l','_r')],1),np.abs(lo),np.nan)) if any(c['con'][d][:F].any() for d in('_l','_r')) else 0)*1000,1),foot_slide_mean_cm_per_frame=round(float(np.mean(sl_)) if sl_ else 0,2),highest_ankle_m=round(float(up.max()),2),travel_m=[round(float(v),2) for v in c['root'][-1]-c['root'][0]])
# name, source clip, mode (hit = trim the waiting, loop, all), fist, mirrored?   Lead = front (left) side, Rear = back (right) side : every fight clip starts left foot forward
CLIPS=[('MA_Idle_Bounce','E8_Bounce','loop',1.,1),('MA_Move_Advance','E3_Advance','loop',1.,1),('MA_Move_Retreat','E5_Retreat','loop',1.,1),('MA_Move_QuickAdvance','E4_QuickAdvance','loop',1.,1),('MA_Move_QuickRetreat','E6_QuickRetreat','loop',1.,1),('MA_Move_DashAdvance','E7_SuperFastAdvance','hit',1.,1),('MA_Move_SideStep_R','E9_SideStepLeft','hit',1.,1),('MA_Move_SideStep_L','E10_SideStepRight','hit',1.,1),('MA_Move_SwitchStance','D15_SwitchStance','hit',1.,1),
 ('MA_Punch_Jab_Lead','E1_JabLeft','hit',1.,0),('MA_Punch_Cross_Rear','E4_CrossRight','hit',1.,0),('MA_Punch_Hook_Lead','E6_HookRight','hit',1.,1),('MA_Punch_Hook_Rear','E5_HookLeft','hit',1.,1),('MA_Punch_Uppercut_Lead','E8_UppercutRight','hit',1.,1),('MA_Punch_Uppercut_Rear','E7_UppercutLeft','hit',1.,1),('MA_Punch_Backfist_Lead','E11_BackfistLeft','hit',1.,0),('MA_Punch_BodyJab_Lead','E16_BodyJabLeft','hit',1.,0),('MA_Punch_BodyCross_Rear','E14_BodyCrossRight','hit',1.,0),('MA_Punch_BodyHook_Lead','E10_BodyHookRight','hit',1.,1),('MA_Punch_BodyHook_Rear','E9_BodyHookLeft','hit',1.,1),
 ('MA_Kick_Front_Lead','G2_FrontKick','hit',1.,1),('MA_Kick_Push_Lead','G17_PushKickLeft','hit',1.,0),('MA_Kick_Side_Lead','G1_SidekickLeadingLeft','hit',1.,0),('MA_Kick_Roundhouse_Lead','G10_RoundhouseLeadingLeft','hit',1.,0),('MA_Kick_Roundhouse_Rear','G9_RoundhouseRightT2','hit',1.,0),('MA_Kick_BodyRoundhouse_Rear','G15_RoundhouseBodyRight','hit',1.,0),('MA_Kick_Double_Lead','G16_DoubleKick','hit',1.,1),('MA_Kick_Axe_Lead','G6_AxeKick','hit',1.,1),('MA_Kick_Crescent_Rear','G13_CrescentRight','hit',1.,0),('MA_Kick_Back','G5_BackKick','hit',1.,1),('MA_Kick_SpinningBack_Rear','G4_SpinningBackKick','hit',1.,1),('MA_Kick_SpinCrescent_Rear','G20_ReverseSpinCrescentRight','hit',1.,0),('MA_Kick_Capoeira','G7_Capoeira','hit',.15,1),
 ('MA_Block_High_Lead','E13_BlockRightHigh','hit',1.,1),('MA_Block_High_Rear','E11_BlockLeftHigh','hit',1.,1),('MA_Block_Mid_Lead','E16_BlockRightMiddle','hit',1.,1),('MA_Block_Mid_Rear','E15_BlockLeftMiddle','hit',1.,1),('MA_Block_Low_Lead','E14_BlockRightLow','hit',1.,1),('MA_Block_Low_Rear','E12_BlockLeftLow','hit',1.,1),('MA_Block_Center_High','E17_BlockMiddleHigh','hit',1.,1),('MA_Block_Center_Low','E18_BlockMiddleLow','hit',1.,1),
 ('MA_Evade_Dodge_R','E19_DodgeLeft','hit',1.,1),('MA_Evade_Dodge_L','E20_DodgeRight','hit',1.,1),('MA_Evade_Duck_R','E21_DuckLeft','hit',1.,1),('MA_Evade_Duck_L','E22_DuckRight','hit',1.,1),
 ('MA_Ground_CrouchToLie','A8_CrouchToLie','all',.12,0),('MA_Ground_LieToCrouch','A10_LieToCrouch','all',.12,0),('MA_Ground_CrouchToReady','D13_CrouchToReady','hit',.9,1),
 ('MA_Stance_StandToReady','D1_StandToReady','hit',.9,1),('MA_Stance_ReadyToRelax','D4_ReadyToRelax','hit',.6,1),('MA_Emote_BowToReady','D8_BowToReady','hit',.8,1),('MA_Emote_Taunt','D11_ReadyToTaunt1ToReady','hit',.9,1),('MA_Emote_Victory','D9_Victory1','hit',.8,1),
 ('MA_Form_1','Form_1','all',.85,0),('MA_Form_Extended1','Extended_1','all',.85,0),('MA_Form_Extended2','Extended_2','all',.85,0)]
REACT={'MA_React_Hit_Head_Front':('front',1.25),'MA_React_Hit_Head_FromR':('left',1.2),'MA_React_Hit_Head_FromL':('right',1.2),'MA_React_Hit_Body':('body',1.15)}
GROUND=('MA_React_Stagger_Back','MA_React_Knockdown','MA_Ground_Lie','MA_Ground_GetUp')
HAND='hand-made impact over '
COMBOS={'MA_Combo_Light':['MA_Punch_Jab_Lead','MA_Punch_Cross_Rear','MA_Punch_Hook_Lead'],'MA_Combo_Heavy':['MA_Punch_Jab_Lead','MA_Punch_Cross_Rear','MA_Kick_BodyRoundhouse_Rear'],'MA_Combo_BlockCounter':['MA_Block_High_Lead','MA_Punch_Uppercut_Rear','MA_Kick_SpinningBack_Rear']}
FLIP=np.diag([-1.,1,1])
def mirror(T,c):
    o=dict(c); sw=lambda b:b[:-1]+{'l':'r','r':'l'}[b[-1]] if b[-2:] in('_l','_r') else b; o['W']={b:FLIP@(c['W'][sw(b)]@T.rest[sw(b)][:3,:3].T)@FLIP@T.rest[b][:3,:3] for b in c['W']}
    o['loc']=c['loc']*[-1,1,1]; o['root']=c['root']*[-1,1]; o['con']={'_l':c['con']['_r'],'_r':c['con']['_l']}; return o
def hit_frame(T,c):
    """frame of greatest reach of the striking / blocking limb, measured from the hips"""
    Ms=[T.fk({b:w[i] for b,w in c['W'].items()},c['loc'][i],c['root'][i],1.) for i in range(len(c['loc']))]; r={}
    for b in('hand_l','hand_r','foot_l','foot_r'): p=np.array([m[b][:3,3]-m['pelvis'][:3,3] for m in Ms]); d=np.linalg.norm(p-p[0],axis=1); r[b]=(d.max()*(1. if b[0]=='h' else 1.3 if d.max()>.75 else 0),int(d.argmax()))
    b=max(r,key=lambda k:r[k][0]); return b,r[b][1]
STRIKE=('MA_Punch','MA_Kick','MA_Block')
def limb_of(name):
    if name.startswith('MA_Kick'): return {'Lead':'foot_l','Rear':'foot_r'}.get(name.split('_')[-1])
    if name.startswith(('MA_Punch','MA_Block')): return {'Lead':'hand_l','Rear':'hand_r'}.get(name.split('_')[-1])
def hit(T,name,c):
    want=limb_of(name); b,f=hit_frame(T,c)
    if want and want!=b:
        p=[]; 
        for i in range(len(c['loc'])): m=T.fk({k:w[i] for k,w in c['W'].items()},c['loc'][i],c['root'][i],1.); p.append(m[want][:3,3]-m['pelvis'][:3,3])
        p=np.array(p); b=want; f=int(np.linalg.norm(p-p[0],axis=1).argmax())
    if name.startswith('MA_Block') and 'Low' in name: f=int(np.argmin([m[b][2,3] for m in ms(T,c)])) # low blocks meet the blow at their lowest point, not in the wind-up
    return b,f
def raw(S,T,src,mi=0,fist=1.): G,P=S.clip(src); c=retarget(S,T,G,P,fist); return mirror(T,c) if mi else c
def lying(S,T):
    c=raw(S,T,'A8_CrouchToLie',0,.12); return floor(T,c)
def ground(S,T,name):
    if name=='MA_React_Stagger_Back':
        c=raw(S,T,'E6_QuickRetreat',1); z=c['loc'][:,1]; v=np.gradient(z)*FPS; k=int(np.flatnonzero(v>.35)[0]); c=react(T,cut(c,max(k-4,0),k+44),'front',2,.9); return shift(c,-c['root'][0]),HAND+'E6_QuickRetreat (mirrored)'
    if name=='MA_React_Knockdown':
        a=raw(S,T,'D14_ReadyToCrouch',1,.9); z=a['loc'][:,2]; k=int(np.flatnonzero(z<z[0]-.05)[0]); e=int(np.flatnonzero(z<z.min()+.02)[0]); a=cut(a,max(k-9,0),e+1); a=retime(a,int(len(a['loc'])*.62)); b=lying(S,T); z=b['loc'][:,2]; f=int(np.flatnonzero(z<z.min()+.015)[0]); st=int(np.flatnonzero(z[:f]>z[0]-.03)[-1]); b=cut(b,st-3,f+16); m=f-st+3; b=retime(b,np.r_[np.linspace(0,m,int(m*.6)),np.arange(m+1,len(b['loc']))]); b=like(T,a,b); o=join(T,a,b,8,'_l'); o=react(T,o,'front',2,1.15); o['fist']=o['fist']*np.linspace(1,.12,len(o['fist'])); return shift(floor(T,o),-o['root'][0]),HAND+'D14_ReadyToCrouch (mirrored) + A8_CrouchToLie'
    k,_=ground(S,T,'MA_React_Knockdown')
    if name=='MA_Ground_Lie':
        n=61; c=cut(k,len(k['loc'])-1,None); c=dict(W={b:np.repeat(v,n,0) for b,v in c['W'].items()},loc=np.repeat(c['loc'],n,0),root=np.repeat(c['root'],n,0),fist=np.repeat(c['fist'],n),con={d:np.repeat(v,n) for d,v in c['con'].items()},loop=True); w=np.sin(np.linspace(0,2*np.pi,n)-np.pi/2)*.5+.5; B=Ro.from_euler('x',np.outer(w,[1.4]),degrees=True).as_matrix()
        ax=c['W']['spine_03'][0][:,0]; B=Ro.from_rotvec(np.outer(w*np.radians(1.6),ax)).as_matrix()
        for b in('spine_03','neck_01'): c['W'][b]=B@c['W'][b]
        return shift(c,-c['root'][0]),'last pose of MA_React_Knockdown, breathing hand-made'
    a=cut(k,len(k['loc'])-8,None); a['fist'][:]=.12; b=floor(T,raw(S,T,'A10_LieToCrouch',0,.12)); z=b['loc'][:,2]; st=int(np.flatnonzero(z>z[:10].mean()+.03)[0]); e=int(np.flatnonzero(z>z[-10:].mean()-.02)[0]); b=retime(cut(b,max(st-6,0),e+3),int((e+3-max(st-6,0))*.85)); b=like(T,a,b); o=join(T,a,b,7,'_l'); d=raw(S,T,'D13_CrouchToReady',1,1.); z=d['loc'][:,2]; st=int(np.flatnonzero(z>z[0]+.03)[0]); f=int(np.flatnonzero(z>z[-10:].mean()-.02)[0]); d=retime(cut(d,max(st-6,0),min(f+22,len(z))),int((min(f+22,len(z))-max(st-6,0))*.8)); d=like(T,o,d); o=join(T,o,d,8,'_l'); return shift(floor(T,feet(T,o)),-o['root'][0]),'A10_LieToCrouch + D13_CrouchToReady, sped up'
def make(S,T,name):
    if name in GROUND: return ground(S,T,name)
    if name in REACT: c,q=make(S,T,'MA_Idle_Bounce'); c=retime(c,np.arange(30)); c['root'][:]=0; return react(T,c,*REACT[name][:1],2,REACT[name][1]),HAND+q
    if name in COMBOS:
        parts=[]; src=[]; L=COMBOS[name]; hits=[]; o=None
        for i,k in enumerate(L):
            c,q=make(S,T,k); src.append(q); _,h=c['hit']; a=0 if i==0 else max(h-(19 if 'Spin' in k else 11),0); b=len(c['loc']) if i==len(L)-1 else min(h+9,len(c['loc'])); x=6; d=cut(c,a,b)
            if o is None: o=d; hits.append(h)
            else: n0=len(o['loc'])-x; o=join(T,o,d,x,'_l' if c['hit'][0]!='foot_l' else '_r'); hits.append(n0+h-a)
        o['hits']=[(None,h+1) for h in hits]; floor(T,feet(T,o)); return shift(o,-o['root'][0]),' + '.join(src)
    _,src,mode,fist,mi=next(c for c in CLIPS if c[0]==name); G,P=S.clip(src); a,b=(0,len(P)) if mode!='hit' else active(S,G,P); c=retarget(S,T,G,P,fist); c=loop(c,lo=45 if 'Idle' in name else 20,travel=0 if 'Idle' in name else .4) if mode=='loop' else cut(c,a,b); c=mirror(T,c) if mi else c; c=shift(c,-c['root'][0])
    c=feet_loop(T,c) if c.get('loop') else floor(T,c)
    if 'Dash' in name: c=cut(c,0,100)
    if name.startswith(STRIKE): c['hit']=hit(T,name,c); c['hits']=[(c['hit'][0],c['hit'][1]+1)]
    return c,src+(' (mirrored)' if mi else '')
def job(n): c,q=make(*JOB,n); c['sash']=sash(JOB[1],ms(JOB[1],c),c.get('loop',False)); return c,q
def main():
    global JOB
    OUT=os.path.abspath(sys.argv[1]); bpy.ops.wm.open_mainfile(filepath=OUT+'/blend/Marcus_RedDragon.blend'); s=bpy.context.scene; s.render.fps=FPS; R=bpy.data.objects['RIG_Marcus']; ad=R.animation_data; ad.action=None
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    for a in list(bpy.data.actions):
        if not a.name.startswith('Loong'): bpy.data.actions.remove(a)
    s.timeline_markers.clear(); S=Src(sys.argv[2]); T=Target(R); rep=[]; A='/animations'; os.makedirs(OUT+A+'/fbx',exist_ok=True)
    import multiprocessing as mp; JOB=(S,T); L=[c[0] for c in CLIPS]+list(COMBOS)+list(REACT)+list(GROUND)
    with mp.get_context('fork').Pool(4) as pool: R_=pool.map(job,L,1)
    for n,(c,src) in zip(L,R_):
        q=bake(T,n,c,src); q['hit_frames']=[h for _,h in c.get('hits',[])]; q['limb']=c['hit'][0] if 'hit' in c else None; a=bpy.data.actions[n]
        for h in q['hit_frames']: a.pose_markers.new('HIT').frame=h
        rep.append(q); print('REP',json.dumps(q),flush=True)
    json.dump(dict(credit='Motion: Open Motion Project by ACCAD / The Ohio State University, CC BY 3.0. Retargeted, trimmed, mirrored and blended.',fps=FPS,clips=rep),open(OUT+A+'/clips.json','w'),indent=1)
    s.frame_start=1; s.frame_end=60; ad.action=bpy.data.actions['MA_Idle_Bounce']; s.frame_set(1); bpy.context.preferences.filepaths.save_version=0; bpy.ops.wm.save_as_mainfile(filepath=OUT+'/blend/Marcus_MartialArts.blend',compress=True)
if __name__=='__main__': main()
