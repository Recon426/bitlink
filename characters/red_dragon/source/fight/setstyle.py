"""photo textures -> painted look (flat strokes, limited detail)   python -I setstyle.py"""
import cv2,numpy as np,glob,os,sys
D=sys.argv[1]
def kuw(im,r):
    f=im.astype(np.float32); g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32); k=(r+1,r+1); best=None
    for ax in((0,0),(r,0),(0,r),(r,r)):
        m=cv2.blur(f,k,anchor=ax,borderType=cv2.BORDER_WRAP if False else cv2.BORDER_REFLECT); a=cv2.blur(g,k,anchor=ax); b=cv2.blur(g*g,k,anchor=ax)-a*a
        if best is None: best=m;bv=b
        else: w=b<bv; best=np.where(w[...,None],m,best); bv=np.where(w,b,bv)
    return best
def paint(im,r=9,con=1.25,sat=.35):
    x=kuw(im,r); x=kuw(np.clip(x,0,255).astype(np.uint8),max(3,r//2)); lo=cv2.GaussianBlur(x,(0,0),60); x=lo+(x-lo)*con; g=x.mean(2,keepdims=True); x=g+(x-g)*sat; return np.clip(x,0,255)
def seam(x,m=96): # keep it tileable after filtering
    h,w=x.shape[:2]; r=np.roll(x,(h//2,w//2),(0,1)); a=np.minimum(np.arange(w),np.arange(w)[::-1]); b=np.minimum(np.arange(h),np.arange(h)[::-1]); k=np.clip(np.minimum(a[None],b[:,None])/m,0,1)[...,None]; return x*k+r*(1-k)
rd=lambda n,s=1024:cv2.resize(cv2.imread(f'{D}/dl/tex/{n}_Diffuse.jpg'),(s,s),interpolation=cv2.INTER_AREA)
nm=lambda x,t:x*(np.array(t)/x.reshape(-1,3).mean(0))
A=rd('concrete_wall_006'); P=rd('worn_plaster_wall'); B=rd('brushed_concrete'); Fl=rd('concrete_floor_02')
w=paint(A,11,1.9,.25); w=nm(w,(140,146,140)); pl=paint(P,9,1.2,.2); mask=np.clip((pl.mean(2)-95)/-40,0,1)*np.clip((np.sin(np.linspace(0,3.14*2,1024))[:,None]+.2),0,1); mask=cv2.GaussianBlur(mask.astype(np.float32),(0,0),2)[...,None]; w=w*(1-.30*mask)
cv2.imwrite(f'{D}/tex/T_Wall_BaseColor.jpg',seam(w).clip(0,255),[1,90])
d=nm(paint(B,11,1.7,.2),(98,104,100)); cv2.imwrite(f'{D}/tex/T_Dado_BaseColor.jpg',seam(d).clip(0,255),[1,90])
f=nm(paint(Fl,13,1.0,.2),(104,110,107)); f=.65*f+.35*nm(paint(B,15,1.8,.2),(104,110,107)); cv2.imwrite(f'{D}/tex/T_Floor_BaseColor.jpg',seam(f).clip(0,255),[1,90])
for n,s in(('concrete_wall_006','Wall'),('brushed_concrete','Dado')):
    q=cv2.resize(cv2.imread(f'{D}/dl/tex/{n}_nor_gl.jpg'),(1024,1024)); cv2.imwrite(f'{D}/tex/T_{s}_Normal.jpg',seam(cv2.GaussianBlur(q,(0,0),2.2).astype(float)),[1,92])
# sign
S=1024; m=np.full((S,S,3),205,np.uint8); cv2.rectangle(m,(26,26),(S-27,S-27),(38,36,34),14)
R=cv2.getRotationMatrix2D((S/2,S/2),45,1.); t=np.full((S,S,3),205,np.uint8)
cv2.putText(t,'R',(405,400),2,9.5,(34,32,30),34,16); cv2.putText(t,'P6',(300,790),2,9.5,(34,32,30),34,16)
pts=np.array([[300+i*6,500+int(22*np.sin(i*.27))] for i in range(72)]); cv2.polylines(t,[pts],False,(34,32,30),15,16)
t=cv2.warpAffine(t,R,(S,S),borderValue=(205,)*3); m=np.minimum(m,t); n=paint(P,7,1.,.1)/150.; m=np.clip(m*np.clip(n,.72,1.05),0,255); cv2.imwrite(f'{D}/tex/T_Sign_BaseColor.jpg',cv2.resize(m,(512,512),interpolation=cv2.INTER_AREA),[1,92])
for g in glob.glob(f'{D}/dl/*/textures/*'):
    if 'diff' in g.lower() or 'alb' in g.lower():
        i=cv2.imread(g); cv2.imwrite(g.rsplit('.',1)[0]+'_painted.jpg',paint(i,5,1.15,.8),[1,92]); print(os.path.relpath(g,D),i.shape)
