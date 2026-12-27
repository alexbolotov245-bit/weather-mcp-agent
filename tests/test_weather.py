import unittest
from unittest.mock import patch,MagicMock
from services.agent import city_from,respond,format_weather
from services.weather import Weather,unpack

class Tests(unittest.TestCase):
 def test_context(self):
  self.assertEqual(city_from([{"role":"user","content":"Какая погода в Екатеринбурге?"},{"role":"assistant","content":"Ответ"},{"role":"user","content":"А в Казани?"}]),"Казань")
  self.assertEqual(city_from([{"role":"user","content":"Погода в Казани?"},{"role":"user","content":"А там?"}]),"Казань")
 @patch("services.agent.plan",return_value="Казань")
 @patch("services.agent.select_tools",side_effect=OSError())
 def test_offline(self,*args):
  r=respond([{"role":"user","content":"А в Казани?"}])
  self.assertIn("Не удалось",r["answer"])
  self.assertIn("error",r["logs"][0])
 def test_tool_error(self):
  with self.assertRaises(ValueError): unpack({"result":{"isError":True}})
 def test_missing_data(self):
  with self.assertRaises(ValueError): format_weather({"weather":{}},"Казань")
 def test_format(self):
  self.assertEqual(format_weather({"weather":{"current_weather":{"temperature":0,"weathercode":0,"windspeed":2}}},"Казань"),"Казань: 0 °C, ясно, ветер 2 м/с.")
 @patch("services.weather.Client",side_effect=OSError())
 def test_mcp_offline(self,_):
  h=Weather.__new__(Weather)
  r=h.handle_request("/v1/weather",{"city":"Казань"})
  self.assertIn("недоступен",r["error"])
