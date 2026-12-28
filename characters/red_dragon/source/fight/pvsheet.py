import cv2,glob,sys,numpy as np,os
sys.path.insert(0,'src'); import shots
w=sys.argv[2:]; rows=[]
for x in shots.SH:
    if x['id'][:2] in w: L=sorted(glob.glob(f"out/pv/{x['id']}_*.png")); rows.append(np.hstack([cv2.imread(p) for p in L]))
W=max(r.shape[1] for r in rows); cv2.imwrite(sys.argv[1],np.vstack([np.pad(r,((0,0),(0,W-r.shape[1]),(0,0))) for r in rows]))
