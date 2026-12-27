import cv2,numpy as np,os,sys
W=os.getcwd()+'/'; os.chdir(os.path.join(sys.argv[1],'renders'))
N='Combat_Stance Horse_Stance Bow_Stance Deep_Crouch Straight_Punch Palm_Strike Elbow_Strike Flying_Side_Kick Spinning_Kick High_Kick Defensive_Parry Evasive_Slip'.split(); I=[]
for n in N: i=cv2.resize(cv2.imread(f'_p_{n}.png'),(640,640)); cv2.putText(i,n.replace('_',' '),(14,32),0,.8,(30,20,150),2,cv2.LINE_AA); I.append(i); os.remove(f'_p_{n}.png')
cv2.imwrite('pose_test_sheet.png',np.vstack([np.hstack(I[k:k+4]) for k in(0,4,8)]))
ref=cv2.imread(W+'ref.png'); h=900; f=lambda i:cv2.resize(i,(int(i.shape[1]*h/i.shape[0]),h),interpolation=cv2.INTER_AREA)
c=lambda n:f(cv2.resize(cv2.imread(n+'.png'),(1100,1600))[90:1540,120:980]); cv2.imwrite('reference_comparison.png',np.hstack([f(ref[60:735,5:345]),c('front'),f(ref[60:735,500:815]),c('rear')]))
