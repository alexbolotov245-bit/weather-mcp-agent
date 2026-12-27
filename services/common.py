import json, urllib.request, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def post(url, data, headers=None, timeout=60):
 req=urllib.request.Request(url,json.dumps(data,ensure_ascii=False).encode(),{"Content-Type":"application/json",**(headers or {})})
 with urllib.request.urlopen(req,timeout=timeout) as r: return json.load(r)

def trace(trace_id, source, target, detail):
 if not trace_id: return
 try:
  post(os.getenv("TRACE_URL","http://127.0.0.1:8100").rstrip("/")+"/v1/events",
       {"id":trace_id,"source":source,"target":target,"detail":detail},timeout=2)
 except Exception: pass

class Handler(BaseHTTPRequestHandler):
 def reply(self,status,data,ctype="application/json; charset=utf-8"):
  print(json.dumps({"service":self.__class__.__name__,"method":self.command,"path":self.path.split("?")[0],"status":status}),flush=True)
  body=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False).encode()
  self.send_response(status); self.send_header("Content-Type",ctype); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
 def do_GET(self):
  if self.path=="/health": self.reply(200,{"status":"ok","version":"v1"})
  else: self.reply(404,{"error":"Not found"})
 def do_POST(self):
  try:
   n=int(self.headers.get("Content-Length",0))
   if n>100000: return self.reply(413,{"error":"Request too large"})
   data=json.loads(self.rfile.read(n))
   result=self.handle_request(self.path,data)
   self.reply(200,result)
  except Exception as e:
   self.reply(502,{"error":str(e) if isinstance(e,ValueError) else "Сервис недоступен или запрос не выполнен"})
 def log_message(self,*args): pass

def serve(handler,port):
 ThreadingHTTPServer((os.getenv("HOST","127.0.0.1"),int(os.getenv("PORT",port))),handler).serve_forever()
