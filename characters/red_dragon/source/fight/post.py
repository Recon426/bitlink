"""grade, grain and synthesised foley -> mp4"""
import cv2,numpy as np,subprocess,sys,os,wave
sys.path.insert(0,'src'); import shots
from scipy.signal import butter,sosfilt
out=sys.argv[1]; N=sum(x['n'] for x in shots.SH); H,W=720,1280; SR=48000; rng=np.random.default_rng(1)
# --- sound : all synthesised here
T=int((N/30+.6)*SR); A=np.zeros(T); lp=lambda x,f,t='low',o=2:sosfilt(butter(o,f,t,fs=SR,output='sos'),x)
def add(t,s,g): i=max(int(t*SR),0); e=min(i+len(s),T); A[i:e]+=s[:e-i]*g
def thump(f0=95,l=.22,cr=.5): t=np.arange(int(l*SR))/SR; b=np.sin(2*np.pi*(f0*.5*t+f0*.9*.05*(1-np.exp(-t/.05))))*np.exp(-t/(l*.28)); n=lp(rng.normal(size=len(t)),[350,3200],'band')*np.exp(-t/.018)*cr*2.2; return b+n
def whoosh(l=.20): t=np.linspace(0,1,int(l*SR)); return lp(rng.normal(size=len(t)),[450,2400],'band')*np.sin(np.pi*t**1.6)**2
def cloth(l=.12): t=np.linspace(0,1,int(l*SR)); return lp(rng.normal(size=len(t)),[1500,6000],'band')*np.sin(np.pi*t)**2
q=0
for x in shots.SH:
    for h in x.get('hits',[]):
        t=(q+h[2])/30; g='guard' in h[4]; k=h[1][0]=='f'; add(t-.16,whoosh(.2 if not k else .26),.22); add(t,thump(130 if g else 82 if k else 98,.16 if g else .26,.75 if g else .5),.42 if g else .75)
    for f in x.get('imp',[]): add((q+f)/30,thump(62,.38,.28),.85)
    for f in range(5,x['n'],14): add((q+f+rng.integers(-3,3))/30,cloth(),.035 if x['id'][:2]!='27' else .012)
    q+=x['n']
dry=A.copy()
for d,g in((.031,.30),(.047,.24),(.073,.19),(.109,.15),(.163,.11),(.241,.08),(.353,.05),(.49,.03)): i=int(d*SR); A[i:]+=lp(dry,3800)[:-i]*g
t=np.arange(T)/SR; hum=.010*np.sin(2*np.pi*100*t)+.005*np.sin(2*np.pi*200*t+.4)+.0025*np.sin(2*np.pi*400*t); A=np.tanh((A+hum+lp(rng.normal(size=T),220)*.03)*1.15)*.85; fo=int(.6*SR); A[-fo:]*=np.linspace(1,0,fo)
with wave.open('out/fight.wav','wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((A*32000).astype('<i2').tobytes())
# --- picture
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-i','out/fight.wav','-c:v','libx264','-crf','20','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
yy,xx=np.mgrid[0:H,0:W]; vg=1-.32*np.clip(((xx/W-.5)**2*1.5+(yy/H-.5)**2*1.3)/.5,0,1)**1.1; vg=vg[...,None].astype(np.float32); gr=[cv2.GaussianBlur(rng.normal(size=(H,W)).astype(np.float32),(0,0),.8)[...,None]*.017 for _ in range(12)]; miss=0
def grade(im,i):
    x=im.astype(np.float32)/255; b=cv2.GaussianBlur(cv2.resize(np.clip(x-.68,0,1),(W//4,H//4)),(0,0),7); x=x+cv2.resize(b,(W,H))*np.array([1.05,1.1,.8],np.float32)*.9; y=x.mean(2,keepdims=True); s=np.clip(((np.clip(y,0,None)**.84)-.45)*1.05+.45,0,None); x=x*(s/(y+1e-4)); x=x+(1-np.clip(y*2.2,0,1))*np.array([.018,.012,-.004],np.float32); x*=vg; x+=gr[i%12]
    if i>=N-18: x*=max(0,(N-1-i)/18)
    return (np.clip(x,0,1)*255).astype(np.uint8)
if __name__=='__main__':
    last=np.zeros((H,W,3),np.uint8)
    for i in range(N):
        im=cv2.imread(f'out/fr/{i+1:04d}.png')
        if im is None: miss+=1; im=last
        last=im; p.stdin.write(grade(im,i).tobytes())
    p.stdin.close(); p.wait(); print('frames',N,'missing',miss)
