import argparse, ssl, urllib.request, time, uuid, concurrent.futures
import cv2
import numpy as np

def send(url,camera,interval,count,offset):
    ctx=ssl.create_default_context(cafile='pki/camera-ca.crt'); ctx.load_cert_chain('pki/'+camera+'.crt','pki/'+camera+'.key'); time.sleep(offset)
    for _ in range(count):
        # Synthetic test pattern only, not a recorded image.
        ok,frame=cv2.imencode('.jpg',np.zeros((480,640,3),np.uint8))
        req=urllib.request.Request(url,data=frame.tobytes(),headers={'Content-Type':'image/jpeg','X-Frame-ID':str(uuid.uuid4()),'X-Capture-Time':str(time.time())},method='POST')
        try:
            with urllib.request.urlopen(req,context=ctx,timeout=10) as r: print(camera,r.status)
        except Exception as e: print(camera,type(e).__name__)
        time.sleep(interval)
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--url',default='https://localhost:8443/frame'); p.add_argument('--cameras',type=int,default=1); p.add_argument('--interval',type=float,default=15); p.add_argument('--count',type=int,default=3); a=p.parse_args()
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.cameras) as pool:
        jobs=[pool.submit(send,a.url,'BEL-CAM-%03d'%(i+1),a.interval,a.count,i*a.interval/a.cameras) for i in range(a.cameras)]
        for job in jobs: job.result()
