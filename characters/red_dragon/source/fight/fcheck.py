import sys; sys.path.insert(0,'src'); import stage,pickle,numpy as np,retarget as r,shots
G=pickle.load(open('out/staged.pkl','rb')); T=stage.T; n=0
for x in shots.SH:
    for k,c in G[x['id']].items():
        bad=[]; M=r.ms(T,c)
        for b in('pelvis','spine_03','head','upperarm_l','upperarm_r','lowerarm_l','lowerarm_r','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r'):
            R=np.array([m[b][:3,:3] for m in M]); d=np.degrees(np.arccos(np.clip((np.einsum('nij,nij->n',R[1:],R[:-1])-1)/2,-1,1))); i=d.argmax()
            if d[i]>75: bad.append(f'{b}@{i+1}:{d[i]:.0f}')
        p=np.array([m['pelvis'][:3,3] for m in M]); v=np.linalg.norm(np.diff(p,axis=0),axis=1); lo=min(r.body_low(T,m) for m in M)
        if v.max()>.16: bad.append(f'pelvis {v.max()*100:.0f}cm/f@{v.argmax()+1}')
        if lo<-.02 and 'air' not in x[k]: bad.append(f'floor {lo:.3f}')
        if bad: print(x['id'],k,' '.join(bad))
