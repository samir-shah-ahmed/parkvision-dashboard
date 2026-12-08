import unittest, tempfile, subprocess, os, ssl, threading, urllib.request, urllib.error, time, uuid, json
import cv2,numpy as np
from edge.main import State,SecureServer,Handler,tls_context
class TLS(unittest.TestCase):
    def test_authenticated_upload_and_replay(self):
        root=os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(['bash',root+'/security/provision.sh','BEL-CAM-001','BEL-CAM-002'],cwd=d,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            p=lambda n:d+'/pki/'+n
            with open('config/edge.json') as f: cfg=json.load(f)
            cfg['database']=d+'/edge.db'; state=State(cfg,lambda im:[])
            server=SecureServer(('127.0.0.1',0),Handler); server.context=tls_context(p('edge.crt'),p('edge.key'),p('camera-ca.crt')); server.state=state
            thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
            try:
                url='https://localhost:%d/frame'%server.server_port
                frame=cv2.imencode('.jpg',np.zeros((480,640,3),np.uint8))[1].tobytes(); req=urllib.request.Request(url,data=frame,headers={'Content-Type':'image/jpeg','X-Frame-ID':str(uuid.uuid4()),'X-Capture-Time':str(time.time())},method='POST')
                ctx=ssl.create_default_context(cafile=p('camera-ca.crt'))
                with self.assertRaises((urllib.error.URLError,OSError)): urllib.request.urlopen(req,context=ctx,timeout=3)
                ctx.load_cert_chain(p('BEL-CAM-002.crt'),p('BEL-CAM-002.key'))
                with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(req,context=ctx,timeout=3)
                self.assertEqual(e.exception.code,403)
                ctx.load_cert_chain(p('BEL-CAM-001.crt'),p('BEL-CAM-001.key'))
                with urllib.request.urlopen(req,context=ctx,timeout=3) as r: self.assertEqual(r.status,200)
                with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(req,context=ctx,timeout=3)
                self.assertEqual(e.exception.code,409)
            finally: server.shutdown(); server.server_close(); state.db.close()
