import json, os
from scripts.mcp_probe import Client
from services.common import Handler,serve,trace
from services.locations import normalize_city,choose,verified_results

def unpack(response):
 if not response or "error" in response: raise ValueError("Ошибка протокола MCP")
 result=response["result"]
 if result.get("isError"): raise ValueError("Инструмент MCP вернул ошибку")
 for item in result.get("content",[]):
  if item.get("type")=="text":
   try: return json.loads(item["text"])
   except json.JSONDecodeError: raise ValueError("Некорректный ответ инструмента")
 raise ValueError("Пустой ответ инструмента")

class Weather(Handler):
 def do_GET(self):
  if self.path=="/v1/tools":
   try:
    c=Client(os.getenv("MCP_URL","https://weather.chukai.io/mcp")); c.init()
    self.reply(200,{"tools":c.tools()["result"]["tools"]})
   except Exception: self.reply(502,{"error":"Удалённый MCP недоступен"})
  else: super().do_GET()

 def handle_request(self,path,data):
  if path!="/v1/weather": raise ValueError("Неизвестный маршрут")
  city=data.get("city","").strip()
  if not city or len(city)>100: raise ValueError("Некорректный город")
  logs=[]
  ident=data.get("trace_id")
  try:
   c=Client(os.getenv("MCP_URL","https://weather.chukai.io/mcp"))
   init=c.init()
   if not init or "error" in init: raise ValueError("Ошибка инициализации MCP")
   listing=c.tools()
   available={t["name"] for t in listing["result"]["tools"]}
   def call(name,args):
    entry={"tool":name,"city":city,"arguments":args}; logs.append(entry)
    try:
     if name not in available: raise ValueError("Инструмент отсутствует")
     trace(ident,"Weather Adapter","MCP","Вызов "+name+" для "+city)
     value=unpack(c.send("tools/call",{"name":name,"arguments":args},len(logs)+10))
     entry["result"]=value
     trace(ident,"MCP","Weather Adapter","Получен результат "+name)
     return value
    except Exception:
     trace(ident,"MCP","Ошибка","Не удалось выполнить "+name)
     entry["error"]="Ошибка вызова MCP"; raise
   normalized,region=normalize_city(city)
   references=data.get("english_candidates",[])
   if not references or len(references)>8: raise ValueError("Нет подтверждённого английского названия")
   names=data.get("tools",{})
   if names.get("geocode")!="geocode_location" or names.get("weather")!="get_weather_forecast":
    raise ValueError("Неподдерживаемый план инструментов")
   results=[]
   for query in dict.fromkeys(r["name"] for r in references):
    geo=call(names["geocode"],{"name":query,"count":20,"language":"ru"})
    results.extend(verified_results(geo.get("results"),references))
   place=choose(normalized,region,results)
   weather=call(names["weather"],{"latitude":place["latitude"],"longitude":place["longitude"],"current_weather":True,"forecast_days":1,"wind_speed_unit":"ms","timezone":"auto"})
   return {"logs":logs,"weather":weather,"place":place}
  except Exception as e:
   return {"logs":logs,"error":str(e) if isinstance(e,ValueError) else "Удалённый MCP недоступен"}
if __name__=="__main__": serve(Weather,8101)
