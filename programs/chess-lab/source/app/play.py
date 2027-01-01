from http.server import HTTPServer,BaseHTTPRequestHandler
from lab import *
import webbrowser
w=np.array(json.loads(pathlib.Path('weights.json').read_text()))
from coach import describe, status, snapshot, review

from opponent import distribution,sample_move

def state(data):
    b=c.Board()
    for m in data['history']:
        if not b.parse_uci(m): raise ValueError("null move")
        b.push_uci(m)
    msg=''
    if data.get('preview') or data.get('ai'):
        if b.turn or status(b):
            if data.get('preview'): return []
        else:
            pool=distribution(b,w,data.get('level','medium'),data.get('style','balanced'))
            if data.get('preview'):
                return [dict(move=m.uci(),label=describe(b,m),prob=p,kind=kind)
                        for m,p,kind in pool[:3]]
            m,prob,kind=sample_move(pool)
            msg=f'{describe(b,m)} · {kind} · {prob:.1%}' 
            b.push(m)
    now=snapshot(b)
    hints,best=review(b,now) if b.turn and not now['end'] else ({},'')
    return dict(history=[m.uci() for m in b.move_stack],now=now,msg=msg,hints=hints,best=best)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!='/': return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(pathlib.Path('index.html').read_bytes())
    def do_POST(self):
        if self.path!='/play' or self.headers.get('Content-Type')!='application/json': return self.send_error(400)
        try:
            data=json.loads(self.rfile.read(min(16000,int(self.headers['Content-Length']))))
            result=json.dumps(state(data)).encode()
        except (ValueError,KeyError,TypeError): return self.send_error(400)
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.end_headers()
        self.wfile.write(result)
if __name__=='__main__':
    with HTTPServer(('127.0.0.1',0),Handler) as server:
        url='http://127.0.0.1:'+str(server.server_port)+'/'
        print(url,flush=True)
        webbrowser.open(url)
        server.serve_forever()

