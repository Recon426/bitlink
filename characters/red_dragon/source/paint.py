import sys; sys.path.insert(0,'src')
import numpy as np,cv2,pickle,marcus,folds,headgear,base,geo
from scipy import ndimage as nd
from folds import noise,tri,g
from headgear import sst,hc,EYE
HX=lambda h:np.array([int(h[i:i+2],16) for i in(1,3,5)])/255.
BLACK,DGRAY,CRIM,ACC,GUN,LEA,SKIN,HAIR,IRIS=map(HX,['#0B0B0B','#2A2A2A','#B00010','#FF3B3B','#4B4B4B','#1E1A18','#C6865A','#0A0A0A','#3B2414'])
mix=lambda a,b,t:a+(b-a)*np.asarray(t)[...,None]
class Tex:
    """UV-space raster of a texture set: rest position, normal, tangents, ids per texel"""
    def __init__(s,parts,N,sel=None):
        s.N=N; cov=-np.ones((N,N),int); BC=np.zeros((N,N,3),'f'); T=[];off=0;tv=[];uvs=[];tz=[];tp=[]
        A={k:[] for k in('v','n','rest','disp','loc','bd')}
        for pi,p in enumerate(parts):
            r=p.rest if p.rest is not None else p.v; 
            if len(r)<len(p.v): r=np.vstack([r,p.v[len(r):]])
            d=p.disp if p.disp is not None else np.zeros(len(p.v)); d=np.r_[d,np.zeros(len(p.v)-len(d))]
            for k,x in(('v',p.v),('n',geo.normals(p.v,p.f)),('rest',r),('disp',d[:,None]),('loc',p.loc),('bd',p.bd[:,None])): A[k].append(x)
            for q,u,z in zip(p.f,p.uv,p.zone):
                if sel is not None and z!=sel: continue
                for k in range(1,len(q)-1): tv.append((q[0]+off,q[k]+off,q[k+1]+off));uvs.append((u[0],u[k],u[k+1]));tz.append(z);tp.append(pi)
            off+=len(p.v)
        A={k:np.vstack(x) for k,x in A.items()}; tv=np.array(tv);uvs=np.array(uvs)
        for i,t in enumerate(uvs*N-.5):
            x0,y0=np.maximum(np.floor(t.min(0)-.8).astype(int),0);x1,y1=np.minimum(np.ceil(t.max(0)+.8).astype(int),N-1); X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); a,b,c=t
            den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(den)<1e-9: continue
            w0=((b[1]-c[1])*(X-c[0])+(c[0]-b[0])*(Y-c[1]))/den; w1=((c[1]-a[1])*(X-c[0])+(a[0]-c[0])*(Y-c[1]))/den; w2=1-w0-w1
            inside=(w0>=-1e-4)&(w1>=-1e-4)&(w2>=-1e-4); near=(w0>-.12)&(w1>-.12)&(w2>-.12); sub=cov[y0:y1+1,x0:x1+1]; m=inside|(near&(sub<0)); sub[m]=i; BC[y0:y1+1,x0:x1+1][m]=np.stack([w0,w1,w2],-1)[m]
        s.cov=cov; s.m=cov>=0; ti=cov[s.m]; b=BC[s.m]; s.z=np.array(tz)[ti]; s.p=np.array(tp)[ti]; V=tv[ti]; s.V,s.b=V,b; I=lambda k:(A[k][V]*b[...,None]).sum(1)
        s.pos=I('v');s.rest=I('rest');s.n=I('n');s.n/=np.linalg.norm(s.n,axis=1,keepdims=True);s.disp=I('disp')[:,0];s.loc=I('loc');s.bd=I('bd')[:,0]
        P=A['v'][tv]; e1=P[:,1]-P[:,0];e2=P[:,2]-P[:,0]; d1=uvs[:,1]-uvs[:,0];d2=uvs[:,2]-uvs[:,0]; D=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; D=np.where(np.abs(D)<1e-14,1e-14,D)[:,None]
        s.Tu=((e1*d2[:,1:]-e2*d1[:,1:])/D)[ti]; s.Tv=((e2*d1[:,:1]-e1*d2[:,:1])/D)[ti]
        s.idx=nd.distance_transform_edt(~s.m,return_distances=False,return_indices=True)
    def vattr(s,P,a): return (a[s.V]*s.b).sum(1)
    def grid(s,x,fill=True):
        o=np.zeros((s.N,s.N)+x.shape[1:],'f'); o[s.m]=x; return o[s.idx[0],s.idx[1]] if fill else o
    def blur(s,x,sig):
        """island-aware blur"""
        w=cv2.GaussianBlur(s.m.astype('f'),(0,0),sig); y=cv2.GaussianBlur(s.grid(x,False),(0,0),sig); y=y/np.maximum(w,1e-4)[(...,)+(None,)*(x.ndim-1)]; return y[s.m]
    def nrm(s,h,soft=.6):
        H=cv2.GaussianBlur(s.grid(h),(0,0),soft); gy,gx=np.gradient(H); gx=gx[s.m]*s.N/np.linalg.norm(s.Tu,axis=1).clip(1e-6); gy=gy[s.m]*s.N/np.linalg.norm(s.Tv,axis=1).clip(1e-6)
        gx=np.clip(gx,-2.2,2.2);gy=np.clip(gy,-2.2,2.2); t=np.stack([-gx,-gy,np.ones_like(gx)],1); t/=np.linalg.norm(t,axis=1,keepdims=True)
        U=s.Tu/np.linalg.norm(s.Tu,axis=1,keepdims=True).clip(1e-9);V=s.Tv/np.linalg.norm(s.Tv,axis=1,keepdims=True).clip(1e-9); w=U*t[:,:1]+V*t[:,1:2]+s.n*t[:,2:]; return t,w/np.linalg.norm(w,axis=1,keepdims=True)
    def curv(s,h,sig): return h-s.blur(h,sig)
def kuwahara(im,r=3):
    """painterly smoothing: 4-sector Kuwahara"""
    im=im.astype('f'); k=np.ones((r+1,r+1),'f')/(r+1)**2; L=im@np.array([.3,.59,.11],'f'); best=None
    for ay in(0,r):
        for ax in(0,r):
            m=cv2.filter2D(im,-1,k,anchor=(ax,ay)); ml=cv2.filter2D(L,-1,k,anchor=(ax,ay)); v=cv2.filter2D(L*L,-1,k,anchor=(ax,ay))-ml*ml
            if best is None: best=v.copy();o=m.copy()
            else: q=v<best; best[q]=v[q]; o[q]=m[q]
    return o
def seg(p,pts,rad=None):
    """2D distance to polyline"""
    d=np.full(len(p),9.); 
    for a,b in zip(pts[:-1],pts[1:]):
        a=np.array(a);b=np.array(b); e=b-a; t=np.clip(((p-a)@e)/(e@e),0,1); d=np.minimum(d,np.linalg.norm(p-a-t[:,None]*e,axis=1))
    return d
def remap(im,x,y,mode=cv2.INTER_LINEAR):
    n=len(x); k=-(-n//30000)*30000; X=np.zeros(k,'f');Y=X.copy(); X[:n]=np.clip(x,-1e4,1e4);Y[:n]=np.clip(y,-1e4,1e4); o=cv2.remap(im,X.reshape(-1,30000),Y.reshape(-1,30000),mode); return o.reshape((k,)+o.shape[2:])[:n]
line=lambda d,w,s=.0006:1-sst(d,w-s,w+s)
# ---------- reference artwork masks ----------
REF=cv2.imread('ref.png')[...,::-1].astype('f')/255
def redmask(box,up=10,lo=.13,hi=.24,sig=.42,skin=False):
    x0,y0,x1,y1=box; c=REF[y0:y1,x0:x1]; r=c[...,0]-np.maximum(c[...,1],c[...,2]) if not skin else np.clip(.62-c[...,1]/np.maximum(c[...,0],.05),0,1)*(c[...,0]>.30); r=cv2.resize(r,None,fx=up,fy=up,interpolation=cv2.INTER_CUBIC); r=cv2.GaussianBlur(r,(0,0),up*sig); l=cv2.resize(c@np.array([.3,.59,.11],'f'),(r.shape[1],r.shape[0]),interpolation=cv2.INTER_CUBIC)
    m=sst(r,lo,hi).astype('f'); nl,lb,stt,_=cv2.connectedComponentsWithStats((m>.4).astype(np.uint8)); keep=np.isin(lb,np.flatnonzero(stt[:,4]>.0035*m.size)); keep[lb==0]=True; return m*keep,l # no specks
def samp(im,x,y): # x,y in 0..1 (y down)
    h,w=im.shape[:2]; m=(x>=0)&(x<=1)&(y>=0)&(y<=1); o=remap(im,x*(w-1),y*(h-1)); return np.where(m,o,0) if o.ndim==1 else np.where(m[:,None],o,0)
def chest_art():
    """upper dragon from the emblem close-up, tail from the front view, joined"""
    pan,l1=redmask((1311,569,1518,752),8,.16,.27,.35); fr,l2=redmask((188,178,243,308),18,.13,.25,.40)
    return pan,l1,fr,l2
# ---------- common finishing ----------
Ldir=np.array([-.35,-.62,.70]);Ldir/=np.linalg.norm(Ldir)
def finish(T,name,col,rough,metal,h,ao,emi=None,light=.55,kuw=2,out='tex',normal_soft=.6,hue=True,over=None,ln=None):
    # mid-poly finish: relief loses its cloth/skin micro-detail, light is painted as a few brushed planes
    q=T.N/2048.; R=max(3,int(round((3 if name=='Vest' else 6)*q))); hg=T.grid(h)
    hb=kuwahara(np.repeat(hg[...,None],3,2)*200,R)[...,0]/200; hb=cv2.GaussianBlur(hb,(0,0),2.2*q); t,w=T.nrm(hb[T.m]*.85,.6)
    st=noise(np.c_[T.pos[:,0]*70+T.pos[:,2]*28,T.pos[:,1]*70-T.pos[:,2]*28,T.pos[:,2]*16],131,8,.7)        # slanted bristle streaks
    pl=T.blur(T.n@Ldir,14*q); lv=np.clip(pl*.5+.5,0,1)+.010*st; band=.5*sst(lv,.40,.46)+.5*sst(lv,.70,.76)       # shadow / local / light planes
    det=np.clip((w-T.n)@Ldir,-.5,.5); det=T.blur(det,3*q)
    v=np.interp(band,[0,.5,1],[.74,1.,1.17]); c=col*v[:,None]*(1+light*1.5*det+.018*st)[:,None]
    c=c*np.where(band[:,None]<.25,np.array([.97,.95,1.06]),1.); c=c+np.clip(band-.5,0,1)[:,None]*np.array([.012,.008,.004])
    z_=np.clip(T.pos[:,2]/1.78,0,1); c=c*(.86+.20*z_)[:,None]; cav=np.clip(1-ao,0,1); cav=T.blur(cav,2.5*q); c=c*(1-.62*cav)[:,None]; c=mix(c,c*np.array([1.06,.90,.92]),cav)
    G=T.grid(np.clip(c,0,1)); G=kuwahara(G,R); G=kuwahara(G,max(2,R//2)); G=G*(1+.015*T.grid(st))[...,None]
    if over is not None:
        a_,oc=over; a_=sst(cv2.GaussianBlur(T.grid(a_),(0,0),1.1*q),.38,.62); G=mix(G,T.grid(oc*(v*(1-.45*cav))[:,None]),a_)
    if ln is not None: G=G*(1-.62*cv2.GaussianBlur(T.grid(np.clip(ln,0,1)),(0,0),.9*q))[...,None]
    rough=T.blur(rough,4*q); G=np.clip(G,0,1); N=T.grid(t)*.5+.5
    sv=lambda n,im:cv2.imwrite(f'{out}/T_{name}_{n}.png',(np.clip(im[::-1],0,1)*255+.5).astype(np.uint8)[...,::-1] if im.ndim==3 else (np.clip(im[::-1],0,1)*255+.5).astype(np.uint8))
    sv('BaseColor',G); sv('Normal',N); orm=np.stack([.35+.65*ao,rough,metal],1); sv('ORM',T.grid(orm))
    if emi is not None: sv('Emissive',T.grid(emi))
def load_ao(T,name):
    im=cv2.imread(f'out/ao_{name}.png',0)
    if im is None: return np.ones(len(T.pos),'f')
    im=cv2.GaussianBlur(cv2.resize(im,(T.N,T.N),interpolation=cv2.INTER_CUBIC)[::-1].astype('f')/255,(0,0),1.2); return np.clip(im[T.m]*1.12,0,1)
def fabric(p,base=DGRAY*.78,var=.16,seed=1):
    n1=noise(p*14,seed,6,.6); n2=noise(p*np.array([60,60,22]),seed+1,6,.5); v=1+var*np.round(n1*1.6)/1.6*.5+var*.45*n2; c=base[None]*v[:,None]; return mix(c,c*np.array([.95,.98,1.12]),np.clip(n1*.5+.4,0,1))
def redc(p,seed=9): n=noise(p*40,seed,5,.6); return mix(np.tile(CRIM,(len(p),1)),ACC*.88,np.clip(.10+.22*n,0,.42))
# ---------- costume upper ----------
def upper(O,N):
    T=Tex([O['Vest'],O['Hood'],O['Zipper']],N); p=T.rest; x,y,z=p.T; ax=np.abs(x); front=y<-.022; ao=load_ao(T,'upper'); n=len(p)
    ve=T.p==0;ho=T.p==1;zi=T.p==2
    h=np.where(ve&(T.z!=9),folds.vest(p),0)+np.where(ho,folds.hood(T.loc[:,0],T.loc[:,1]),0)-T.disp
    col=fabric(p,mix(BLACK,DGRAY,.42)*np.array([.96,1.,1.12]),.12); weave=np.sin(x*2*np.pi/.0022)*np.sin(z*2*np.pi/.0022); rough=.82+.05*noise(p*20,77,5,.6); metal=np.zeros(n)
    q=np.c_[ax,z]
    # front seams
    S1=[(.092,1.52),(.113,1.47),(.118,1.36),(.092,1.306),(.081,1.22),(.061,1.134),(.058,.99)]; S2=[(.185,1.35),(.13,1.335),(.097,1.318)]
    B1=[(.105,1.52),(.122,1.47),(.165,1.335),(.19,1.31)]; B2=[(.150,1.335),(.120,1.306),(.095,1.21),(.068,1.134),(.062,.99)]
    df=np.minimum(seg(q,S1),9*(~front)+0); d1=np.where(front,seg(q,S1),seg(q,B1)); d2=np.where(front,seg(q,S2),seg(q,B2))
    f=np.clip(np.abs(T.n[:,1]),.35,1); d=np.where(ve,np.minimum(d1,d2),9.)*1.0; brk=noise(np.c_[z*30,x*20,y*0],5,4,.5)
    red=line(d,.0022,.0007)*ve; red*=np.where(front&(d2<d1),.55+.45*(brk>-.2),1.)
    h-=.0011*line(d,.0055,.0016)*(1-red); h+=.0014*np.sqrt(np.clip(1-(d/.0030)**2,0,1)); st=line(np.abs(d-.0075),.0006,.0004)*((z*2/.0062%1)<.6); h+=.0004*st; col=mix(col,col*1.7,st*.8)
    # yoke + centre-back + waist panel seams (black on black)
    dk=np.where(front,seg(q,[(.03,1.50),(.10,1.455),(.17,1.41)]),np.minimum(np.abs(x),np.abs(z-1.475-.06*0))); dk=np.where(ve,dk,9); h-=.0012*line(dk,.0011,.0009); col*= (1-.35*line(dk,.0016,.001))[:,None]
    # armhole trim
    da=np.abs(geo_arm(p)); da=np.where(ve,np.where(T.z==9,.004,da),9); arm=line(da,.0052,.0008)*(geo_arm(p)<.03)*(ax>.12); h+=.0016*np.sqrt(np.clip(1-((da-.0026)/.0034)**2,0,1))*(ax>.12); red=np.maximum(red,arm*.95); st=line(np.abs(da-.012),.0007,.0004)*(((z+y)*2/.0062%1)<.6)*(ax>.12); col=mix(col,col*1.7,st*.7)
    # hood: red-lined rim, dark lining, centre seam
    u,v=T.loc.T; rimd=np.abs(v-.40)*.30; rr=line(np.abs(v-.405),.020,.006)*ho; red=np.maximum(red,rr); h+=ho*.0022*np.sqrt(np.clip(1-((v-.405)/.028)**2,0,1)); teeth=ho*line(np.abs(v-.452),.017,.006)*(np.abs(u-.5)>.24); tt=((u*330)%1<.55); col=mix(col,np.array([.10,.10,.11]),teeth); col=mix(col,GUN*1.7,teeth*tt*.9); h+=.0010*teeth*tt; metal=np.maximum(metal,teeth*tt*.8); rough=np.where(teeth*tt>.5,.42,rough)
    cs=ho*line(np.abs(u-.5)*.55,.0014,.0007)*(v>.45); h-=.0014*cs; col*=(1-.45*cs)[:,None]; st=ho*line(np.abs(np.abs(u-.5)*.55-.006),.0006,.0004)*(v>.45)*((v*60%1)<.6); col=mix(col,col*1.7,st*.7); st=ho*line(np.abs(v-.50),.0035,.002)*((u*160%1)<.6); col=mix(col,col*1.6,st*.6)
    lin=ho*(v<.37); col=mix(col,col*.72,lin); sm=seg(np.c_[np.minimum(u,1-u),v],[(.245,.47),(.225,.72),(.20,1.)]); a=.85*ho*line(sm,.0032,.0012); red=np.maximum(red,a*(brk>-.9))
    # dragon art
    pan,l1,fr,l2=chest_art(); cf=ve&front&(T.z!=9); X=x*100;Zc=z*100
    # panel 207x183px; .0657 cm/px ; anchored to the same landmarks as the front view
    ks=.0935; px=.282+(X-5.0)/(207*ks); py=.238+(144.4-Zc)/(183*ks); m1=samp(pan,px,py)*(px>.25-.37*py)*(px>.02)*(px<.87)*(1-(py>.83)*(px>.66)); lum1=samp(l1,px,py); wj=1-sst(py,.86,.97); fx=((x-.006)*957/2.6+178.1-188)/55; fy=((182.9-Zc)*9.57/2.6+55-178)/130; m2=samp(fr,fx,fy); lum2=samp(l2,fx,fy)
    art=np.maximum(m1*wj,m2*(1-wj))*cf*(x>.018)*sst(-T.n[:,1],.12,.35); lum=np.where(wj>.5,lum1,lum2)
    bk,l3=redmask((619,176,715,304),14,.11,.22,.42); bx=((-x*957+415)/2.6+500-619)/96; by=((178.6-Zc)*9.57/2.6+55-176+1)/128; 
    bs=1.16; bx=(bx-.5)/bs+.5; by=(by-.47)/bs+.47; m3=samp(bk,bx,by)*ve*(~front)*(T.z!=9)*sst(T.n[:,1],.15,.4)*sst(bx,.02,.06)*(1-sst(bx,.95,.99)); art=np.maximum(art,m3); lum=np.where(m3>.02,samp(l3,bx,by),lum)
    near=sst(T.blur(art,N/60),.02,.12); red=np.where((x>.03)&front&(z>1.14)&(np.minimum(d1,d2)<.006)&ve,red*(1-near),red); red=np.where((~front)&ve&(d<.006),red*(1-near),red)
    e=T.grid(art,False); edge=np.clip(T.blur(art,N/900)-0,0,1); ink=mix(np.tile(CRIM,(n,1)),ACC*.92,np.clip((lum-.22)*3.2,0,.75)+.10*noise(p*30,4,5,.6)); scales=tri(z/.0052+.5*np.round(x/.0060))*.5+.5*tri(x/.0060+z*30); ink=ink*(.88+.18*scales)[:,None]
    col=mix(col,redc(p),red); col=mix(col,ink,art); h+=.00075*art; h+=.00022*weave*(1-art)*(1-red)*(T.p!=2); rough=np.where(art>.5,.62,rough); rough=np.where(red>.5,.55,rough)
    # painterly flecks hugging the red trim
    fl=(noise(p*95,19,6,.8)>1.35)*line(np.minimum(d,np.where(ho,np.abs(v-.40)*.2,9)),.016,.010)*(T.z!=9); col=mix(col,CRIM,fl*.8)
    # zipper
    if zi.any():
        t=(z/.0052)%1; side=np.sign(x); tooth=((t+(side>0)*.5)%1<.5)&(ax<.0042); tape=(ax>=.0042); col[zi]=np.where(tape[zi,None],DGRAY*.62,np.where(tooth[zi,None],GUN*1.55,BLACK*1.2)); h[zi]+=(.0009*tooth)[zi]; metal[zi]=(tooth*.85)[zi]; rough[zi]=np.where(tooth,.40,.8)[zi]
        s_=zi&(T.z==6); col[s_]=GUN*1.9; metal[s_]=.85; rough[s_]=.36; e_=zi&(np.abs(ax-.0095)<.0006)&(((z/.006)%1)<.6); col[e_]=DGRAY*1.5
    k=T.curv(h,N/170); col*=np.clip(1+k*95,.72,1.38)[:,None]
    finish(T,'Vest',col,np.clip(rough,.3,.95),metal,h,ao)
def geo_arm(p):
    import garb; return garb.arm_s(p)
# ---------- pants + pockets ----------
def lower(O,N):
    T=Tex([O['Pants'],O['Pockets']],N); p=T.rest; ao=load_ao(T,'lower'); n=len(p); pa=T.p==0; po=~pa; sd,ph,r,z=folds.leg(p); x,y=p[:,0],p[:,1]
    h=np.where(pa,folds.pants(p)-T.disp,0); col=fabric(p,DGRAY*1.22*np.array([1.07,1.,.92]),.12,3); weave=np.sin((x+z)*2*np.pi/.0024)*np.sin((x-z)*2*np.pi/.0024); rough=.84+.05*noise(p*20,78,5,.6); metal=np.zeros(n); arc=ph/180*np.pi*r
    q=np.c_[arc,z]; F1=[(.035,1.05),(.040,.95),(.030,.80),(.020,.635),(.000,.61)]; F2=[(.02,.635),(.065,.60),(.085,.56)]; F2b=[(.02,.635),(-.045,.605),(-.075,.575)]; L1=[(.105,.50),(.112,.44),(.100,.36)]; Bk=[(.20,1.0),(.185,.86),(.175,.70)]
    # front crease piping runs hip -> knee guard then forks
    d=np.where(pa,np.minimum.reduce([seg(q,F1),seg(q,F2),seg(q,F2b),seg(q,L1),seg(np.c_[np.abs(arc),z],Bk)]),9.); red=line(d,.0021,.0007); brk=noise(np.c_[z*26,arc*20,sd],15,4,.5); red*=np.where(z<.62,brk>-.9,1.)
    h-=.0011*line(d,.0055,.0016)*(1-red); h+=.0014*np.sqrt(np.clip(1-(d/.003)**2,0,1)); st=line(np.abs(d-.0078),.0006,.0004)*((z*2/.0062%1)<.6); col=mix(col,col*1.7,st*.8)
    # side seam, fly, hip pockets, back yoke
    dk=np.where(pa,np.minimum.reduce([np.abs(np.abs(ph)-90)/180*np.pi*r,np.where(z>.87,np.abs(x),9.),seg(np.c_[arc,z],[(.055,1.03),(.105,.955),(.15,.95)]),np.where((np.abs(ph)>90)&(z>.9),np.abs(z-.985),9.)]),9.); h-=.0013*line(dk,.0011,.0009); col*=(1-.4*line(dk,.0016,.001))[:,None]; st=line(np.abs(dk-.006),.0006,.0004)*(((z+arc)*2/.0062%1)<.6); col=mix(col,col*1.6,st*.7)
    fly=pa&(y<0)&(np.abs(seg(np.c_[x,z],[(.030,1.04),(.030,.93),(.012,.89),(0,.885)]))<.0007); col[fly]*=1.6
    # pockets
    a,b=T.loc.T; bd=T.bd; left=x>0; trim=po*line(np.abs(bd-.0105),.0013,.0005)*np.where(left,1.,.75*(brk>-.5)+0*brk); edge=po*line(bd,.0020,.0006); red=np.maximum(red,trim); h+=.0008*trim; col=mix(col,col*.92,po*1.)
    pm,l=redmask((1071+13,825+61,1071+79,825+124),16,.12,.24,.42); fm,l2=redmask((1071+10,825+28,1071+75,825+62),16,.12,.24,.42)
    body=po&(T.z==100)&left; flap=po&(T.z==101)&left
    pm=redmask((1311,569,1518,752),8,.16,.27,.35)[0]; art=np.where(body,samp(pm,(1-a-.07)/.86,((1-b)-.34)/.63),0)+0; art*=sst(bd,.012,.0135); pl=po&(T.z==100)&(np.abs(np.abs(a-.5)-.17)*.15<.0009); col[pl]*=.6; h[pl]-=.0009
    rv=np.zeros(n,bool)
    if po.any(): 
        w=np.where(T.z==101,.160,.150); H=np.where(T.z==101,.068,np.where(T.z==102,.012,.185)); cx=np.abs(a-.5)*w;cy=(b-.5)*H; rd=np.hypot(cx-(w/2-.0165),np.abs(cy)-(H/2-.0165)); rv=po&(T.z!=102)&(rd<.0034); h+=np.where(rv,.0011*np.sqrt(np.clip(1-(rd/.0034)**2,0,1)),0)
    ink=mix(np.tile(CRIM,(n,1)),ACC*.9,np.clip(.25+.25*noise(p*40,8,5,.6),0,.7)); col=mix(col,redc(p),red); col=mix(col,ink,art); col[rv]=GUN*1.5; metal[rv]=.8; rough[rv]=.4; h+=.0006*art+.00022*weave*(1-art)*(1-red); rough=np.where(art+red>.5,.58,rough)
    fl=0*line(np.minimum(d,np.where(po,bd,9)),.018,.012); col=mix(col,CRIM,fl*.75); k=T.curv(h,N/170); col*=np.clip(1+k*80,.70,1.40)[:,None]; col*=np.where(edge>.5,1.35,1.)[:,None]
    finish(T,'Pants',col,np.clip(rough,.3,.95),metal,h,ao,ln=pa*(line(dk,.0022,.0010)+.8*fly))
# ---------- leather / hard gear ----------
def leather(p,base=LEA*1.15,var=.18,seed=5):
    n1=noise(p*30,seed,6,.6);n2=noise(p*90,seed+3,6,.6); return base[None]*(1+var*np.round(n1*1.5)/1.5*.6+var*.35*n2)[:,None]
def gear(O,N):
    P=[O[k] for k in('Belt','Gloves','Wraps','KneeGuards')]; T=Tex(P,N); p=T.pos; ao=load_ao(T,'gear'); n=len(p); Z=T.z; bd=T.bd; a,b=T.loc.T; col=leather(p); rough=.60+.06*noise(p*40,79,5,.6); metal=np.zeros(n); h=.00007*noise(p*170,31,8,.8); red=np.zeros(n); x,y,z=p.T
    brk=noise(p*60,16,5,.5); edge=line(bd,.0022,.0007); 
    # belt strap: double stitched edges + eyelets
    s=Z==30; dz=np.abs(np.abs(z-1.066)-.0245); red+=s*line(dz,.0008,.0004)*(brk>.0)*.9; e=(a*60)%1; ey=s*(np.hypot((e-.5)*.019,np.abs(z-1.066)-.010)<.0024); h-=.001*ey; col[ey>0]*=.35; st=s*line(np.abs(dz-.004),.0006,.0004)*((a*320%1)<.6); col=mix(col,col*1.9,st*.7)
    s=Z==31; s=Z==32; red+=s*line(np.abs(b-.16),.055,.02); s=Z==33; col[s]=leather(p[s],DGRAY*.9); red+=s*line(np.abs(b-.35)*.026,.0018,.0005)
    for zz,c,r in((40,GUN*1.05,.52),(41,GUN*.8,.55)): s=Z==zz; col[s]=c*(1+.10*noise(p[s]*60,51,5,.6))[:,None]; metal[s]=.88; rough[s]=r+.05*noise(p[s]*50,52,4,.6)
    # gloves
    s=Z==60; col[s]=leather(p[s],LEA*.95,.2,6); h+=np.where(s,.0007*np.maximum(noise(p*70,61,4,.8),noise(p*70,62,4,.8)),0); s=Z==9; red+=s*.0; col[s]=LEA*.7
    s=Z==61; col[s]=leather(p[s],DGRAY*.75); red+=s*line(np.abs(bd-.0030),.0010,.0004); w,H=.062,.050; rd=np.hypot(np.abs(a-.5)*w-(w/2-.0075),np.abs(b-.5)*H-(H/2-.0075)); rv=s&(rd<.0026); col[rv]=GUN*1.8; metal[rv]=.85; rough[rv]=.35; h+=np.where(rv,.001*np.sqrt(np.clip(1-(rd/.0026)**2,0,1)),0)
    s=Z==62; col[s]=leather(p[s],LEA*1.3); red+=s*line(bd,.0012,.0004)*(brk>.5); s=Z==63; red+=s*line(np.abs(bd-.0022),.0009,.0004)*(brk>-.9); red+=0*s
    # wraps
    s=(Z==70); col[s]=leather(p[s],LEA*.80); red+=(T.p==2)*(Z<73)*line(np.abs(b-.342),.0045,.0015); st=(T.p==2)*line(np.abs(b-.378),.0022,.001)*((a*70%1)<.6); col=mix(col,col*1.9,st*.7)
    s=(Z==71)|(Z==72); col[s]=leather(p[s],LEA*1.12,.22,7); LL=.27
    for k in(.43,.545,.66,.775,.885):
        for q in(k+.008,k+.082): red+=s*line(np.abs(b-q),.0048,.0018)*(brk>-1.0)
    dash=((a*9)%1); red+=0*(Z==72)*(np.abs(dash-.5)<.13)*(noise(np.c_[a*9,b*30,x*0],13,5,.7)>.25)*(np.abs(((b-.43)/.115)%1-.39)<.22)*.9; s=Z==73; col[s]=GUN*1.2; metal[s]=.8; rough[s]=.42
    # knee guards
    s=(Z>=80)&(Z<=85); col[s]=mix(leather(p[s],DGRAY*.95,.10,8),DGRAY*1.25,np.clip(.3*noise(p[s]*25,88,5,.6),0,1)); rough[s]=.46; s=(Z==81); red+=(T.p==3)*(Z==82)*(bd<.024)*(bd>.0205); rd=T.p==3
    s=Z==83; col[s]*=.45; s=(Z==84)|(Z==85); col[s]*=1.02; s=Z==85; col[s]*=1.12; s=Z==81; col[s]*=1.05; ln=(Z==84)|(Z==85); s=Z==86; col[s]=leather(p[s],LEA*.95)
    kc=np.array(O['_meta']['KC']); kx=(np.abs(x)-kc[0]-.004-.086*np.sin(np.radians(3))); kz=z-kc[2]-.008; kg=(Z>=83)&(Z<=85)&(T.p==3)
    HX=1.27*np.array([(-.026,.052),(.026,.052),(.043,.012),(.033,-.040),(.017,-.057),(-.017,-.057),(-.033,-.040),(-.043,.012)]); HN=np.roll(HX,-1,0)-HX; HN=np.c_[HN[:,1],-HN[:,0]]; HN/=np.linalg.norm(HN,axis=1,keepdims=True); HN*=np.sign((HN*HX).sum(1))[:,None]
    hd_=lambda k:np.max([(kx-HX[i,0]*k)*HN[i,0]+(kz-HX[i,1]*k)*HN[i,1] for i in range(8)],0)
    d1=hd_(.50); col=np.where(kg[:,None],col*np.where(d1>0,.86,1.0)[:,None],col); gl=kg*line(np.abs(d1-.0012),.0010,.0005); col*=(1-.75*gl)[:,None]; hl=kg*line(np.abs(d1+.0014),.0007,.0004); col=mix(col,np.minimum(col*1.9+.03,1),hl*.75)
    dv=np.abs(kz+.020-.55*np.abs(kx)); cv_=kg*(d1<-.004)*line(dv,.0011,.0005); h-=cv_*.0011; col*=(1-.6*cv_)[:,None]; d0=hd_(1.0); red+=0*d0
    sc=1-bd/.07; dents=(Z==82)&(np.hypot(((a*4+.5)%1-.5)*.09,(sc-.89)*.07)<.0032); col[dents]=GUN*1.6; metal[dents]=.8; h+=np.where(dents,.0009,0)
    red=np.clip(red,0,1); col=mix(col,redc(p),red); h+=.0005*red; rough=np.where(red>.5,.5,rough); s=(Z==31)|(Z==32); edge=np.where(s,line(np.minimum(np.minimum(a,1-a),np.minimum(b,1-b)),.035,.02),edge)
    col=mix(col,np.minimum(col*1.75+.02,1),edge*.55*(T.bd<.9)*(1-red)); k=T.curv(h,N/200); col*=np.clip(1+k*160,.7,1.4)[:,None]
    finish(T,'Gear',col,np.clip(rough,.25,.95),metal,h,ao,light=.45)
def boots(O,N):
    T=Tex([O['Boots']],N); p=T.pos; ao=load_ao(T,'boots'); n=len(p); Z=T.z;a,b=T.loc.T;bd=T.bd; x,y,z=p.T; import garb; garb.B=marcus.get(); garb.V=garb.B['v']; ct,d,sd=garb.boot_frame(); L=x>0; q=np.where(L[:,None],p,p*[-1,1,1]); u=(q-ct)@d; s_=(q-ct)@sd
    col=leather(p,LEA*1.02,.14,11); rough=.56+.05*noise(p*40,80,5,.6); metal=np.zeros(n); h=.00006*noise(p*160,32,8,.8); up=Z==90; ph=np.degrees(np.arctan2(s_-0,u-.0)); brk=noise(p*55,17,5,.5); red=np.zeros(n)
    fw=np.where(z>.12,np.abs(s_),9); aph=np.minimum(a,1-a)*2 # 0 front .. 1 back
    # tongue gusset, toe cap, heel counter, side panel
    tong=np.abs(aph-.235)*.19; vis=up&(z>.085)&(z<.352)&(u<.19); red+=vis*line(tong,.0022,.0007); h+=vis*.0014*(1-sst(np.abs(aph-.0),.225,.245)); h-=vis*.0012*line(np.abs(tong-.0045),.0009,.0007)
    cap=u-.158-.35*np.abs(s_)*0+.9*s_**2*6; dcap=np.abs(cap); h+=up*.0013*sst(cap,-.001,.001); col*=(1-.45*up*line(dcap,.0012,.0008))[:,None]; st=up*line(np.abs(cap-.005),.0006,.0004)*((s_*160%1)<.6); col=mix(col,col*1.8,st*.7)
    heel=up&(z<.115)&(u<.02); hc_=np.abs(u+.030-.35*(z-.05)); h+=np.where(heel,.0012*(1-sst(u+.030-.35*(z-.05),-.001,.001)),0); red+=heel*line(hc_,.0011,.0005)*(brk>-.2)
    bs=up*line(np.abs(aph-1)*.19,.0014,.0006)*(z>.12); red+=bs*(brk>-.9); sp=up*(z>.215)*(z<.30)*line(np.abs(aph-.62)*.19-0*z,.0012,.0005); red+=sp*(brk>-.6); topb=up*line(np.abs(z-.349),.0016,.0007); red+=topb*(brk>-.7)
    crease=up*g(z,.150,.035)*(tri(z/.017+.35*np.cos(2*np.pi*a)+.2*noise(p*20,90,4,.5))-.5); h+=.0024*crease; crease=up*np.exp(-((u-.135)/.02)**2)*(tri(u/.011+s_*7)-.5); h+=.0011*crease
    s=Z==94; col[s]=leather(p[s],LEA*1.45,.10,13); red+=s*(np.abs(bd-.0055)<.0014)*(z>.16); edge0=s*line(np.abs(bd-.001),.0012,.0008); col=mix(col,col*1.7,edge0*.7)
    welt=(Z==95)|(Z==96); red+=(Z==95)*line(np.abs(z-.0400),.0036,.0008); s=Z==95; col[s]*=.9; s=Z>=96; col[s]=leather(p[s],BLACK*2.4,.15,12); rough[s]=.80
    lug=(Z==96)&(z<.0175)&(((u+.10)/.021%1)<.30); h-=np.where(lug,.0035,0); col[lug]*=.45; h-=(Z==97)*.003*(((u/.018)%1<.3)|(np.abs(s_)<.003)); gr=(Z==96)*line(np.abs(z-.0205),.0009,.0005); h-=.0012*gr
    s=Z==91; col[s]=leather(p[s],LEA*1.05); red+=s*(bd>.5)*0; 
    if s.any(): red+=(Z==91)*(line(np.abs(b-.36),.018,.008)+line(np.abs(b-.64),.018,.008))*(brk>-.5)*(bd>.5)
    s=Z==92; col[s]=GUN*1.35; metal[s]=.85; rough[s]=.40; s=Z==93; col[s]=mix(np.tile(BLACK*2,(s.sum(),1)),CRIM,.85*(brk[s]>-.2)); h+=np.where(s,.0005*tri(a*3+b*30),0); s=Z==9; col[s]=BLACK*1.5
    red=np.clip(red,0,1); col=mix(col,redc(p),red); h+=.0006*red; rough=np.where(red>.5,.5,rough); fl=(noise(p*110,39,6,.8)>9)&up; col[fl]=CRIM*.8
    wear=np.clip(.5+.5*T.n[:,2],0,1)*up*sst(u,.13,.2); col=mix(col,col*1.45+.015,wear*.6); k=T.curv(h,N/200); col*=np.clip(1+k*130,.68,1.4)[:,None]; edge=line(bd,.0018,.0006)*(bd<.9); col=mix(col,np.minimum(col*1.7,1),edge*.5)
    finish(T,'Boots',col,np.clip(rough,.25,.95),metal,h,ao,light=.45)
def sash(O,N):
    T=Tex([O['Sash']],N); p=T.pos; ao=load_ao(T,'sash'); a,b=T.loc.T; n=len(p); t=T.z==50; f=noise(np.c_[a*3.2,b*1.1,T.p*0+p[:,0]*0],91,6,.7); h=.0030*np.where(t,(tri(a*3.1+.35*f+b*.8)-.5)*(1-.5*b),0)+np.where(T.z==51,.0022*tri(b*3+.2*np.sin(a*9)),0)+np.where(T.z==52,.0030*tri(a*3+b*1.6),0); w=np.sin(p[:,2]*2*np.pi/.0024)*np.sin((p[:,0]+p[:,1])*2*np.pi/.0024); h+=.00015*w
    c=np.tile(CRIM*1.04,(n,1)); v=noise(p*np.array([22,22,7]),92,6,.7); c=mix(c,ACC*.86,np.clip(.16+.22*v,0,.5)); c=mix(c,CRIM*.55,np.clip(-.1-.35*v,0,.45)); he=np.where(t,np.minimum(a,1-a),1); c*=(1-.35*line(np.abs(he-.035),.006,.004))[:,None]; k=T.curv(h,N/60); c*=np.clip(1+k*130,.62,1.4)[:,None]
    finish(T,'Sash',c,np.clip(.74+.06*v,.3,.95),np.zeros(n),h,ao,light=.8)
def mask(O,N):
    T=Tex([O['Mask']],N); p=T.pos; ao=np.ones(len(p)); n=len(p); x,d,f=hc(p); sx=p[:,0]*100; col=fabric(p,DGRAY*.72,.14,12); rough=np.full(n,.72); h=.0002*np.sin(p[:,0]*2*np.pi/.0021)*np.sin(p[:,2]*2*np.pi/.0021); a,b=T.loc.T; m=T.z==130; rim=T.z==9; deg=np.abs(a-.5)*208
    dt=b*.09; red=m*line(np.abs(dt-.0035),.0016,.0005)+m*line(np.abs((1-b)*.07-.0035),.0016,.0005); cs=m*line(np.abs(a-.5)*.4,.0011,.0005); h-=.0012*cs; col*=(1-.4*cs)[:,None]
    # stylised dragon jaw: upswept fangs + scale rows + side vents
    Xc=np.abs(a-.5)*2; jaw=.50+.20*Xc-.16*Xc**2; tooth=np.abs(((Xc*11)%1)-.5)*2; up=m*(b<jaw)*(b>jaw-.15*(1-tooth)*(1-Xc*.9))*(Xc<.78); lo=m*(b>jaw+.03)*(b<jaw+.03+.13*(1-np.abs((((Xc*11)+.5)%1)-.5)*2)*(1-Xc*.9))*(Xc<.70); lip=m*line(np.abs(b-jaw-.015),.012,.004)*(Xc<.9); fang=np.clip(up+lo,0,1); red=np.clip(red+lip,0,1); h+=.0009*fang+.0010*lip
    fl=np.zeros(n)
    for k,(x0,y0,x1,y1,w) in enumerate([(.80,.55,.52,.12,.030),(.92,.45,.68,.10,.026),(.86,.62,.62,.90,.026),(.97,.5,.80,.86,.022)]):
        e=np.array([x1-x0,y1-y0]); L=np.hypot(*e); e/=L; r=np.c_[Xc-x0,b-y0]; t=r@e; s=r@np.array([-e[1],e[0]])+.05*np.sin(t/L*np.pi); fl=np.maximum(fl,(t>0)*(t<L)*line(np.abs(s),w*(1-t/L)+1e-3,.004))
    fl*=m; col=mix(col,redc(p),np.clip(red+fl,0,1)); col=mix(col,CRIM*1.05,fang*.92); h+=.0006*fl; sc=m*(1-fang)*(b>.72)*(.5+.5*np.sin(Xc*70+np.round(b*22)*np.pi)); st=m*line(np.abs(dt-.0085),.0006,.0004)*((a*150%1)<.6); col=mix(col,col*1.8,st*.7); s=T.z==131; red2=s*line(np.abs(b-.5),.03,.01)*0; col[s]=leather(p[s],LEA)
    k=T.curv(h,N/120); col*=np.clip(1+k*130,.7,1.35)[:,None]; finish(T,'Mask',col,rough,np.zeros(n),h,ao,light=.7)
def hairtex(N):
    r=np.random.RandomState(4); X,Y=np.meshgrid((np.arange(N)+.5)/N,(np.arange(N)+.5)/N); H=np.zeros((N,N))
    for k in range(5):
        fr=[8,16,32,56,90][k]; am=[.55,.45,.16,.05,.0][k]; lat=r.rand(fr+1,9); lat[-1]=lat[0]; H+=am*nd.map_coordinates(np.vstack([lat,lat[:2]]),[(X+.012*np.sin(Y*7+k)*(k<3))%1*fr,Y*8],order=1)
    H=(H-H.min())/(H.max()-H.min()); st=np.clip((H-.42)*2.6,0,1); st=.5*sst(st,.25,.38)+.5*sst(st,.70,.82); c=mix(np.tile(HAIR*.9,(N,N,1)),np.array([.125,.110,.115]),st**1.2); hl=sst(np.exp(-((Y-.40+.03*np.sin(X*50))/.15)**2),.45,.60)*sst(st,.3,.6); c=mix(c,np.array([.20,.205,.25]),hl*.85); c*=(.62+.38*sst(Y,0,.22))[...,None]; c=mix(c,np.array([.15,.12,.125]),sst(Y,.75,1)*st*.5)
    fd=sst(Y,.54,.58); sr_=np.random.RandomState(9).rand(N//12+1,N//4+1); sn=nd.map_coordinates(sr_,[Y*(N//12-1),X*(N//4-1)],order=1); c=mix(c,(HAIR*.85)[None,None]*(.55+.95*sst(sn,.35,.75))[...,None],fd)
    gx=(np.roll(H,-1,1)-np.roll(H,1,1))*N/90; t=np.stack([-gx,0*gx,np.ones_like(gx)],-1); t/=np.linalg.norm(t,axis=-1,keepdims=True); sv=lambda n,im:cv2.imwrite(f'tex/T_Hair_{n}.png',(np.clip(im[::-1],0,1)*255+.5).astype(np.uint8)[...,::-1]); sv('BaseColor',c); sv('Normal',t*.5+.5); sv('ORM',np.stack([np.ones_like(H)*.95,mix(.66-.12*st,.93,fd) if 0 else (.66-.12*st)*(1-fd)+.93*fd,0*H],-1))
def eyetex(N):
    X,Y=np.meshgrid((np.arange(N)+.5)/N-.5,(np.arange(N)+.5)/N-.5); r=np.hypot(X,Y)*2; a=np.arctan2(Y,X); iris=.312; q=r/iris; f=noise(np.c_[np.cos(a).ravel()*4,np.sin(a).ravel()*4,q.ravel()*.6],3,8,1.2).reshape(N,N); f2=noise(np.c_[np.cos(a).ravel()*11,np.sin(a).ravel()*11,q.ravel()*.4],5,8,1.2).reshape(N,N)
    scl=mix(np.tile(np.array([.80,.755,.72]),(N,N,1)),np.array([.62,.42,.36]),sst(r,.42,.95)*.75); c=mix(np.tile(IRIS*1.7,(N,N,1)),HX('#8A5528'),np.clip((q-.35)*.9+.22*f+.18*f2-.05-.6*Y/iris,0,.85)); c=mix(c,BLACK,sst(q,.80,1.0)*.9); c=mix(c,np.array([.01,.01,.01]),1-sst(q,.37,.43)); o=mix(c,scl,sst(q,.97,1.06)); o*=(1-.50*sst(Y,.02,.22))[...,None]; hl=line(np.hypot(X+.045,Y-.050),.020,.004)+.45*line(np.hypot(X-.04,Y+.055),.010,.004); o=mix(o,np.array([1,.98,.95]),np.clip(hl,0,1))
    cv2.imwrite('tex/T_Eyes_BaseColor.png',(np.clip(o[::-1],0,1)*255).astype(np.uint8)[...,::-1])
# ---------- skin ----------
SC=2600/3/100 # ref px per cm (full-res image)
def face_proj():
    """front/side paint-over sources: hair strands removed from forehead, big lighting flattened"""
    F=REF.copy(); return F
def refpix(P,xx,yy): 
    m=(xx>0)&(xx<P.shape[1]-1)&(yy>0)&(yy<P.shape[0]-1); o=remap(P,xx,yy,cv2.INTER_CUBIC); return o,m
def skinbase(p,seed=60): 
    n1=noise(p*16,seed,6,.6);n2=noise(p*50,seed+1,6,.6); c=SKIN[None]*(1+.012*n1)[:,None]; return mix(c,c*np.array([1.05,.90,.84]),np.clip(.10*n1+.2,0,.5))
def necks(p,col):
    x,d,f=hc(p); neck=sst(d,8.5,11.5)*sst(f,-14,-9)*(1-sst(d,18.5,20.5)); q=np.c_[x,d]; cord=np.exp(-(seg(q,[(7.2,5.5),(5.6,10),(1.8,18.5)])/.80)**2)*neck; cut=np.exp(-(seg(q,[(6.0,7.),(4.2,11),(.8,18.)])/.45)**2)*neck; adam=np.exp(-(x/.8)**2-((d-13.2)/.9)**2)*neck*(f>-6)
    h=.0032*cord-.0016*cut+.0022*adam; col=mix(col,np.minimum(col*1.13,1),cord*.6); return h,mix(col,col*np.array([.80,.70,.67]),cut*.6)
def lidmask(P):
    a=np.zeros(len(P.v))
    for k in('blink_L','blink_R'): d=np.linalg.norm(P.shapes[k],axis=1); a=np.maximum(a,d/d.max())
    return a
def head(O,N):
    T=Tex([O['Body']],N,sel=0); p=T.pos; ao=load_ao(T,'head'); n=len(p); x,d,f=hc(p); sx=p[:,0]*100; col=skinbase(p,64); nx=T.n
    # --- projected reference paint (front + profile), camera-facing weighted
    fx=1030+390/3+sx*SC*1.0; fy=75+382/3+d*SC; cf,m=refpix(REF,fx,fy); gx=1030+1320/3+f*SC; gy=75+352/3+d*SC; cs,m2=refpix(REF,gx,gy)
    # clean half of the face (viewer right) mirrored in where the fringe covers the viewer-left brow
    cr,_=refpix(REF,1030+390/3+x*SC,fy); left=sst(-sx,0,.6)*sst(-d,.2,1.0); cf=mix(cf,cr,left*.0+ (sst(-sx,.2,.9)*sst(-d,1.4,2.2)))
    lum=lambda c:c@np.array([.3,.59,.11]); cf=np.clip(cf,0,1);cs=np.clip(cs,0,1)
    wf=sst(-nx[:,1],.30,.62)*sst(6.75-x,0,.7)*m*sst(11.0-d,0,.6)*sst(d+3.4+.0*x,0,.9); ws=sst(np.abs(nx[:,0]),.45,.80)*m2*sst(-3.6-f,0,1.2)*sst(d-.2-.0*x,-1.2,.0)*sst(d+2.3,0,.7)*sst(f+12.4,0,.5)*sst(9.8+.55*np.minimum(f+4,0)-d,0,.8)*sst(1.0-f,0,1.5)
    bright=lambda c:sst(lum(c),.93,.86); wf=wf*((lum(cf)<.93)|(x<1.6)); ws=ws*(lum(cs)<.93)
    fore=sst(-d,1.7,2.6); hairpx=1-sst(lum(cf),.30,.46); wf*=1-fore*hairpx*.0-fore*.85
    tgt=SKIN; 
    def flat(c,w): # flatten broad studio lighting, keep painted planes
        lo=T.blur(np.where((w>.02)[:,None],c,SKIN),N/14); r=c/np.maximum(lo,.12)*SKIN; k=np.clip(lum(c)/.30,0,1); return mix(c,r,.45*k)
    sk=sst(lum(cf),.16,.34); cf2=flat(cf,wf); cs2=flat(cs,ws); W=wf+ws*.9*(1-wf); prj=(cf2*wf[:,None]+cs2*(ws*.9*(1-wf))[:,None])/np.maximum(W,1e-4)[:,None]
    # --- procedural facial painting everywhere
    red=np.exp(-((x-4.6)/1.7)**2-((d-3.0)/1.6)**2)*sst(f,-7,-3)+.9*np.exp(-(x/1.3)**2-((d-3.4)/1.)**2)*sst(f,1.5,3)+.8*sst(np.abs(f+9.5),2.4,1.6)*sst(x,7,7.6)*sst(3.8-np.abs(d-.8),0,1); col=mix(col,col*np.array([1.06,.80,.74]),np.clip(red,0,1)*.55)
    col=mix(col,col*np.array([.86,.78,.76]),.55*np.exp(-((x-3.25)/1.7)**2-((d-.1)/.85)**2)); 
    pl=np.clip(-nx[:,1],0,1); col=mix(col,np.minimum(col*1.16,1),.6*np.exp(-(x/.45)**2)*sst(d,.4,1.2)*sst(3.9-d,0,.8)*(f>1)); col=mix(col,prj,np.clip(W,0,1)*.80); lm=lum(col)/lum(SKIN); cap_=1.02+.16*np.tanh(np.maximum(lm-1.02,0)/.16); col=np.where((lm>1.02)[:,None],col*(cap_/np.maximum(lm,1e-3))[:,None]*.6+.4*SKIN*cap_[:,None],col); hol=np.exp(-(seg(np.c_[x,d],[(6.6,1.9),(4.6,3.9),(3.6,5.0)])/.75)**2)*(f<1.5); cbn=np.exp(-(seg(np.c_[x,d],[(6.3,.9),(4.2,1.9),(3.0,2.3)])/.5)**2); brs=np.exp(-((x-2.6)/2.2)**2-((d+.55)/.42)**2)*(f>-3); col=mix(col,col*np.array([.74,.62,.58]),np.clip(.62*hol+.70*brs,0,.8)); col=mix(col,np.minimum(col*1.13,1),.6*cbn)
    # upper-lid skin: painted as skin (not projected eye) so a closed eye reads as a lid
    lid=T.vattr(O['Body'],lidmask(O['Body'])); lw=sst(lid,.10,.30); col=mix(col,SKIN*np.array([.80,.68,.62]),lw*.95); col=mix(col,np.array([.06,.04,.035]),sst(lid,.78,.90)*.95)
    # --- beard under-paint
    bm=headgear.beard_mask(p); th=np.arctan2(sx,f+7.)*7.; ph_=2.6*noise(p*np.array([55,55,38]),91,6,.7); s1=np.sin(th*17+ph_+1.6*np.sin(d*2.1+th*1.3))*.8+.5*np.sin(th*41+2*np.sin(d*3.+th)); s2=np.sin(th*63+2*ph_+2.2*np.sin(d*2.6+th*2.)); st=np.clip(.62+.28*s1+.24*s2,0,1); bc=mix(np.tile(HAIR*1.3,(n,1)),np.array([.17,.125,.11]),np.clip(.25+.3*s2,0,.6)); soft=headgear.beard_mask(p+np.array([0,0,-.004]))*.5+bm*.5; col=mix(col,bc,np.clip(sst(soft+.30*(st-.55)*(1-sst(soft,.7,.95)),.22,.70)*(.80+.2*st),0,.97))
    # brows, lash line, scalp
    t=(x-.85)/4.4; bcx=(.40+1.46*np.clip(t/.78,0,1)**.85-1.1*np.clip(t-.78,0,1)/.22*.42); br=sst(t,-.06,.03)*sst(1.04-t,0,.12)*(1-sst(np.abs(-d-bcx-.18),.26,.46))*(f>-3.5); col=mix(col,HAIR*1.5,br*.88)
    scm=headgear.scalp_mask(p); sh=sst(scm+.35*s1*.6,-.55,.45)*(1-sst(8.2-x,0,-.6)*0); earz=(x>7.5)&(np.abs(f+9.8)<2.4)&(-d<3.4); sh=np.where(earz,0,sh); col=mix(col,HAIR*1.3,sh*.92)
    # relief: frown, nasolabial, cheek plane cuts, neck cords
    h=np.zeros(n); L2=lambda a,b_,w:np.exp(-(seg(np.c_[x,d],[a,b_])/w)**2)
    fr=(f>-1); h-=.0011*fr*(L2((.48,-.35),(.62,-1.7),.13)+.6*L2((1.15,-1.5),(1.5,-2.3),.14)); h-=.0010*L2((1.9,3.3),(3.3,5.3),.18)*(f>-1.5); h+=.0007*np.exp(-(seg(np.c_[x,d],[(2.35,3.2),(3.6,4.9)])/.35)**2)*(f>-2); h-=.0006*fr*(L2((.2,-3.),(3.,-3.3),.14)+L2((.2,-3.9),(3.,-4.3),.14)); h-=.0007*L2((2.0,1.0),(3.9,1.35),.13)*fr
    h+=.00007*noise(p*170,83,8,.8); wl=sst(lum(prj),.0,1.)*W; h+=.0010*np.clip(T.curv(np.where(W>.05,lum(prj),lum(SKIN)),N/110),-.25,.25)*np.clip(W,0,1); hN,col=necks(p,col); h+=hN
    h+=.0006*bm*(st-.5); k=T.curv(h,N/90); col*=np.clip(1+k*60,.75,1.22)[:,None]
    rough=.76+.02*noise(p*40,84,5,.6)+.2*bm+.25*sh; emi=None
    finish(T,'Head',np.clip(col,0,1),np.clip(rough,.3,.9),np.zeros(n),h,ao,light=.34,kuw=2)
def tattoo(p,side=1):
    B=marcus.get(); tm=np.zeros(len(p)); lum=tm.copy(); m=p[:,0]*side>.13
    if m.any():
        t,ph,r=marcus.arm_coords(p[m],B['J']['l' if side>0 else 'r'],side); im,l=redmask((1015+14,565+5,1015+92,565+160),14,.10,.20,.36,True)
        # panel 1 unwrapped around the outer arm; shoulder cap t~-.28, wrap edge t~1.33
        T_=np.where(t<1,t,1+(t-1)); v=(T_+.30)/(1.33+.30); a=marcus.adiff(ph,74); u=.5+a/172.; u=u if side>0 else 1-u; hd_=redmask((1311,569,1518,752),8,.16,.27,.35)[0]; q=np.maximum(samp(hd_,(u-.04)/.92,(v-.02)/.35)*(1-sst(v,.33,.365)),samp(im,u,v)*sst(v,.30,.35)); tm[m]=q; lum[m]=samp(l,u,v)
    return tm,lum
def body(O,N):
    T=Tex([O['Body']],N,sel=1); p=T.pos; ao=load_ao(T,'body'); n=len(p); col=skinbase(p,64); B=marcus.get(); x,d,f=hc(p); h,c2=necks(p,col); cen=np.abs(p[:,0])<.13; h=h*cen; col=np.where(cen[:,None],c2,col)
    for sd,k in((1,'l'),(-1,'r')):
        m=(p[:,0]*sd>.13)
        t,ph,r=marcus.arm_coords(p[m],B['J'][k],sd); a1=marcus.arm_height(t,ph,1.9); a0=marcus.arm_height(t,ph,1.); fade=np.clip((1.5-t)/.2,0,1); hh=(1.25*a1-.55*a0)*fade
        str_=0*t; # muscle striation
        vein=lambda pts,w:np.exp(-(seg(np.c_[t*2.7,ph/57.3*.5],[(a*2.7,b/57.3*.5) for a,b in pts])/w)**2); vn=vein([(.35,25),(.62,38),(.95,30),(1.15,8),(1.4,20)],.028)+vein([(1.0,60),(1.25,80),(1.5,70)],.026)+vein([(1.12,10),(1.3,-20),(1.5,-25)],.024)
        h[m]+=hh+str_+.0010*vn*fade; an=(a1-a1.mean())/.010; col[m]*=np.clip(1+.10*an*fade,.8,1.2)[:,None]
        el=np.exp(-((t-1.0)/.10)**2)*np.exp(-(marcus.adiff(ph,180)/45)**2); col[m]=mix(col[m],col[m]*np.array([1.02,.80,.74]),el*.6)
    # knuckles / fingertips / nails redness
    hand=(p[:,2]<1.13)&(np.abs(p[:,0])>.45); kn=noise(p*np.array([90,90,90]),66,5,.6); col=mix(col,col*np.array([1.04,.82,.76]),hand*np.clip(.35+.25*kn,0,.7)); c0=np.abs(p[:,0])<.2; 
    # sternum / clavicle painting
    cl=np.exp(-(seg(np.c_[np.abs(p[:,0]),p[:,2]],[(.018,1.462),(.10,1.485),(.17,1.50)])/.007)**2)*(p[:,1]<-.03); h+=.0035*cl; h-=.0025*np.exp(-(p[:,0]/.007)**2)*(p[:,1]<-.06)*sst(1.47-p[:,2],0,.02); h-=.003*np.exp(-(np.hypot(p[:,0],p[:,2]-1.470)/.014)**2)*(p[:,1]<0)
    h+=.00007*noise(p*170,83,8,.8); art,l=tattoo(p,1); ink=mix(np.tile(CRIM*1.0,(n,1)),ACC*.86,np.clip((l-.30)*2.0,0,.6)); k=T.curv(h,N/80); col*=np.clip(1+k*38,.72,1.25)[:,None]; mouth=T.loc[:,0]>.5; col[mouth]=np.array([.28,.07,.07]); rough=.63+.05*noise(p*40,84,5,.6)
    base_=col.copy(); base0=col.copy(); emi=np.array([1.,.10,.06])[None]*art[:,None]
    np.save('out/tat_emi.npy',art); finish(T,'Body',col,np.clip(rough,.3,.9),np.zeros(n),h,ao,emi,light=.34,over=(art*.97,ink))
    # optional variant with the marking on the right arm (sheet caption says right, art shows left)
    art2,l=tattoo(p,-1); ink2=mix(np.tile(CRIM,(n,1)),ACC*.86,np.clip((l-.30)*2,0,.6)); finish(T,'BodyTattooRight',base_,np.clip(rough,.3,.9),np.zeros(n),h,ao,np.array([1.,.10,.06])[None]*art2[:,None],light=.34,over=(art2*.97,ink2))
if __name__=='__main__':
    import os,time; os.makedirs('tex',exist_ok=True); O=pickle.load(open('out/parts.pkl','rb')); N=int(sys.argv[1]); 
    for w in sys.argv[2:]:
        t=time.time(); globals()[w](*((N//2 if w=='hairtex' else 512,) if w in('hairtex','eyetex') else (O,N//2 if w in('sash','mask') else N))); print(w,round(time.time()-t,1),flush=True)
