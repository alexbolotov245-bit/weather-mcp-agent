import os, re, json, urllib.request
from services.common import Handler,serve,post,trace
from services.locations import normalize_city,english_candidates,split_location

def city_from(messages):
 text=messages[-1]["content"].strip()
 if re.search(r"\b(там|там же|в этом городе)\b",text):
  return next((c for m in reversed(messages[:-1]) if m["role"]=="user" and (c:=city_from([m]))),None)
 m=re.search(r"\b(?:в|во|для)\s+([а-яёa-z][а-яёa-z ,\-]*)(?=[?!.,;]|$)",text,re.I)
 if m:
  location=re.sub(r"\s+(?:сегодня|сейчас|завтра|пожалуйста)$","",m.group(1).strip(),flags=re.I)
  if location.lower() in ("этом городе","том городе"): return None
  city,region=normalize_city(location)
  return city.title()+((", "+region) if region else "")
 return None

def plan(messages):
 key=os.getenv("LLM_API_KEY")
 if key:
  base=os.getenv("LLM_BASE_URL","https://api.openai.com/v1").rstrip("/")
  payload={"model":os.getenv("LLM_MODEL","gpt-4o-mini"),"messages":[{"role":"system","content":"Определи город из последнего вопроса с учетом истории. Верни JSON {\"city\": \"название города в именительном падеже\"} или {\"city\":null} если город неизвестен. Только погода."}]+messages,"response_format":{"type":"json_object"}}
  result=post(base+"/chat/completions",payload,{"Authorization":"Bearer "+key})
  return json.loads(result["choices"][0]["message"]["content"]).get("city")
 return city_from(messages)

def condition(code):
 if code==0: return "ясно"
 if code in (1,2,3): return {1:"преимущественно ясно",2:"переменная облачность",3:"пасмурно"}[code]
 if code in (45,48): return "туман"
 if code in (51,53,55,56,57): return "морось"
 if code in (61,63,65,66,67,80,81,82): return "дождь"
 if code in (71,73,75,77,85,86): return "снег"
 if code in (95,96,99): return "гроза"
 return None

def format_weather(data,city):
 w=data["weather"]
 cur=w.get("current_weather") or w.get("current") or {}
 temp=cur.get("temperature",cur.get("temperature_2m"))
 if temp is None: raise ValueError("В ответе MCP нет текущей температуры")
 place=data.get("place") or {}
 labels=list(dict.fromkeys(str(place[k]) for k in ("admin1","country") if place.get(k) and str(place[k]).casefold()!=city.casefold()))
 title=city+(" ("+", ".join(labels)+")" if labels else "")
 parts=[f"{title}: {temp} °C"]
 cond=condition(cur.get("weathercode",cur.get("weather_code")))
 if cond: parts.append(cond)
 wind=cur.get("windspeed",cur.get("wind_speed_10m"))
 if wind is not None: parts.append(f"ветер {wind} м/с")
 return ", ".join(parts)+"."

def select_tools():
 url=os.getenv("WEATHER_URL","http://127.0.0.1:8101")
 with urllib.request.urlopen(url+"/v1/tools",timeout=30) as r: tools=json.load(r)["tools"]
 schemas={t["name"]:t["inputSchema"] for t in tools}
 # Current-weather intent requires coordinates, resolved by geocoding.
 for name,required in [("geocode_location",{"name"}),("get_weather_forecast",{"latitude","longitude"})]:
  if not required.issubset(schemas.get(name,{}).get("properties",{})):
   raise ValueError("Нет подходящего инструмента MCP")
 return {"geocode":"geocode_location","weather":"get_weather_forecast"}

def respond(messages,trace_id=None):
 if not messages or len(messages)>100 or any(m.get("role") not in ("user","assistant") or not isinstance(m.get("content"),str) for m in messages): raise ValueError("Некорректная история")
 if messages[-1]["role"]!="user": raise ValueError("Ожидается вопрос")
 trace(trace_id,"Gateway","Агент","Агент определяет город")
 city=plan(messages)
 if not city: return {"answer":"Укажите город, пожалуйста.","logs":[]}
 normalized,region=normalize_city(city)
 city=normalized.title()+((", "+region) if region else "")
 try:
  english=english_candidates(normalized,region)
  trace(trace_id,"Агент","Weather Adapter","Запрос списка инструментов")
  tools=select_tools()
  trace(trace_id,"Агент","Weather Adapter","Передаёт план для города "+city)
  data=post(os.getenv("WEATHER_URL","http://127.0.0.1:8101")+"/v1/weather",{"city":city,"tools":tools,"trace_id":trace_id,"english_candidates":english},timeout=180)
  trace(trace_id,"Weather Adapter","Агент","Получен ответ адаптера")
  if data.get("error"): return {"answer":"Не удалось получить погоду. "+data["error"]+".","logs":data.get("logs",[])}
  return {"answer":format_weather(data,city),"logs":data["logs"]}
 except ValueError as e:
  return {"answer":"Уточните город. "+str(e),"logs":[]}
 except Exception:
  trace(trace_id,"Агент","Ошибка","Сбой обращения к сервису или обработки ответа")
  return {"answer":"Не удалось получить актуальную погоду. Проверьте доступность сервиса.","logs":[{"tool":"weather-service","city":city,"error":"Ошибка сервиса или ответа"}]}

class Agent(Handler):
 def handle_request(self,path,data):
  if path!="/v1/chat": raise ValueError("Неизвестный маршрут")
  return respond(data["messages"],data.get("trace_id"))
if __name__=="__main__": serve(Agent,8102)
