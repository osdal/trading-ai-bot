import dataclasses
import os
import yaml
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Config:
    """Конфигурация бота ручного терминала.

    В free-версии нет авторских стратегий/пресетов: бот исполняет ручные
    заявки из дашборда и ведёт reverse-цепочку. Поля ниже отвечают за
    сайзинг, SL/TP, комиссии и параметры reverse.
    """
    symbol: str = "BTCUSDT"
    timeframe: str = "5m"
    leverage: int = 10
    risk_pct: float = 1.0
    sl_pct: float = 0.5
    tp1_pct: float = 1.0
    tp1_close_pct: float = 100.0
    tp2_pct: float = 1.0
    mode: str = "live"
    auto_mode: bool = False
    trade_mode: str = "manual"      # manual = только ручные заявки; auto не используется в free
    paper_balance: float = 1000.0
    log_file: str = "logs/bot.log"
    commission_pct: float = 0.05    # Комиссия в % для расчёта PnL
    taker_fee_pct: float = 0.05     # Taker-комиссия в % (вход новой ноги market + консервативный выход)
    maker_fee_pct: float = 0.02     # Maker-комиссия в % (справочно: лимитный выход TP)
    fixed_qty: float = 0.0          # Fixed position size in coins (0 = use risk_pct of balance)
    margin_pct: float = 0.0         # % от депозита на маржу: margin = round(balance*pct/100, 1); position = margin*leverage (0 = disabled)
    fixed_notional_usd: float = 0.0 # Fixed MARGIN (collateral) in USD; position = margin * leverage (0 = disabled)
    fixed_risk_usd: float = 0.0     # Fixed loss in USD at SL (0 = use risk_pct of balance)
    position_size_usd: float = 0.0  # МАРЖА в USD (0 = выкл): позиция = margin * leverage.
    position_size_pct: float = 1.0  # % СВОБОДНОГО депозита (availableBalance) на маржу — только live (BOT_ENV=live).
                                    # margin = free_balance * pct/100; позиция = margin * leverage.
                                    # 0 = выкл. По умолчанию 1%.
    adx_period: int = 14            # ADX период (используется ATR-гейтом reverse x2)
    time_profit_close_hours: float = 0.0  # Принудительно закрыть прибыльную позицию старше N часов (0 = выкл)
    # Лимиты позиций (per-bot, работают без перезапуска контейнера через дашборд):
    expired_after_minutes: int = 120  # «Протухание»: позиция старше N минут закрывается рынком при минимальном плюсе (0 = выкл).
    max_positions: int = 1            # Макс. одновременно открытых позиций (0 = без лимита).
    max_positions_with_expired: int = 3  # Макс. открытых позиций включая протухшие (0 = без лимита).
    slot_release_minutes: int = 360   # Через N минут позиция перестаёт занимать слот max_positions (0 = никогда).
    reverse_profit_pct: float = 0.1  # Целевой профит сверх безубытка в % от notional выхода (0 = ровно ноль).
    use_fixed_tp_sl: bool = False    # True = использовать фиксированные sl_pct/tp1_pct из конфига (без ATR SL/TP).
    exchange_sl_backstop_enabled: bool = True  # True = держать на бирже ШИРОКИЙ STOP_MARKET (safety-net на случай офлайна/бана)
                                               # сверх виртуального SL.
    exchange_sl_backstop_pct: float = 2.0      # Насколько backstop шире виртуального SL: LONG trigger = sl*(1-pct/100),
                                               # SHORT trigger = sl*(1+pct/100). 2.0 = на 2% дальше уровня SL.
    exchange_sl_backstop_working_type: str = "CONTRACT_PRICE"  # CONTRACT_PRICE | MARK_PRICE
    reverse_breakeven_pct: float = 0.5     # % от SL, на который ставится TP обратной ноги от уровня SL.
    reverse_sl_pct: float = 1.0            # Виртуальный SL обратной ноги от её входа: reverse SHORT
                                           # sl = E_rev*(1+pct/100), reverse LONG sl = E_rev*(1-pct/100).
    # Глубина reverse-цепочки в НОГАХ, включая исходную: 4 = исходная нога +
    # до 3 разворотов (по умолчанию), 1 = без реверсов, <= 0 = без лимита.
    # Env MAX_CHAIN_LEGS перекрывает значение.
    max_chain_legs: int = 4
    reverse_fee_buffer_pct: float = 0.0   # Опциональная ДОП. маржа к окну безубытка сверх явных комиссий.
    # --- Экспериментальный режим цепочки (per-symbol, по умолчанию выкл) ------
    chain_mode: str = "off"               # "off" | "fee_addon_x2"
    chain_addon_per_10usd: float = 0.02   # fee_addon_x2: addon USD на каждые $10 нотионала ПОЗИЦИИ

    def __post_init__(self):
        valid_modes = ("live", "backtest")
        if self.mode not in valid_modes:
            raise ValueError(f"mode must be one of {valid_modes}, got: {self.mode}")
        if self.trade_mode not in ("manual", "auto"):
            raise ValueError(f"trade_mode must be 'manual' or 'auto', got: {self.trade_mode}")
        if not (0 < self.risk_pct <= 100):
            raise ValueError("risk_pct must be between 0 and 100")
        if self.sl_pct <= 0:
            raise ValueError("sl_pct must be positive")
        if self.tp1_pct <= 0 or self.tp2_pct <= 0:
            raise ValueError("tp1_pct and tp2_pct must be positive")
        if self.tp1_pct > self.tp2_pct:
            raise ValueError("tp1_pct must be less than tp2_pct")
        if not (0 < self.tp1_close_pct <= 100):
            raise ValueError("tp1_close_pct must be between 0 and 100")


def load_config(path: str = "config.yaml") -> Config:
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    valid_fields = {f.name for f in dataclasses.fields(Config)}
    filtered = {k: v for k, v in data.items() if k in valid_fields}
    return Config(**filtered)


def update_yaml_config_path(config_path: str, params: dict) -> None:
    """Обновляет параметры в конкретном YAML-файле конфига."""
    with open(config_path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    valid_fields = {f.name for f in dataclasses.fields(Config)}
    for key, value in params.items():
        if key in valid_fields:
            data[key] = value
    with open(config_path, "w", encoding="utf-8") as f:
        yaml.dump(data, f, default_flow_style=False, allow_unicode=True)


def update_yaml_config(symbol: str, params: dict, bot_dir: str = ".") -> None:
    """Обновляет параметры в YAML-файле конфига бота."""
    config_path = f"{bot_dir}/config_{symbol.replace('USDT', '').lower()}.yaml"
    update_yaml_config_path(config_path, params)


# --------------------------------------------------------------------------- #
#  Горячее перечитывание конфига (без рестарта бота).
#
#  Дашборд пишет правки в config_<symbol>.yaml. Бот перечитывает файл при
#  изменении mtime/размера и применяет runtime-safe поля к живому объекту
#  Config. Структурные поля (timeframe, leverage, режим) требуют рестарта.
# --------------------------------------------------------------------------- #

HOT_RELOAD_FIELDS = frozenset({
    # Сайзинг и потолки.
    "position_size_pct", "position_size_usd", "margin_pct", "risk_pct",
    "fixed_qty", "fixed_notional_usd", "fixed_risk_usd",
    # Уровни входа: применяются к НОВЫМ позициям, открытую не трогают.
    "sl_pct", "tp1_pct", "tp2_pct", "tp1_close_pct", "use_fixed_tp_sl",
    "adx_period", "time_profit_close_hours",
    # Лимиты управления позициями.
    "expired_after_minutes", "max_positions", "max_positions_with_expired",
    "slot_release_minutes",
    # Reverse-цепочка и комиссии.
    "reverse_breakeven_pct", "reverse_sl_pct",
    "reverse_profit_pct", "reverse_fee_buffer_pct", "taker_fee_pct", "maker_fee_pct",
    "chain_mode", "chain_addon_per_10usd",
    "exchange_sl_backstop_enabled", "exchange_sl_backstop_pct",
    "exchange_sl_backstop_working_type",
})

# Поля, которые нельзя менять на ходу (нужен рестарт процесса).
RESTART_REQUIRED_FIELDS = frozenset({
    "symbol", "timeframe", "leverage", "mode", "auto_mode", "trade_mode",
    "paper_balance", "log_file", "commission_pct",
})

# (mtime_ns, size) последней успешно применённой версии файла — по абсолютному пути.
_HOT_RELOAD_STATE: dict = {}


def reload_config_if_changed(cfg: Config, path: str, logger=None, force: bool = False) -> bool:
    """Перечитывает YAML и применяет runtime-safe поля, если файл изменился.

    Возвращает True, если хотя бы одно поле было обновлено. Ошибки чтения/парсинга
    не роняют бота: старые значения остаются, попытка повторится при следующем
    вызове (mtime запоминается только после успешного применения).
    """
    if not path:
        return False
    try:
        abspath = os.path.abspath(path)
        st = os.stat(abspath)
    except OSError:
        return False

    sig = (st.st_mtime_ns, st.st_size)
    if not force and _HOT_RELOAD_STATE.get(abspath) == sig:
        return False

    try:
        fresh = load_config(abspath)
    except Exception as e:  # неполный/битый YAML (например, в момент записи)
        if logger is not None:
            logger.warning(f"[CONFIG] hot reload skipped — cannot parse {path}: {e}")
        return False

    if fresh.symbol != cfg.symbol:
        if logger is not None:
            logger.warning(
                f"[CONFIG] hot reload skipped — {path} is for {fresh.symbol}, "
                f"this process is {cfg.symbol}"
            )
        _HOT_RELOAD_STATE[abspath] = sig
        return False

    applied = []
    needs_restart = []
    for f in dataclasses.fields(Config):
        name = f.name
        old = getattr(cfg, name, None)
        new = getattr(fresh, name, None)
        if old == new:
            continue
        if name in HOT_RELOAD_FIELDS:
            setattr(cfg, name, new)
            applied.append(f"{name}={old}→{new}")
        elif name in RESTART_REQUIRED_FIELDS:
            needs_restart.append(f"{name}={old}→{new}")

    # Запоминаем версию только после успешного разбора: если файл дописывался,
    # повторная попытка случится на следующем вызове.
    _HOT_RELOAD_STATE[abspath] = sig

    if logger is not None:
        if applied:
            logger.info("[CONFIG] hot reload applied | " + ", ".join(applied))
        if needs_restart:
            logger.warning(
                "[CONFIG] changed but requires restart (not applied) | "
                + ", ".join(needs_restart)
            )
    return bool(applied)


# --------------------------------------------------------------------------- #
#  Reverse-chain helpers: ступенчатая цель и виртуальный SL по шагу цепочки.
# --------------------------------------------------------------------------- #
def _reverse_step_doubling() -> bool:
    return os.getenv("REVERSE_STEP_DOUBLING", "false").strip().lower() == "true"


def chain_mode_x2(cfg: "Config") -> bool:
    """True, если для символа включён экспериментальный chain_mode="fee_addon_x2"."""
    return str(getattr(cfg, "chain_mode", "off") or "off").strip().lower() == "fee_addon_x2"


# Номер ноги, с которой включается x2-формула. Нумерация ног: 1-я — обычный
# вход, 2-я — первый reverse (reverse_chain_step=1), … 5-я — reverse_chain_step=4.
X2_MIN_STEP = 4


def chain_step_is_x2(cfg: "Config", step: Optional[int]) -> bool:
    """Включена ли x2-формула для данной reverse-ноги (только с 5-й ноги)."""
    try:
        n = int(step or 0)
    except (TypeError, ValueError):
        n = 0
    return chain_mode_x2(cfg) and n >= X2_MIN_STEP


# --------------------------------------------------------------------------- #
#  Волатильностный гейт для x2.
# --------------------------------------------------------------------------- #
X2_MAX_ATR_MULT_DEFAULT = 2.0


def x2_max_atr_mult() -> float:
    """SL/ATR-порог для x2 (env X2_MAX_ATR_MULT, 0 = гейт выключен)."""
    raw = (os.getenv("X2_MAX_ATR_MULT", "") or "").strip()
    if not raw:
        return X2_MAX_ATR_MULT_DEFAULT
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return X2_MAX_ATR_MULT_DEFAULT
    return max(0.0, value)


def reset_chain_mode_after_cycle(cfg: "Config", config_path: str) -> bool:
    """Сбрасывает chain_mode в off после полного закрытия цикла."""
    if not chain_mode_x2(cfg):
        return False
    try:
        cfg.chain_mode = "off"
    except Exception:
        pass
    if config_path:
        try:
            update_yaml_config_path(config_path, {"chain_mode": "off"})
        except Exception:
            pass
    return True


def _global_chain_legs_file() -> str:
    """Путь к файлу глобального override max_chain_legs (отдельный для live/testnet)."""
    raw = (os.getenv("MAX_CHAIN_LEGS_FILE") or "").strip()
    if raw:
        return raw
    bot_env = (os.getenv("BOT_ENV") or "").strip().lower()
    if bot_env == "testnet":
        return "/app/data/max_chain_legs_testnet.json"
    return "/app/data/max_chain_legs.json"


def max_chain_legs(cfg: "Config") -> int:
    """Максимальная глубина reverse-цепочки в НОГАХ, включая исходную.

    4 = исходная нога + до 3 разворотов (по умолчанию).
    1 = только исходная нога, реверсов нет. <= 0 = без лимита.
    Приоритет:
      1. Env MAX_CHAIN_LEGS (требует перезапуска контейнера);
      2. Глобальный файл max_chain_legs.json (меняется без перезапуска ботов);
      3. Значение из config_<symbol>.yaml / БД (per-bot).
    """
    raw = (os.getenv("MAX_CHAIN_LEGS") or "").strip()
    if raw:
        try:
            return int(raw)
        except ValueError:
            pass

    global_file = _global_chain_legs_file()
    try:
        if os.path.exists(global_file):
            import json
            with open(global_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and data.get("max_chain_legs") is not None:
                return int(data["max_chain_legs"])
    except Exception:
        pass

    try:
        return int(getattr(cfg, "max_chain_legs", 4))
    except (TypeError, ValueError):
        return 4


def chain_max_steps(cfg: "Config") -> int:
    """Максимум ШАГОВ reverse-цепочки (реверсов после исходной ноги).

    chain_step позиции = сколько разворотов уже сделано (исходная нога = 0).
    Лимит в ногах max_chain_legs даёт шагов = legs - 1:
      4 ноги -> 3 шага (открываем, пока chain_step < 3);
      1 нога -> 0 шагов (валидный лимит: реверс не открывается никогда).
    -1 = лимита нет (max_chain_legs <= 0).
    """
    legs = max_chain_legs(cfg)
    if legs <= 0:
        return -1
    return max(legs - 1, 0)


def reverse_w_pct_for_step(cfg: "Config", step: int) -> float:
    """Цель обратной ноги в % (breakeven target)."""
    base = float(getattr(cfg, "reverse_breakeven_pct", 0.5) or 0.0)
    if not _reverse_step_doubling():
        return base
    s = int(step or 0)
    return base if s <= 1 else base * (2 ** (s - 1))


def reverse_sl_pct_for_step(cfg: "Config", step: int) -> float:
    """Виртуальный SL обратной ноги в %."""
    if chain_mode_x2(cfg):
        return float(getattr(cfg, "sl_pct", 0.5) or 0.0)
    if not _reverse_step_doubling():
        return float(getattr(cfg, "reverse_sl_pct", 1.0) or 0.0)
    return reverse_w_pct_for_step(cfg, step) + 0.3
