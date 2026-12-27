import subprocess,sys,time
mods=["services.weather","services.agent","app.main"]
ps=[subprocess.Popen([sys.executable,"-m",m]) for m in mods]
try:
 print("Чат http://127.0.0.1:8100",flush=True)
 while all(p.poll() is None for p in ps): time.sleep(1)
except KeyboardInterrupt: pass
finally:
 for p in ps: p.terminate()
