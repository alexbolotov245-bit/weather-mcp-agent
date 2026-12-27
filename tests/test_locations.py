import unittest
from services.locations import normalize_city,choose,query_name
from services.agent import city_from

class LocationTests(unittest.TestCase):
 def test_cases(self):
  for forms,expected in [(("Екатеринбург","Екатеринбурге"),"екатеринбург"),(("Казань","Казани"),"казань"),(("Москва","Москве"),"москва"),(("Томск","Томске"),"томск"),(("Самара","Самаре"),"самара"),(("Нижний Новгород","Нижнем Новгороде"),"нижний новгород")]:
   for form in forms:
    with self.subTest(form=form): self.assertEqual(normalize_city(form)[0],expected)
 def test_extract(self):
  self.assertEqual(city_from([{"role":"user","content":"Какая погода в Томске сейчас?"}]),"Томск")
  self.assertEqual(city_from([{"role":"user","content":"А в Кировске в Мурманской области?"}]),"Кировск, Мурманской области")
 def test_ambiguity(self):
  places=[{"name":"Кировск","admin1":"Мурманская область","country":"Россия","latitude":1,"longitude":2},{"name":"Кировск","admin1":"Ленинградская область","country":"Россия","latitude":3,"longitude":4}]
  with self.assertRaisesRegex(ValueError,"несколько"): choose("кировск","",places)
  self.assertEqual(choose("кировск","Мурманской области",places)["latitude"],1)
 def test_no_match(self):
  with self.assertRaisesRegex(ValueError,"не найден"): choose("томск","",[])
  with self.assertRaisesRegex(ValueError,"не найден"): choose("томск","",[{"name":"Париж","latitude":1,"longitude":2}])
 def test_local_name_preferred(self):
  places=[{"name":"Kazan","latitude":1,"longitude":2},{"name":"Казань","latitude":3,"longitude":4}]
  self.assertEqual(choose("казань","",places)["latitude"],3)
 def test_queries(self):
  self.assertEqual(query_name("екатеринбург"),"Yekaterinburg")

 def test_population_dominance(self):
  places=[{"name":"Москва","country":"Россия","population":10381222,"latitude":55,"longitude":37},{"name":"Москва","country":"США","population":25060,"latitude":46,"longitude":-117}]
  self.assertEqual(choose("москва","",places)["country"],"Россия")
  self.assertEqual(choose("москва","США",places)["country"],"США")
 def test_comparable_population(self):
  places=[{"name":"Кировск","population":30000,"latitude":1,"longitude":2},{"name":"Кировск","population":20000,"latitude":3,"longitude":4}]
  with self.assertRaisesRegex(ValueError,"несколько"): choose("кировск","",places)
 def test_population_never_overrides_name(self):
  places=[{"name":"Томск","population":500000,"latitude":1,"longitude":2},{"name":"Париж","population":2000000,"latitude":3,"longitude":4}]
  self.assertEqual(choose("томск","",places)["name"],"Томск")

 def test_english_exonyms(self):
  from services.locations import english_candidates
  for form,expected in [("Пекине","Beijing"),("Шанхае","Shanghai"),("Москве","Moscow")]:
   with self.subTest(form=form):
    city,region=normalize_city(form)
    self.assertEqual(english_candidates(city,region)[0]["name"],expected)
 def test_reference_validation(self):
  from services.locations import verified_results
  refs=[{"latitude":39.9,"longitude":116.4}]
  results=[{"name":"Пекин","latitude":39.91,"longitude":116.39},{"name":"Pekin","latitude":40.56,"longitude":-89.64}]
  self.assertEqual(verified_results(results,refs),results[:1])
 def test_unknown_exonym(self):
  from services.locations import english_candidates
  with self.assertRaises(ValueError): english_candidates("несуществующийгород")
