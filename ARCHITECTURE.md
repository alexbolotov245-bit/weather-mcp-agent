# Архитектура и контракты v1

## Границы

| Процесс | Ответственность | Вход и выход |
|---|---|---|
| Gateway app.main | HTML, HTTP для браузера | POST /v1/chat |
| Agent services.agent | История, определение города, выбор инструментов по списку и схеме, русский ответ | POST /v1/chat |
| Weather services.weather | MCP transport, проверка плана, вызовы и журнал | GET /v1/tools, POST /v1/weather |
| Удалённый MCP | Геокодирование и погода | JSON-RPC initialize, tools/list, tools/call |

Gateway не обращается к MCP. Agent не знает транспорт MCP. Weather не хранит историю. Каждый процесс имеет GET /health. Все адреса по умолчанию доступны на 127.0.0.1.

## Обмен

Браузер → Gateway → Agent

    {"messages":[{"role":"user","content":"Какая сейчас погода в Екатеринбурге?"}]}

Agent → Weather после GET /v1/tools

    {"city":"Екатеринбург","tools":{"geocode":"geocode_location","weather":"get_weather_forecast"}}

Weather → MCP: геокодирование имени Yekaterinburg, затем прогноз по полученным координатам. Ответ Weather содержит weather, place и logs. При ошибке содержит error и logs.

Agent → Gateway → браузер

    {"answer":"Екатеринбург: -5.1 °C, пасмурно, ветер 3.81 м/с.","logs":[{"tool":"geocode_location","city":"Екатеринбург","arguments":{"name":"Yekaterinburg","count":1},"result":{"results":[]}}]}

Пример сокращён для чтения. Полный реальный журнал находится в evidence/scenario.json. При втором вопросе браузер добавляет предыдущий ответ и новый вопрос в messages. Агент выбирает Казань и выполняет новый запрос. Погодный ответ не генерируется моделью.

## Ошибки

При недоступности MCP адаптер возвращает error. При ошибке инструмента запись журнала содержит error вместо result. Агент сообщает о невозможности получить погоду. HTTP 502 используется для сбоя межсервисного транспорта. Секреты LLM в журнал не передаются.

## Конфигурация

WEATHER_URL и AGENT_URL задают адреса внутренних сервисов для вызывающих процессов. PORT меняет порт отдельного процесса. MCP_URL задаёт адрес удалённого MCP для адаптера.
