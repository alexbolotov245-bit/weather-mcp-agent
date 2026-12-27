import json
from pathlib import Path
S={"type":"string"}
def ref(n): return {"$ref":"#/components/schemas/"+n}
def obj(props,required=None):
 return {"type":"object","properties":props,"required":list(props) if required is None else required}
def arr(item): return {"type":"array","items":item}
schemas={
 "Message":obj({"role":{"type":"string","enum":["user","assistant"]},"content":S}),
 "ChatRequest":obj({"messages":{**arr(ref("Message")),"minItems":1,"maxItems":100},"trace_id":S},["messages"]),
 "Log":obj({"tool":S,"city":S,"arguments":{"type":"object","additionalProperties":True},"result":{"type":"object","additionalProperties":True},"error":S},["tool","city"]),
 "ChatResponse":obj({"answer":S,"logs":arr(ref("Log"))}),
 "ToolPlan":obj({"geocode":{"type":"string","enum":["geocode_location"]},"weather":{"type":"string","enum":["get_weather_forecast"]}}),
 "WeatherRequest":obj({"city":{**S,"minLength":1,"maxLength":100},"tools":ref("ToolPlan"),"trace_id":S,"english_candidates":arr(ref("EnglishCandidate"))},["city","tools","english_candidates"]),
 "WeatherResponse":obj({"logs":arr(ref("Log")),"weather":{"type":"object","additionalProperties":True},"place":{"type":"object","additionalProperties":True},"error":S},["logs"]),
 "McpTool":obj({"name":S,"description":S,"inputSchema":{"type":"object","additionalProperties":True}},["name","inputSchema"]),
 "ToolList":obj({"tools":arr(ref("McpTool"))}),
 "Health":obj({"status":S,"version":S}),
 "Error":obj({"error":S})
}
def response(schema): return {"description":"JSON response","content":{"application/json":{"schema":ref(schema)}}}
def get(schema): return {"responses":{"200":response(schema),"502":response("Error")}}
def post(req,res):
 return {"requestBody":{"required":True,"content":{"application/json":{"schema":ref(req)}}},"responses":{"200":response(res),"413":response("Error"),"502":response("Error")}}
doc={"openapi":"3.0.3","info":{"title":"Weather Chat internal HTTP API","version":"1.0.0","description":"Gateway and Agent share chat contract. Weather provides tools and weather endpoints. Health is implemented by all services."},"paths":{"/health":{"get":get("Health")},"/v1/chat":{"post":post("ChatRequest","ChatResponse")},"/v1/tools":{"get":get("ToolList")},"/v1/weather":{"post":post("WeatherRequest","WeatherResponse")}},"components":{"schemas":schemas}}
schemas.update({
 "EnglishCandidate":obj({"name":S,"latitude":{"type":"number"},"longitude":{"type":"number"}}),
 "TraceEvent":obj({"source":S,"target":S,"detail":S}),
 "TraceSubmission":obj({"id":S,"source":S,"target":S,"detail":S}),
 "TraceList":obj({"events":arr(ref("TraceEvent"))}),
 "Ack":obj({"ok":{"type":"boolean"}})
})
doc["paths"]["/v1/events"]={"post":post("TraceSubmission","Ack")}
doc["paths"]["/v1/trace/{id}"]={"get":{**get("TraceList"),"parameters":[{"name":"id","in":"path","required":True,"schema":S}]}}
Path("contracts/api-v1.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
