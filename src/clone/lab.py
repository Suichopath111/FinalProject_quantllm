"""静态单文件打包及本机只读服务。"""
import json
from lab_data import D,T,case,dump
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import sys

def read(name):
    return json.loads((D/(name+'.json')).read_text(encoding='utf8'))

index=read('index')
samples=read('samples')
def render(local):
    keys=list(samples)+([k for k in index if k not in samples] if local else [])
    data=dict(local=local,index={k:index[k] for k in keys},cases={} if local else samples,**read('summary'))
    return Path(__file__).with_name('lab.html').read_text(encoding='utf8').replace('__DATA__',dump(data))
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        key=self.path[6:]
        if self.path=='/':
            data,mime=self.server.page,'text/html'
        elif self.path.startswith('/case/') and key in index:
            data,mime=dump(case(key)),'application/json'
        else:
            return self.send_error(404)
        b=data.encode('utf8')
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(b)))
        self.end_headers()
        self.wfile.write(b)
def make_server(port=8726):
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    server.page=render(True)
    return server

if __name__=='__main__':
    if '--serve' in sys.argv:
        server=make_server()
        print('http://127.0.0.1:8726/',flush=True)
        server.serve_forever()
    else:
        (T/'lab.html').write_text(render(False),encoding='utf8')

