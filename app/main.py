import os, threading, time, re
from pathlib import Path
from services.common import Handler,serve,post
events={}
lock=threading.Lock()
def record(data):
 ident=data.get("id","")
 if not isinstance(ident,str) or not re.fullmatch(r"[a-zA-Z0-9-]{1,80}",ident): return
 with lock:
  now=time.time()
  for key in list(events):
   if now-events[key][0]>300: del events[key]
  if len(events)>=1000 and ident not in events: del events[next(iter(events))]
  if ident not in events: events[ident]=(now,[])
  if len(events[ident][1])<100:
   events[ident][1].append({k:str(data.get(k,""))[:500] for k in ("source","target","detail")})
class Gateway(Handler):
 def do_GET(self):
  if self.path.startswith("/v1/trace/"):
   ident=self.path.removeprefix("/v1/trace/")
   with lock: items=list(events.get(ident,(0,[]))[1])
   self.reply(200,{"events":items})
  elif self.path=="/":
   self.reply(200,Path(__file__).with_name("index.html").read_bytes(),"text/html; charset=utf-8")
  else: super().do_GET()
 def handle_request(self,path,data):
  if path=="/v1/events":
   record(data)
   return {"ok":True}
  if path!="/v1/chat": raise ValueError("Неизвестный маршрут")
  ident=data.get("trace_id")
  record({"id":ident,"source":"Gateway","target":"Агент","detail":"Передаёт историю диалога"})
  try:
   result=post(os.getenv("AGENT_URL","http://127.0.0.1:8102")+"/v1/chat",data,timeout=120)
   record({"id":ident,"source":"Агент","target":"Gateway","detail":"Ответ получен"})
   record({"id":ident,"source":"Gateway","target":"Пользователь","detail":"Ответ отправляется браузеру"})
   return result
  except Exception:
   record({"id":ident,"source":"Gateway","target":"Ошибка","detail":"Агент недоступен"})
   raise
if __name__=="__main__": serve(Gateway,8100)
