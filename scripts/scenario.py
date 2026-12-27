import subprocess,sys,time,json,urllib.request,os
from pathlib import Path
from services.common import post
mods=["services.weather","services.agent","app.main"]
ps=[subprocess.Popen([sys.executable,"-m",m],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) for m in mods]
try:
 for i in range(40):
  try:
   urllib.request.urlopen("http://127.0.0.1:8100/health",timeout=1).close()
   break
  except OSError: time.sleep(.25)
 messages=[]; records=[]
 for q in ["Какая сейчас погода в Екатеринбурге?","А в Казани?"]:
  messages.append({"role":"user","content":q})
  r=post("http://127.0.0.1:8100/v1/chat",{"messages":messages})
  records.append({"question":q,**r})
  messages.append({"role":"assistant","content":r["answer"]})
 Path("evidence/scenario.json").write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding="utf-8")
 for r in records: print(r["question"],r["answer"],[x["tool"] for x in r["logs"]])
 assert all(any(x["tool"]=="get_weather_forecast" and "result" in x for x in r["logs"]) for r in records)
 assert records[0]["logs"][-1]["arguments"]!=records[1]["logs"][-1]["arguments"]
finally:
 for p in ps: p.terminate()
