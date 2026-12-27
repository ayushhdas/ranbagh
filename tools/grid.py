import cv2,numpy as np,sys
o,*n=sys.argv[1:];a=[cv2.imread(f'/home/user/scratch/{i}.jpg') for i in n];a+=[a[0]*0]*(len(a)%2);cv2.imwrite(f'/home/user/scratch/{o}.jpg',np.vstack([np.hstack(a[i:i+2]) for i in range(0,len(a),2)]),[1,88])
