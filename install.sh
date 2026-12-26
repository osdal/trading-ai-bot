#!/usr/bin/env bash
# ============================================================
#  Trading AI Bot — установщик free-версии
#  «Ручной терминал для фьючерсов Binance с AI-разбором графика»
#  Free: одна торговая пара, только ручные заявки, без авто-трейда.
#  Требования: docker, docker compose v2, python3.
# ============================================================

# ---------- 0. Риск-предупреждение и подтверждение ----------
ACCEPT_RISK=0
for arg in "$@"; do
  case "$arg" in
    --accept-risk|--accept-risk=*) ACCEPT_RISK=1 ;;
  esac
done

cat <<'RISK'
╔═════════════════════════════════════════════════════════════════════════════════╗
║  ВАЖНО / РИСК: это не инвестиционная рекомендация.                            ║
║  Фьючерсы с плечом — высокорисковый инструмент; можно потерять весь депозит,  ║
║  прибыль не гарантируется. Используйте только средства, потерю которых        ║
║  можете себе позволить. Авторы не несут ответственности за убытки.            ║
║                                                                               ║
║  Решения и ордера — за вами. Программа только помогает разобрать график       ║
║  (AI-разбор) и исполняет ваши ручные заявки. Автотрейда нет.                ║
╚═════════════════════════════════════════════════════════════════════════════════╝
RISK

if [ "$ACCEPT_RISK" -eq 0 ]; then
  printf '\nПродолжить установку? Введите \033[1myes\033[0m для подтверждения: '
  read -r CONFIRM
  case "$CONFIRM" in
    yes|YES|Yes) ;;
    *) echo "Установка отменена."; exit 1 ;;
  esac
fi

set -euo pipefail

cd "$(dirname "$0")"

die() { printf '\033[31mERROR: %s\033[0m\n' "$*" >&2; exit 1; }

echo "=== Trading AI Bot — установка (free) ==="

# ---------- 0. Проверки ----------
command -v docker >/dev/null 2>&1 || die "docker не найден. Установите Docker: https://docs.docker.com/get-docker/"
docker compose version >/dev/null 2>&1 || die "нужен docker compose v2 (плагин compose)."
command -v python3 >/dev/null 2>&1 || die "python3 не найден (нужен для настройки конфига и .env.live)."

# ---------- 1. Выбор пары ----------
shopt -s nullglob
CONFIGS=(bot/configs/live/config_*.yaml)
shopt -u nullglob
[ "${#CONFIGS[@]}" -gt 0 ] || die "не найдено ни одного конфига в bot/configs/live/"

# Символ пары берём из поля symbol в YAML (например BTCUSDT), иначе — из имени файла.
symbol_of() {
  python3 - "$1" <<'PY'
import os, re, sys
path = sys.argv[1]
sym = ""
try:
    for ln in open(path, encoding="utf-8"):
        m = re.match(r"^symbol:\s*['\"]?([A-Za-z0-9_/-]+)['\"]?\s*$", ln.strip())
        if m:
            sym = m.group(1).upper()
            break
except OSError:
    pass
if not sym:
    stem = os.path.splitext(os.path.basename(path))[0]
    if stem.startswith("config_"):
        stem = stem[len("config_"):]
    sym = stem.upper()
print(sym)
PY
}

if [ "${#CONFIGS[@]}" -eq 1 ]; then
  CONFIG="${CONFIGS[0]}"
  SYMBOL="$(symbol_of "$CONFIG")"
  echo "Пара: $SYMBOL (единственный конфиг в репозитории)"
else
  echo "Доступные пары:"
  PAIRS=()
  for i in "${!CONFIGS[@]}"; do
    pair="$(symbol_of "${CONFIGS[$i]}")"
    PAIRS+=("$pair")
    echo "  $((i+1)). $pair ($(basename "${CONFIGS[$i]}"))"
  done
  read -rp "Выбери пару [1-${#CONFIGS[@]}]: " CHOICE
  if ! [[ "${CHOICE:-}" =~ ^[1-9][0-9]*$ ]] || [ "$CHOICE" -lt 1 ] || [ "$CHOICE" -gt "${#CONFIGS[@]}" ]; then
    die "некорректный выбор"
  fi
  CONFIG="${CONFIGS[$((CHOICE-1))]}"
  SYMBOL="${PAIRS[$((CHOICE-1))]}"
fi
echo "Выбрана пара: $SYMBOL"

# ---------- 2. Free-ограничения в конфиге ----------
python3 - "$CONFIG" <<'PY'
import sys

path = sys.argv[1]
lines = open(path, encoding="utf-8").read().splitlines()

def set_scalar(lines, key, value):
    out = []
    found = False
    for ln in lines:
        if ln.startswith(key + ":"):
            out.append(f"{key}: {value}")
            found = True
        else:
            out.append(ln)
    if not found:
        out.append(f"{key}: {value}")
    return out

def replace_list_with_empty(lines, key, add_if_missing=True):
    out = []
    i = 0
    found = False
    while i < len(lines):
        ln = lines[i]
        if ln.startswith(key + ":"):
            found = True
            out.append(f"{key}: []")
            i += 1
            while i < len(lines) and (lines[i].startswith("- ") or lines[i].strip() == "-"):
                i += 1
            continue
        out.append(ln)
        i += 1
    if not found and add_if_missing:
        out.append(f"{key}: []")
    return out

lines = set_scalar(lines, "auto_mode", "false")
lines = set_scalar(lines, "trade_mode", "manual")
lines = replace_list_with_empty(lines, "enabled_presets", add_if_missing=True)
lines = replace_list_with_empty(lines, "presets", add_if_missing=False)
open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
PY
echo "Free-ограничения применены: auto_mode=false, trade_mode=manual, enabled_presets=[]"

# ---------- 3. Оставить одну пару (лишние конфиги — в disabled/) ----------
DISABLED_DIR="bot/configs/disabled"
shopt -s nullglob
for f in bot/configs/live/config_*.yaml; do
  [ "$f" = "$CONFIG" ] && continue
  mkdir -p "$DISABLED_DIR"
  mv "$f" "$DISABLED_DIR/"
  echo "  отключён (перенесён в $DISABLED_DIR): $(basename "$f")"
done
shopt -u nullglob

# ---------- 4. .env.live и ключи ----------
if [ ! -f .env.live ]; then
  cp .env.live.example .env.live
  chmod 600 .env.live 2>/dev/null || true
  echo "Создан .env.live из .env.live.example"
fi

get_env() {
  python3 - "$1" <<'PY'
import sys
key = sys.argv[1]
val = ""
try:
    for ln in open(".env.live", encoding="utf-8"):
        s = ln.rstrip("\r\n")
        if s.startswith(key + "="):
            val = s.split("=", 1)[1]
except FileNotFoundError:
    pass
print(val)
PY
}

set_env() {
  python3 - "$1" "$2" <<'PY'
import sys
key, val = sys.argv[1], sys.argv[2]
lines = open(".env.live", encoding="utf-8").read().splitlines()
out = []
seen = False
for ln in lines:
    if ln.startswith(key + "="):
        out.append(f"{key}={val}")
        seen = True
    else:
        out.append(ln)
if not seen:
    out.append(f"{key}={val}")
open(".env.live", "w", encoding="utf-8").write("\n".join(out) + "\n")
PY
}

is_placeholder() {
  case "${1:-}" in
    ""|YOUR_*|your_*|*_HERE|*PLACEHOLDER*|*placeholder*|*CHANGE_ME*|*change_me*) return 0 ;;
    *) return 1 ;;
  esac
}

CUR_KEY="$(get_env BINANCE_API_KEY)"
CUR_SECRET="$(get_env BINANCE_API_SECRET)"
NEED_KEYS=1
if ! is_placeholder "$CUR_KEY" && ! is_placeholder "$CUR_SECRET"; then
  NEED_KEYS=0
  echo "Binance-ключи уже заданы в .env.live (ключ ${#CUR_KEY} символов)."
  read -rp "Заменить ключи Binance? [y/N]: " ANS
  case "${ANS,,}" in
    y|yes|д|да) NEED_KEYS=1 ;;
    *) NEED_KEYS=0 ;;
  esac
fi
if [ "$NEED_KEYS" -eq 1 ]; then
  read -rp "Binance API key: " BINANCE_API_KEY
  read -rsp "Binance API secret (ввод скрыт): " BINANCE_API_SECRET; echo
  [ -n "${BINANCE_API_KEY:-}" ] || die "Binance API key не может быть пустым"
  [ -n "${BINANCE_API_SECRET:-}" ] || die "Binance API secret не может быть пустым"
  set_env BINANCE_API_KEY "$BINANCE_API_KEY"
  set_env BINANCE_API_SECRET "$BINANCE_API_SECRET"
fi

CUR_AI="$(get_env GEMINI_API_KEY)"
if is_placeholder "$CUR_AI"; then
  read -rp "GEMINI_API_KEY для AI-разбора (Enter — пропустить): " GEMINI_KEY
  if [ -n "${GEMINI_KEY:-}" ]; then
    set_env GEMINI_API_KEY "$GEMINI_KEY"
  elif [ -n "$CUR_AI" ]; then
    set_env GEMINI_API_KEY ""
  fi
fi

# ---------- 5. env-файлы дашборда ----------
[ -f artifacts/dashboard/.env ] || cp artifacts/dashboard/.env.example artifacts/dashboard/.env
[ -f artifacts/dashboard/.env.live ] || cp artifacts/dashboard/.env.live.example artifacts/dashboard/.env.live

# ---------- 6. Данные/логи и глобальный ручной режим ----------
mkdir -p data logs
if [ ! -f data/auto_mode_live.json ]; then
  python3 - <<'PY'
import json, datetime
state = {
    "mode": "manual",
    "schema_version": 2,
    "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
}
with open("data/auto_mode_live.json", "w", encoding="utf-8") as f:
    json.dump(state, f, indent=2)
    f.write("\n")
PY
  echo "Глобальный режим: Ручной (manual)"
else
  MODE="$(python3 -c "import json; print(json.load(open('data/auto_mode_live.json', encoding='utf-8')).get('mode', ''))" 2>/dev/null || true)"
  echo "data/auto_mode_live.json уже существует (режим: ${MODE:-неизвестен})"
  if [ "$MODE" != "manual" ]; then
    echo "ВНИМАНИЕ: ручные заявки исполняются только в режиме «Ручной» (manual)."
    echo "Переключите режим в дашборде или удалите data/auto_mode_live.json и перезапустите install.sh."
  fi
fi

# ---------- 7. Запуск ----------
echo "Сборка и запуск стека (docker compose up -d --build api-live dashboard-live)..."
docker compose up -d --build api-live dashboard-live

echo ""
echo "=== Готово ==="
echo "  API:       http://localhost:5001"
echo "  Dashboard: http://localhost:5176"
echo "  Пара:      $SYMBOL (free: одна пара, только ручные заявки, без авто-трейда)"
echo ""
echo "Дальше:"
echo "  1. Открой дашборд: http://localhost:5176"
echo "  2. Убедись, что режим — «Ручной: только разовые ручные входы»."
echo "  3. Нажми Start у бота $SYMBOL и затем Arm (разрешить торговлю)."
echo "  4. Создавай ручную заявку в дашборде."
echo ""
echo "Логи:    ./logs/  или  docker compose logs -f api-live"
echo "Остановка: docker compose down"
