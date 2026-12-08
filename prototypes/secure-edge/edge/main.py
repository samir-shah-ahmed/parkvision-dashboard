import argparse, json, ssl, time, sqlite3, threading, urllib.request, re, uuid
from http.server import HTTPServer, BaseHTTPRequestHandler
import cv2
import numpy as np
from edge.occupancy import estimate
from edge.detector import Detector

def check_jpeg(data,resolution):
    # Read JPEG SOF dimensions before allocating decoded pixels.
    if data[:2]!=b'\xff\xd8': raise ValueError('JPEG required')
    i=2
    while i+4<=len(data):
        if data[i]!=255: break
        while i<len(data) and data[i]==255: i+=1
        if i+2>=len(data): break
        marker=data[i]; i+=1
        if marker in (0xDA,0xD9): break
        length=int.from_bytes(data[i:i+2],'big')
        if length<2 or i+length>len(data): break
        if marker in (0xC0,0xC1,0xC2):
            if length<8: break
            h=int.from_bytes(data[i+3:i+5],'big'); w=int.from_bytes(data[i+5:i+7],'big')
            if [w,h]!=resolution: raise ValueError('JPEG dimensions rejected')
            return
        i+=length
    raise ValueError('Missing JPEG dimensions')

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

class State:
    def __init__(self,cfg,detector):
        self.cfg=cfg; self.detector=detector; self.zones={}; self.last={}; self.lock=threading.Lock()
        self.db=sqlite3.connect(cfg['database'],check_same_thread=False)
        self.db.execute('CREATE TABLE IF NOT EXISTS pending (id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL)'); self.db.commit()
    def update(self,camera,body,seq):
        image=None
        try:
            check_jpeg(body,self.cfg['cameras'][camera]['resolution'])
            image=cv2.imdecode(np.frombuffer(body,dtype=np.uint8),cv2.IMREAD_COLOR)
            if image is None: raise ValueError('Bad JPEG')
            result=estimate(self.detector(image),self.cfg['cameras'][camera],image.shape)
            with self.lock:
                self.zones[camera]=(time.monotonic(),result); self._snapshot(); self.last[(camera,seq)]=time.monotonic()
        finally:
            if image is not None: image.fill(0)
            body[:]=b'\0'*len(body)
    def _snapshot(self):
        fresh={k:v[1] for k,v in self.zones.items() if time.monotonic()-v[0]<=self.cfg['stale_seconds']}
        payload={'update_id':str(uuid.uuid4()),'lot_id':self.cfg['lot_id'],'timestamp':time.time(),'vehicles_detected':sum(v['vehicles'] for v in fresh.values()),'estimated_available_spaces':sum(v['available'] for v in fresh.values()),'unknown_cameras':sorted(set(self.cfg['cameras'])-set(fresh)),'total_cameras':len(self.cfg['cameras'])}
        self.db.execute('INSERT OR REPLACE INTO pending VALUES (1,?)',(json.dumps(payload),)); self.db.commit()
    def sync(self):
        ctx=ssl.create_default_context(cafile=self.cfg['server_ca']); ctx.options |= ssl.OP_NO_TLSv1 | ssl.OP_NO_TLSv1_1
        ctx.load_cert_chain(self.cfg['server_client_cert'],self.cfg['server_client_key'])
        if not self.cfg['server_url'].startswith('https://'): raise ValueError('HTTPS required')
        opener=urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx),NoRedirect())
        while True:
            try:
                with self.lock:
                    row=self.db.execute('SELECT payload FROM pending WHERE id=1').fetchone()
                if row:
                    req=urllib.request.Request(self.cfg['server_url'],data=row[0].encode(),headers={'Content-Type':'application/json'},method='POST')
                    with opener.open(req,timeout=5) as response: response.read(1024)
                    with self.lock: self.db.execute('DELETE FROM pending WHERE payload=?',(row[0],)); self.db.commit()
            except Exception as e: print('Sync unavailable:',type(e).__name__,flush=True)
            time.sleep(2)
    def refresh(self):
        while True:
            with self.lock: self._snapshot()
            time.sleep(10)

def tls_context(cert,key,ca):
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS); ctx.options |= ssl.OP_NO_TLSv1 | ssl.OP_NO_TLSv1_1; ctx.load_cert_chain(cert,key); ctx.load_verify_locations(ca); ctx.verify_mode=ssl.CERT_REQUIRED; return ctx

def identity(sock):
    return next((v for group in sock.getpeercert()['subject'] for k,v in group if k=='commonName'),None)

class SecureServer(HTTPServer):
    def get_request(self):
        sock,addr=super().get_request(); sock.settimeout(5)
        try: return self.context.wrap_socket(sock,server_side=True),addr
        except Exception: sock.close(); raise

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,code,payload=None):
        data=json.dumps(payload or {}).encode(); self.send_response(code); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_POST(self):
        state=self.server.state; camera=identity(self.connection); body=None
        try:
            if camera not in state.cfg['cameras']: return self.reply(403)
            if self.headers.get('Transfer-Encoding'): return self.reply(400)
            if self.path!='/frame' or self.headers.get('Content-Type')!='image/jpeg': return self.reply(415)
            length=int(self.headers.get('Content-Length','0')); seq=self.headers.get('X-Frame-ID',''); stamp=float(self.headers.get('X-Capture-Time','0'))
            if not re.fullmatch('[A-Za-z0-9-]{1,80}',seq) or not abs(time.time()-stamp)<30: return self.reply(400)
            state.last={k:v for k,v in state.last.items() if time.monotonic()-v<65}
            if (camera,seq) in state.last: return self.reply(409)
            if len(state.last)>=10000: return self.reply(503)
            if not 0<length<=state.cfg.get('max_jpeg_bytes',500000): return self.reply(413)
            body=bytearray(length); view=memoryview(body); offset=0
            while offset<length:
                n=self.rfile.readinto(view[offset:]);
                if not n: raise ValueError('Truncated')
                offset+=n
            if body[:2]!=b'\xff\xd8': return self.reply(400)
            state.update(camera,body,seq); self.reply(200,{'accepted':True})
        except (ValueError,cv2.error,TimeoutError): self.reply(400)
        except Exception as e: print('Processing error:',type(e).__name__,flush=True); self.reply(503)
        finally:
            if body is not None: body[:]=b'\0'*len(body)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--config',default='config/edge.json'); args=p.parse_args()
    with open(args.config) as f: cfg=json.load(f)
    state=State(cfg,Detector(cfg.get('model'),cfg.get('engine')))
    for fn in (state.sync,state.refresh): threading.Thread(target=fn,daemon=True).start()
    server=SecureServer((cfg['bind'],cfg['port']),Handler); server.context=tls_context(cfg['cert'],cfg['key'],cfg['camera_ca']); server.state=state; server.serve_forever()
if __name__=='__main__': main()
