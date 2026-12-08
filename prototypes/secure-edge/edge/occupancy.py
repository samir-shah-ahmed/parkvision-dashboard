import cv2
import numpy as np

def estimate(boxes, cfg, shape):
    """Conservative candidate packing in surveyed, nonoverlapping camera zones.
    Candidate rectangles are ground meters [x,y,w,h], prevalidated for aisle access.
    Vehicle footprint is a conservative radius around projected bottom-center.
    """
    if list(shape[:2][::-1]) != cfg['resolution']: raise ValueError('Unexpected resolution')
    H=np.asarray(cfg['homography'],dtype=np.float64)
    if H.shape!=(3,3) or not np.isfinite(H).all() or abs(np.linalg.det(H))<1e-12: raise ValueError('Bad calibration')
    points=[]; zone=np.asarray(cfg['zone'],dtype=np.float32)
    for x,y,w,h in boxes:
        p=cv2.perspectiveTransform(np.array([[[x+w/2,y+h]]],dtype=np.float32),H)[0,0]
        if np.isfinite(p).all() and cv2.pointPolygonTest(zone,tuple(map(float,p)),False)>=0: points.append(tuple(p))
    free=0; radius=cfg.get('vehicle_radius_m',3.5)
    for x,y,w,h in cfg['candidates']:
        if all((px-min(max(px,x),x+w))**2+(py-min(max(py,y),y+h))**2>radius**2 for px,py in points): free+=1
    return {'vehicles':len(points),'available':free}
