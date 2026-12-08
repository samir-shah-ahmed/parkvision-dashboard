import argparse, json, sqlite3, math
from edge.main import SecureServer, Handler, tls_context, identity
class Backend(Handler):
    def do_POST(self):
        if identity(self.connection)!=self.server.device: return self.reply(403)
        if self.path!='/parking' or self.headers.get('Content-Type')!='application/json': return self.reply(415)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=16384: return self.reply(413)
            p=json.loads(self.rfile.read(n)); keys={'update_id','lot_id','timestamp','vehicles_detected','estimated_available_spaces','unknown_cameras','total_cameras'}
            if set(p)!=keys or p['lot_id']!=self.server.lot or not math.isfinite(p['timestamp']): return self.reply(400)
            if any(type(p[k]) is not int or p[k]<0 for k in ('vehicles_detected','estimated_available_spaces','total_cameras')): return self.reply(400)
            if not isinstance(p['unknown_cameras'],list) or any(not isinstance(x,str) or len(x)>80 for x in p['unknown_cameras']): return self.reply(400)
            self.server.db.execute('INSERT OR REPLACE INTO latest SELECT ?,?,? WHERE NOT EXISTS (SELECT 1 FROM latest WHERE lot=? AND stamp>=?)',(p['lot_id'],p['timestamp'],json.dumps(p),p['lot_id'],p['timestamp'])); self.server.db.commit(); self.reply(200,{'accepted':True})
        except (ValueError,TypeError,KeyError): self.reply(400)
    def do_GET(self):
        if identity(self.connection)!=self.server.device: return self.reply(403)
        if self.path!='/parking': return self.reply(404)
        row=self.server.db.execute('SELECT payload FROM latest WHERE lot=?',(self.server.lot,)).fetchone(); self.reply(200,json.loads(row[0]) if row else {'status':'unknown'})
def main():
    p=argparse.ArgumentParser(); p.add_argument('--config',default='config/backend.json'); a=p.parse_args(); c=json.load(open(a.config)); s=SecureServer((c['bind'],c['port']),Backend); s.context=tls_context(c['cert'],c['key'],c['ca']); s.device=c['device']; s.lot=c['lot']; s.db=sqlite3.connect(c['database']); s.db.execute('CREATE TABLE IF NOT EXISTS latest(lot TEXT PRIMARY KEY, stamp REAL, payload TEXT)'); s.serve_forever()
if __name__=='__main__': main()
