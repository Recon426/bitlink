import sys; sys.path.insert(0,'src')
import scene,rig,rnd,bpy,numpy as np,cv2,time
def setup():
    rnd.reset(); O,ob,M=scene.build(); R=rig.make(O)
    for k,o in ob.items():
        p=O[k]; rig.bind(R,o,p.W)
        if p.shapes:
            o.shape_key_add(name='Basis'); n=len(p.v)
            for s,d in p.shapes.items(): q=o.shape_key_add(name=s,from_mix=False); q.data.foreach_set('co',(p.v+d).astype('f').ravel()); q.value=0
    return O,ob,M,R
def face(ob,name):
    for o in ob.values():
        if o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks: k.value=float(k.name==name)
if __name__=='__main__':
    O,ob,M,R=setup(); rnd.studio(); PS=rig.Poser(R); ob['Mask'].hide_render=True; ims=[]; sel=sys.argv[2:] or list(rig.POSES)
    for n in sel:
        P=rig.POSES[n]; PS.apply(P); print('SOLE',n,[round(float(PS.low(d))*1000,1) for d in ('_l','_r')]); f=P.get('face'); face(ob,f); R.pose.bones['jaw'].rotation_quaternion=(1,0,0,0); c=np.array(PS.M['spine_01'][:3,3]); c[2]=max(c[2]-.05,.85)
        for l in((-1.6,-5.2,.5),(3.6,-3.4,.7)): rnd.shot('out/p.png',tuple(c+np.array(l)),tuple(c),ortho=2.15,res=(460,460),spp=6); im=cv2.imread('out/p.png'); cv2.putText(im,n,(8,20),0,.55,(0,0,160),1); ims.append(im)
    while len(ims)%4: ims.append(ims[-1]*0)
    cv2.imwrite(sys.argv[1],np.vstack([np.hstack(ims[i:i+4]) for i in range(0,len(ims),4)]))
