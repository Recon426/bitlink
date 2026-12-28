"""fight staging : clips are lined up on their hit frames, attackers are placed so that blows land, grabs and contacts are solved with IK"""
import sys,os,math,pickle,numpy as np; sys.path.insert(0,'src')
import retarget as r
from retarget import cut,lerpR,shift,join,feet,floor,turn,retime,like,react,ms,mirror,ik,fr,N,Ro,gf
C,T=pickle.load(open('out/clips.pkl','rb'))
if not getattr(T.ps,'_so',None):
    import bpy; bpy.ops.wm.open_mainfile(filepath='../blend/Marcus_RedDragon.blend'); T.ps.soles()
    pickle.dump((C,T),open('out/clips.pkl','wb'))
P=lambda n:'MA_'+n
def seg(n,at=0,ref=None,sp=1.,s=None,h=0,m=0,pp=0,like=0,x=5): return dict(n=P(n),at=at,ref=ref,sp=sp,s=s,h=h,m=m,pp=pp,like=like,x=x)
def local(q,f):
    c=C[q['n']]; F=len(c['loc']); ref=int(c['loc'][:,2].argmin()) if q['ref']=='low' else q['ref'] if q['ref'] is not None else c['hit'][1] if 'hit' in c else 0; t=ref+(f-q['at'])*q['sp']
    if q['pp']: t=ref-np.abs(f-q['at'])*q['sp']
    return (t%(F-1) if c.get('loop') and F>30 else np.clip(t,0,F-1)),ref,F
def take(q,a,b):
    t,_,F=local(q,np.arange(a,b)); c=C[q['n']]; c=dict(c); c.pop('loop',None); c=mirror(T,c) if q['m'] else c; c=retime(c,t); c['root'][:]=0
    if C[q['n']].get('loop'): c['loc'][:,:2]=C[q['n']]['loc'][:1,:2] if 'Idle' in q['n'] else c['loc'][:,:2]
    return turn(c,math.radians(q['h'])) if q['h'] else c
def fillers(S,n):
    o=[]
    for k,q in enumerate(S):
        q=dict(q); _,ref,F=local(q,np.array([0])); st=q['at']-ref/q['sp']
        if q['pp']: st=q['at']-ref/q['sp']; en=q['at']+ref/q['sp']
        else: en=q['at']+(F-1-ref)/q['sp']
        if C[q['n']].get('loop'): st,en=0,1e9
        if q['s'] is None: q['s']=0 if k==0 else max(int(round(st)),0,o[-1]['at']+3)
        prev=o[-1] if o else None
        gap=st-(prev['en'] if prev else 0)
        if k==0 and st>7 and 'Ground' not in q['n']: o.append(dict(seg('Idle_Bounce',0,ref=(k*7)%40),s=0,en=st)); q['s']=int(st)
        elif prev and st>prev['en']+9 and 'Ground' not in q['n'] and 'Knock' not in prev['n']: o.append(dict(seg('Idle_Bounce',0),s=int(prev['en']-3),en=st)); q['s']=int(st)
        q['en']=en; o.append(q)
    if o[-1]['en']<n-9 and not any(w in o[-1]['n'] for w in('Ground','Knock','Relax','Lie')): o.append(dict(seg('Idle_Bounce',0),s=int(o[-1]['en']-4),en=1e9))
    return o
def track(S,n):
    S=fillers(S,n); c=None
    for k,q in enumerate(S):
        s=q['s'] if k else 0; e=S[k+1]['s'] if k+1<len(S) else n; x=q['x']
        if k and s-x<0: x=max(2,s)
        a=s-x if k else 0; e=min(max(e,s+3),n)
        if e-a<x+2 and k: a=max(0,e-x-3)
        d=take(q,a,e)
        if c is None: c=d; continue
        c=cut(c,0,min(len(c['loc']),e)); have=len(c['loc']); x=have-a; 
        if x<2: raise SystemExit(f'short join {q}')
        lb=C[q['n']].get('hit',('',0))[0]; pv='_r' if (lb=='foot_l')!=bool(q['m']) else '_l'
        if q['like']: d=like(T,c,d,-min(4,x),min(3,len(d['loc'])-1))
        st=c.get('steps',[]); c=join(T,c,d,x,pv)
    c=cut(c,0,n); return c
def trap(n,a,b,r=4): f=np.arange(n); k=np.clip(np.minimum((f-a+r)/r,(b+r-f)/r),0,1); return k*k*(3-2*k)
def fold(c,e,a,tw=0,back=.18,down=.10):
    W=c['W']; E=lambda k:Ro.from_euler('xyz',np.stack([e*a*k,0*e,e*tw*k],1),degrees=True).as_matrix()
    for b,k in(('pelvis',.40),('spine_01',.62),('spine_02',.82),('spine_03',1.),('neck_01',.95),('neck_02',.85),('head',.65)): W[b]=E(k)@W[b]
    for d in('_l','_r'):
        for b in('clavicle','upperarm','lowerarm','hand'): W[b+d]=E(1. if b!='hand' else 1.)@W[b+d]
    c['loc']=c['loc']+(e*abs(a)/60)[:,None]*np.array([0,back*np.sign(a),-down]); return c
def limb_ik(c,M,limb,tg,env,hint=None):
    """move wrist / ankle of `limb` towards tg (n,3) with weight env (n)"""
    d=limb[-2:]; k='arm' if limb[0]=='h' else 'leg'; u,l,e=('upperarm','lowerarm','hand') if k=='arm' else ('thigh','calf','foot'); W=c['W']; g=T.sg[k+d]
    for i in np.flatnonzero(env>1e-3):
        h=M[i][u+d][:3,3]; p=M[i][e+d][:3,3]; t=p+(tg[i]-p)*env[i]; kn0=M[i][l+d][:3,3]
        if hint is not None: kn0=kn0+hint*env[i]
        kn,an=ik(h,t,T.L[k,0,d],T.L[k,1,d],kn0); a,b=N(kn-h),N(an-kn); x=np.cross(a,b); o=M[i][l+d][:3,:3].copy(); x=N(x) if np.linalg.norm(x)>.05 else W[u+d][i][:,0]*g; W[u+d][i]=fr(a,x*g); new=fr(b,x*g); rel=o.T@W[e+d][i]; W[l+d][i]=new
        if k=='arm': W[e+d][i]=new@rel
def pt(M,b,o=(0,0,0)): return np.array([m[b][:3,3]+m[b][:3,:3]@np.array(o) for m in M])
TARGET={'head':('head',(0,.09,.02),.105),'jaw':('head',(0,.03,.03),.10),'chest':('spine_03',(0,.05,0),.135),'body':('spine_01',(0,.05,0),.13),'face':('head',(0,.07,.02),.10),'thigh':('thigh_l',(0,.2,0),.09),'foot':('foot_l',(0,0,0),.05),'guard':('lowerarm_l',(0,.18,0),.05),'guard_r':('lowerarm_r',(0,.18,0),.05)}
TIP={'h':('hand',(0,.095,0)),'f':('foot',(0,.10,.0))}
def stage(sh):
    n=sh['n']; X={}; log=[]; hd={}
    for k in 'MAB':
        if k not in sh: continue
        q=sh[k]; c=track(q['s'],n)
        for o in q.get('fx',[]):
            if o[0]=='react': c=react(T,c,o[1],o[2],o[3])
            elif o[0]=='fold': c=fold(c,trap(n,o[1],o[2],o[4] if len(o)>4 else 5),o[3],*(o[5:6]))
            elif o[0]=='low': c['loc'][:,2]-=trap(n,o[1],o[2],6)*o[3]
            elif o[0]=='spin': e=np.clip((np.arange(n)-o[1])/(o[2]-o[1]),0,1); e=e*e*(3-2*e); Z=Ro.from_euler('xyz',np.stack([0*e,0*e,e*o[3]],1),degrees=True).as_matrix(); p=c['loc'].copy(); c['W']={b:Z@w for b,w in c['W'].items()}; c['con']={d:v&((np.arange(n)<o[1])|(np.arange(n)>o[2])) for d,v in c['con'].items()}
            elif o[0]=='breath': e=np.sin(np.arange(n)*2*np.pi/o[1]); [c['W'].__setitem__(b,Ro.from_euler('xyz',np.stack([-e*o[2]*g_,0*e,0*e],1),degrees=True).as_matrix()@c['W'][b]) for b,g_ in(('spine_02',.5),('spine_03',1.),('neck_01',.4))]; c['loc'][:,2]+=e*.003
            elif o[0]=='gaze': # upright head aimed relative to the heading : (frame, pitch down, yaw)
                kf=np.array(o[1],float); V=np.stack([gf(np.interp(np.arange(n),kf[:,0],kf[:,i]),3,mode='nearest') for i in(1,2)],1); Q_=Ro.from_euler('xz',V,degrees=True).as_matrix()
                for b,g_ in(('neck_01',.25),('neck_02',.6),('head',1.)):
                    for i in range(n): c['W'][b][i]=lerpR(c['W'][b][i],Q_[i]@T.rest[b][:3,:3],g_)
            elif o[0]=='look':
                kf=np.array(o[1],float); V=np.stack([gf(np.interp(np.arange(n),kf[:,0],kf[:,i]),3,mode='nearest') for i in(1,2)],1)
                D_=c['W']['head']@T.rest['head'][:3,:3].T; f_=D_@np.array([0,-1.,0]); yw=gf(np.unwrap(np.arctan2(f_[:,0],-f_[:,1])),2,mode='nearest'); Zy=Ro.from_euler('z',yw[:,None]).as_matrix().reshape(-1,3,3)
                for b,g_ in(('neck_01',.3),('neck_02',.6),('head',1.)): Q_=Ro.from_euler('xz',V*g_,degrees=True).as_matrix(); c['W'][b]=Zy@Q_@Zy.transpose(0,2,1)@c['W'][b]
            elif o[0]=='move': kf=np.array([q_[0] for q_ in o[1]]); v=np.array([q_[1:3] for q_ in o[1]],float); D=np.stack([gf(np.interp(np.arange(n),kf,v[:,i]),2,mode='nearest') for i in(0,1)],1); c['loc'][:,:2]+=D
        c=feet(T,c)
        c=floor(T,c)
        a=math.radians(q.get('h',0)+90); c=turn(c,a); hd[k]=np.array([math.cos(math.radians(q.get('h',0))),math.sin(math.radians(q.get('h',0))),0])
        if q.get('pos') is not None: f=q.get('f',0); shift(c,np.array(q['pos'],float)-c['loc'][f,:2])
        for o in q.get('fx',[]):
            if o[0]=='sweep': # low circling leg, done in world space
                _,f0,f1,d,a0,a1=o; e=np.clip((np.arange(n)-f0)/(f1-f0),0,1); e=e*e*(3-2*e); th=math.radians(q['h'])+np.radians(a0+(a1-a0)*e); c['_sw']=(d,th,trap(n,f0-2,f1+2,5))
        X[k]=c
    # ---- attackers without a position are placed by their first hit
    for att,limb,f,vic,tg,*o in sh.get('hits',[]):
        if sh[att].get('pos') is None and not sh[att].get('_p'):
            b,off,rad=TARGET[tg]; t=pt([ms(T,cut(X[vic],f,f+1))[0]],b,off)[0]-hd[att]*(rad+(o[0] if o else 0)); q=TIP[limb[0]]; p=pt([ms(T,cut(X[att],f,f+1))[0]],q[0]+limb[-2:],q[1])[0]; shift(X[att],(t-p)[:2]); sh[att]['_p']=1
    for k in X:
        q=sh[k]; c=X[k]
        if not q.get('free'):
            z=[(0,2.5-.20,1),(1,1.9-.20,1),(1,-1.9+.20,-1),(0,-2.15,-1)]
            for ax,lim,sg in z:
                v=c['loc'][:,ax]*sg; ov=np.maximum(v-lim*sg,0); 
                if ov.max()>0: log.append(f'{k} wall {ov.max():.2f}'); c['loc'][:,ax]-=sg*ov; feet(T,c)
        if 'air' in q: 
            kf=np.array([a[0] for a in q['air']]); vz=np.array([a[1] for a in q['air']],float); c['loc'][:,2]+=np.interp(np.arange(n),kf,vz)
        if '_sw' in c:
            d,th,env=c.pop('_sw'); M=ms(T,c); R_=.80; tg=np.stack([c['loc'][:,0]+R_*np.cos(th),c['loc'][:,1]+R_*np.sin(th),np.full(n,.11)],1); limb_ik(c,M,'foot'+d,tg,env)
            y=np.stack([-np.sin(th),np.cos(th),0*th],1); 
            for i in np.flatnonzero(env>.01): u=np.array([math.cos(th[i]),math.sin(th[i]),0]); fw=T.ps._f(N(np.array([0,0,1.])*.9+u*.35),-u*0+y[i]*0+np.array(-u)); c['W']['foot'+d][i]=lerpR(c['W']['foot'+d][i],fw,env[i]); c['W']['ball'+d][i]=c['W']['foot'+d][i]@T.rest['foot'+d][:3,:3].T@T.rest['ball'+d][:3,:3]
    MM={k:ms(T,c) for k,c in X.items()}; last={k:-4 for k in X}; moved=set(); cap=sh.get('cap',9)
    for att,limb,f,vic,tg,*o in sorted(sh.get('hits',[]),key=lambda q:q[2]): # footwork between blows : step into range instead of over-reaching
        b,off,rad=TARGET[tg]; t=pt(MM[vic][f:f+1],b,off)[0]; q=TIP[limb[0]]; tip=pt(MM[att][f:f+1],q[0]+limb[-2:],q[1])[0]; hh=(MM[vic][f]['pelvis'][:3,3]-MM[att][f]['pelvis'][:3,3])*[1,1,0]; hh=N(hh); D=((t-hh*(rad+(o[0] if o else 0)))-tip)*[1,1,0]; l=np.linalg.norm(D)
        if l>.08:
            D*=(l-.05)/l; a,z=max(last[att]+2,f-(20 if l>.8 else 14)),f-1; e=np.clip((np.arange(n)-a)/max(z-a,1),0,1) if z>0 else np.ones(n); e=e*e*(3-2*e); X[att]['loc'][:,:2]+=e[:,None]*D[:2]; m=(np.arange(n)>=a)&(np.arange(n)<=z)
            for d in X[att]['con']: X[att]['con'][d]=X[att]['con'][d]&~m
            for i in range(n):
                for b_ in MM[att][i]: MM[att][i][b_]=MM[att][i][b_].copy(); MM[att][i][b_][:2,3]+=e[i]*D[:2]
            moved.add(att); log.append(f'step {att}@{f} {l:.2f}/{z-a}f')
        last[att]=f; last[vic]=max(last[vic],f)
    for k in moved:
        if 'air' not in sh[k]: feet(T,X[k])
        MM[k]=ms(T,X[k])
    for att,limb,f,vic,tg,*o in sh.get('hits',[]):
        b,off,rad=TARGET[tg]; t=pt(MM[vic][f:f+1],b,off)[0]; q=TIP[limb[0]]; tip=pt(MM[att][f:f+1],q[0]+limb[-2:],q[1])[0]; dr=N((t-tip)*[1,1,0]+hd[att]*.3); goal=t-dr*(rad+(o[0] if o else 0)); D=goal-tip; e=np.linalg.norm(D); 
        if e>.45: log.append(f'far {att}->{vic}@{f} {e:.2f}'); D*=.45/e
        w=np.exp(-((np.arange(n)-f)/3.2)**2); w=np.where(np.arange(n)>f,np.exp(-((np.arange(n)-f)/4.5)**2),w); p=pt(MM[att],('hand' if limb[0]=='h' else 'foot')+limb[-2:]); limb_ik(X[att],MM[att],limb,p+D,w); MM[att]=ms(T,X[att]); tip=pt(MM[att][f:f+1],q[0]+limb[-2:],q[1])[0]; log.append(f'hit {att}{limb}->{vic}@{f} gap {np.linalg.norm(goal-tip)*100:.0f}cm (moved {min(e,.45)*100:.0f})')
    for who,limb,vic,b,off,f0,f1,*o in sh.get('holds',[]):
        tg=(np.tile(np.array(off,float),(n,1)) if vic=='W' else pt(MM[vic],b,off)); env=trap(n,f0,f1,5); limb_ik(X[who],MM[who],limb,tg,env,np.array(o[0],float) if o else None); MM[who]=ms(T,X[who]); g=np.linalg.norm(pt(MM[who],limb)-tg,axis=1)[env>.98]; log.append(f'hold {who}{limb} {g.max()*100 if len(g) else -1:.0f}cm')
    for k,c in X.items(): # solver side-switches : blend the whole limb across the jump
        for it in range(3):
            for ch in(('upperarm','lowerarm','hand'),('thigh','calf','foot','ball')):
                for d in('_l','_r'):
                    W0=c['W'][ch[0]+d]; W1=c['W'][ch[1]+d]; an=np.maximum(*[np.degrees(np.arccos(np.clip((np.einsum('nij,nij->n',w[1:],w[:-1])-1)/2,-1,1))) for w in(W0,W1)])
                    for i in np.flatnonzero(an>84):
                        a_,z_=max(i-3,0),min(i+4,n-1)
                        for b in ch:
                            w=c['W'][b+d]; p,q=w[a_].copy(),w[z_].copy()
                            for j in range(a_+1,z_): u=(j-a_)/(z_-a_); w[j]=lerpR(p,q,u*u*(3-2*u))
                        break
        MM[k]=ms(T,c)
        if 'air' not in sh[k]:
            for d in('_l','_r'):
                p=pt(MM[k],'foot'+d); so=T.ps.soles()[d]; r0=np.linalg.inv(T.rest['foot'+d]); rb=np.linalg.inv(T.rest['ball'+d]); lw=np.array([min((m['foot'+d]@r0@so[0].T)[2].min(),(m['ball'+d]@rb@so[1].T)[2].min()) for m in MM[k]]); up=np.maximum(-lw-.004,0)
                if up.max()>.004: limb_ik(c,MM[k],'foot'+d,p+np.stack([0*up,0*up,up],1),(up>.001)*1.); MM[k]=ms(T,c)
    K=list(X); 
    for i in range(len(K)):
        for j in range(i): 
            d=np.min([np.linalg.norm(pt(MM[K[i]],p)-pt(MM[K[j]],q),axis=1).min() for p in('pelvis','spine_03','head') for q in('pelvis','spine_03','head')])
            if d<.20: log.append(f'overlap {K[i]}{K[j]} {d:.2f}')
    lo={k:min(r.body_low(T,m) for m in MM[k]) for k in X}
    for k,v in lo.items():
        if v<-.02 and not sh[k].get('free'): log.append(f'floor {k} {v:.2f}')
    return X,log
