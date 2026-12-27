import re
from difflib import SequenceMatcher
from functools import lru_cache
import pymorphy3
import geonamescache

morph=pymorphy3.MorphAnalyzer()

@lru_cache(maxsize=1)
def gazetteer():
 index={}
 for place in geonamescache.GeonamesCache().get_cities().values():
  for name in [place["name"],*place.get("alternatenames",[])]:
   key=name.casefold().replace("ё","е").strip()
   if key and (re.search("[а-я]",key) or name==place["name"]):
    index.setdefault(key,{})[place["geonameid"]]=place
 return index

def english_candidates(city,region=""):
 matches=gazetteer().get(city.casefold().replace("ё","е"),{})
 if not matches: raise ValueError("Нет английского названия в справочнике. Уточните название города")
 places=sorted(matches.values(),key=lambda p:p.get("population") or 0,reverse=True)
 if not region and len(places)>1:
  first,second=(p.get("population") or 0 for p in places[:2])
  if first>=100000 and second>0 and first>=10*second: places=places[:1]
 if len(places)>8:
  if not region: raise ValueError("Слишком много совпадений. Уточните регион")
  places=places[:8]
 return [{"name":p["name"],"latitude":p["latitude"],"longitude":p["longitude"]} for p in places]

def verified_results(results,references):
 # Coordinates from the gazetteer verify identity only. Forecasts use MCP coordinates.
 return [p for p in results if isinstance(p,dict) and isinstance(p.get("latitude"),(int,float))
         and isinstance(p.get("longitude"),(int,float)) and any(
          abs(p["latitude"]-r["latitude"])<.25 and abs(p["longitude"]-r["longitude"])<.25
          for r in references)]
LETTERS=dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
                 ["a","b","v","g","d","e","e","zh","z","i","y","k","l","m","n","o","p","r","s","t","u","f","kh","ts","ch","sh","shch","","y","","e","yu","ya"]))

@lru_cache(maxsize=2048)
def nominative(word):
 parses=morph.parse(word.lower())
 geo=[p for p in parses if "Geox" in p.tag and "sing" in p.tag]
 if geo: return geo[0].normal_form
 adj=[p for p in parses if p.tag.POS=="ADJF" and "sing" in p.tag]
 if adj: return adj[0].normal_form
 nouns=[p for p in parses if p.tag.POS=="NOUN" and "sing" in p.tag]
 return (nouns[0] if nouns else parses[0]).normal_form

def split_location(text):
 # Region is retained for disambiguation.
 parts=re.split(r",|\s+(?:(?:в|во)\s+)?(?=[а-яё-]+\s+(?:области|крае|республике|округе))",text.strip(),maxsplit=1,flags=re.I)
 return parts[0].strip(), parts[1].strip() if len(parts)>1 else ""

def normalize_city(text):
 city,region=split_location(text)
 words=re.findall(r"[а-яё]+|[a-z]+",city.lower())
 if not words: raise ValueError("Укажите название города")
 return " ".join(nominative(w) if re.search("[а-яё]",w) else w for w in words),region

def latin(text):
 text=text.lower().replace("ё","е")
 out=""
 for i,c in enumerate(text):
  if c=="е" and (i==0 or text[i-1] in " -"): out+="ye"
  else: out+=LETTERS.get(c,c)
 return re.sub("[^a-z0-9]","",out)

def query_name(city):
 # Common English exonyms are also returned by Open-Meteo.
 exonyms={"москва":"Moscow","санкт петербург":"Saint Petersburg","санкт-петербург":"Saint Petersburg"}
 if city in exonyms: return exonyms[city]
 words=[]
 for word in city.split():
  value="".join(LETTERS.get(c,c) for c in word)
  if word.startswith("е"): value="ye"+value[1:]
  words.append(value.capitalize())
 return " ".join(words)

def similarity(a,b):
 a,b=latin(a),latin(b)
 return SequenceMatcher(None,a,b).ratio() if a and b else 0

def region_match(region,place):
 if not region: return True
 words=re.findall(r"[а-яёa-z]+",region.lower())
 words=[w for w in words if w not in {"области","крае","республике","округе","область","край","республика"}]
 if not words: return False
 key=latin(nominative(words[0]))
 fields=[latin(str(place.get(k) or "")) for k in ("admin1","admin2","country","country_code")]
 return any(len(key)>=4 and (f.startswith(key[:max(4,len(key)-2)]) or SequenceMatcher(None,key,f).ratio()>=.78) for f in fields)

def choose(city,region,results):
 expected=query_name(city)
 ranked=[]
 for p in results or []:
  if not isinstance(p,dict) or not all(isinstance(p.get(k),(int,float)) for k in ("latitude","longitude")): continue
  if not region_match(region,p): continue
  name=p.get("name","")
  # Localized names preserve useful distinctions such as Казань / Kazan.
  exact_local=bool(re.search("[а-яё]",name.lower())) and name.lower().replace("ё","е")==city.lower().replace("ё","е")
  score=1.2 if exact_local else max(similarity(city,name),similarity(expected,name))
  if score>=.78: ranked.append((score,p))
 ranked.sort(key=lambda pair:pair[0],reverse=True)
 if not ranked: raise ValueError("Город не найден или название не совпадает. Уточните город и регион")
 best=ranked[0][0]
 candidates=[]
 for score,p in ranked:
  if best-score>.05: continue
  if not any(abs(p["latitude"]-q["latitude"])<.02 and abs(p["longitude"]-q["longitude"])<.02 for q in candidates): candidates.append(p)
 if len(candidates)>1:
  # Population breaks ties only among equally strong name matches.
  # Compare populations only when the leading name scores are equal.
  if all(abs(score-best)<1e-9 for score,p in ranked if best-score<=.05):
   by_population=sorted((p for p in candidates if isinstance(p.get("population"),(int,float)) and p["population"]>0),key=lambda p:p["population"],reverse=True)
   if len(by_population)>=2 and by_population[0]["population"]>=100000 and by_population[0]["population"]>=10*by_population[1]["population"]:
    return by_population[0]
  labels=[", ".join(str(p[k]) for k in ("name","admin1","country") if p.get(k)) for p in candidates[:5]]
  raise ValueError("Найдено несколько городов. Уточните регион: "+"; ".join(labels))
 return candidates[0]
