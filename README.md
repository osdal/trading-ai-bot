# Trading AI Bot

Бот для ручной торговли фьючерсами Binance + веб-дашборд с AI-разбором графика.
Один репозиторий для **free** и **paid** версий — они отличаются только числом торговых пар:

- **free** (эта версия) — одна торговая пара;
- **paid** — больше пар (добавляются файлы `bot/configs/live/config_<SYMBOL>.yaml`).

**Авто-трейда нет ни в free, ни в paid**: бот не открывает сделки по своим сигналам.
Доступны только:

- ручные заявки market/limit из дашборда (вы проверяете и отправляете ордер сами);
- AI-разбор скриншота графика: бесплатные провайдеры Gemini / OpenRouter / Groq
  или ручной путь «скриншот + промпт → Claude web → вставить ответ».

## Что понадобится

- Docker Desktop (Windows/macOS) или Docker Engine + `docker compose` v2 (Linux);
- `python3` (нужен установщику для правки YAML и `.env.live`);
- Binance Futures API key и secret (включите фьючерсы; вывод средств можно и нужно запретить);
- по желанию — ключ Gemini / OpenRouter / Groq для автоматического AI-разбора.

## Установка (free)

```bash
git clone https://github.com/osdal/trading-ai-bot.git
cd trading-ai-bot
chmod +x install.sh
./install.sh
```

На Windows запускайте из **Git Bash** или **WSL** (нужны bash и python3).

Установщик:

1. проверяет `docker`, `docker compose` и `python3`;
2. берёт пару из `bot/configs/live/` (в free она одна — BTCUSDT; если конфигов несколько, предложит выбрать);
3. применяет free-ограничения к выбранному конфигу: `auto_mode: false`, `trade_mode: manual`, `enabled_presets: []`; лишние конфиги (если появились) переносит в `bot/configs/disabled/`;
4. создаёт `.env.live` из `.env.live.example`, спрашивает Binance API key/secret (ввод secret скрыт) и по желанию `GEMINI_API_KEY`;
5. создаёт локальные env-файлы дашборда из шаблонов;
6. включает глобальный режим **«Ручной»** (`data/auto_mode_live.json`) — только он разрешает исполнение ручных заявок;
7. собирает и запускает стек: `docker compose up -d --build api-live dashboard-live`.

Первый запуск занимает несколько минут — Docker собирает образ.

## После установки

- API: http://localhost:5001
- Дашборд: http://localhost:5176
- База: `data/bot_live.db`, логи: `logs/`

Что сделать в дашборде:

1. Открыть http://localhost:5176.
2. Убедиться, что глобальный режим — **«Ручной: только разовые ручные входы»** (установщик ставит его сам).
3. Нажать **Start** у пары BTCUSDT, затем **Arm** — бот исполняет ручные заявки только когда
   он запущен и армирован (в live боты по умолчанию не армированы, `REQUIRE_ARM=true` в `.env.live`).
4. Создать ручную заявку в окне ручной торговли: направление, объём, SL/TP; при желании использовать AI-разбор.

Важно: если переключить глобальный режим на «Полуавтоматический» или «Авто»,
ручные заявки перестанут исполняться (а ожидающие — отменятся). Автотрейд в free отключён:
live-бот создаётся в режиме `relay-only` (свои сигналы не торгует), а конфиг — `manual`.
Arm можно снять кнопкой **Disarm** — бот перестанет открывать новые входы.

## AI-разбор графика

- В окне ручной заявки откройте блок «Автоматический API-разбор», выберите провайдера
  (Gemini / OpenRouter / Groq) и модель. Ключ можно ввести прямо в окне (хранится только в
  localStorage браузера) или положить в `.env.live`:
  `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `GROQ_API_KEY`.
- После правки `.env.live` перезапустите API: `docker compose restart api-live`.
- Если провайдер вернул `503 ... high demand` — это временная перегрузка на стороне
  провайдера; повторите позже или выберите другого провайдера. На ботов это не влияет.
- Ручной путь: кнопка «AI-разбор» готовит скриншот и промпт, вы отправляете их в Claude web
  и вставляете ответ обратно в форму.

## Free и Paid

**Free**: одна пара, ручные заявки, без автотрейда. В репозитории лежит один пример конфига
(`bot/configs/live/config_btc.yaml`).

**Paid**: больше пар. Скопируйте свои `config_*.yaml` в `bot/configs/live/` и перезапустите стек:

```bash
cp /путь/к/config_eth.yaml bot/configs/live/
docker compose up -d --build api-live dashboard-live
```

При старте API (`init-db`) сам создаст карточки новых пар в базе. Автотрейд при этом
остаётся выключенным. Свои конфиги и `.env.live` не коммитьте в git.

## Структура

```
trading-ai-bot/
├── install.sh                 # установщик free-версии
├── docker-compose.yml         # live-стек: api-live + dashboard-live
├── Dockerfile                 # образ API + Python-зависимости бота + дашборд
├── .env.live.example          # шаблон .env.live (создаётся установщиком)
├── bot/                       # код бота, sample-конфиг bot/configs/live/config_btc.yaml
├── artifacts/api-server/      # API-сервер (Node/TypeScript)
├── artifacts/dashboard/       # дашборд (React/Vite)
├── lib/                       # общие библиотеки workspace
├── data/                      # база и состояние (в git не попадает)
└── logs/                      # логи ботов (в git не попадает)
```

## Обновление / остановка

```bash
git pull
docker compose up -d --build api-live dashboard-live

docker compose down        # остановить (данные остаются в ./data и ./logs)
```

## Безопасность

- `.env.live` и env-файлы дашборда в `.gitignore` и не попадают в git/образ.
- API и дашборд по умолчанию слушают только `127.0.0.1`. Для доступа с другого компьютера
  используйте SSH-туннель:
  `ssh -L 5001:127.0.0.1:5001 -L 5176:127.0.0.1:5176 user@server`
  (или поменяйте адрес на `0.0.0.0` в `docker-compose.yml`, понимая, что у API нет пароля).
- Binance API-ключи: включите только фьючерсную торговлю, запретите вывод средств.
- Никогда не публикуйте `.env.live` и не коммитьте свои ключи.

## Если что-то не так

- **Порт 5001/5176 занят** — измените порты в `docker-compose.yml` (оба вхождения) и перезапустите.
- **`BOT_ENV=live but ... .env.live not found`** — нет файла `.env.live`; запустите `./install.sh`
  ещё раз или скопируйте `.env.live.example` в `.env.live` и впишите ключи.
- **Ручная заявка не исполняется** — проверьте: режим в дашборде «Ручной», бот в статусе RUNNING
  и ARMED (кнопка Arm), ключи Binance верные; смотрите `docker compose logs -f api-live` и `logs/`.
- **Полный сброс** (удалит базу и настройки): `docker compose down && rm -rf data/* logs/* && ./install.sh`.
