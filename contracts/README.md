# Контракты

Канонический HTTP-контракт v1 находится в [api-v1.json](api-v1.json), формат OpenAPI 3.0.3. Генератор схемы — scripts/build_contract.py. При изменении обмена обновляйте генератор, схему и тесты совместно.

- Gateway и Agent принимают POST /v1/chat.
- Weather принимает POST /v1/weather и отдаёт GET /v1/tools.
- GET /health доступен в каждом процессе.

Пример запроса к Weather

    {"city":"Казань","tools":{"geocode":"geocode_location","weather":"get_weather_forecast"}}

Пример ответа при ошибке

    {"logs":[],"error":"Удалённый MCP недоступен"}

## Удалённый MCP

Weather выступает клиентом https://weather.chukai.io/mcp по Streamable HTTP. Он выполняет initialize, notifications/initialized, tools/list и tools/call. Выбор инструмента делает Agent по списку и обязательным полям схем. Внешние схемы принадлежат серверу и запрашиваются при работе. Снимок находится в evidence/mcp-discovery.json. Для текущей погоды используются geocode_location и get_weather_forecast. Полные примеры результатов находятся в evidence/scenario.json.

## События выполнения

Gateway принимает POST /v1/events и выдаёт GET /v1/trace/{id}. Поле trace_id передаётся вместе с запросом. Браузер опрашивает события каждые 500 мс. Подсветка показывает получателя последнего наблюдаемого события во время запроса. Короткие этапы могут завершиться между опросами. События хранятся в памяти до пяти минут. Open-Meteo показан как ожидаемый внутренний шаг удалённого MCP.

Агент передаёт Weather поле english_candidates с английскими именами GeoNames и координатами для проверки идентичности. Weather вызывает geocode_location для каждого уникального имени и проверяет координаты ответа. Для прогноза используются координаты из MCP.
