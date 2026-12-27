import urllib.request, json
URL="https://weather.chukai.io/mcp"
class Client:
 def __init__(self,url=URL):
  self.url=url
  self.session=None
 def send(self,method,params=None,id=None):
  body={"jsonrpc":"2.0","method":method}
  if params is not None: body["params"]=params
  if id is not None: body["id"]=id
  headers={"Content-Type":"application/json","Accept":"application/json, text/event-stream"}
  if self.session: headers["Mcp-Session-Id"]=self.session
  headers["MCP-Protocol-Version"]="2025-03-26"
  req=urllib.request.Request(self.url,json.dumps(body).encode(),headers)
  with urllib.request.urlopen(req,timeout=20) as r:
   self.session=r.headers.get("Mcp-Session-Id",self.session)
   raw=r.read().decode()
   if not raw: return None
   if "text/event-stream" in r.headers.get("Content-Type",""):
    for line in raw.splitlines():
     if line.startswith("data:"):
      obj=json.loads(line[5:].strip())
      if obj.get("id")==id: return obj
    raise RuntimeError("Нет ответа MCP")
   return json.loads(raw)
 def init(self):
  result=self.send("initialize",{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"weather-client","version":"1.0"}},1)
  self.send("notifications/initialized")
  return result
 def tools(self): return self.send("tools/list",{},2)
if __name__=="__main__":
 c=Client()
 print(json.dumps({"initialize":c.init(),"tools":c.tools()},ensure_ascii=False,indent=2))
