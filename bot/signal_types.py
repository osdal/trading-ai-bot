"""Типы сигналов/ордеров без торговых стратегий.

В free-версии терминала сигналы создаются только из ручных заявок и
reverse-цепочки. Здесь остаётся общая структура Signal, которую используют
OrderManager и PositionTracker.
"""
from dataclasses import dataclass, field
from typing import Optional

import pandas as pd


@dataclass
class Signal:
    direction: str  # "LONG" | "SHORT"
    entry_price: float
    sl_price: float
    tp1_price: float
    tp2_price: float
    timestamp: pd.Timestamp
    preset: str = "manual"
    # индикаторы на момент сигнала (для ручных/reverse ордеров не заполняются)
    ema_fast: float = 0.0
    ema_slow: float = 0.0
    volume: float = 0.0
    volume_ma: float = 0.0
    rsi: float = 0.0
    macd: float = 0.0
    macd_signal: float = 0.0
    macd_hist: float = 0.0
    bb_upper: float = 0.0
    bb_middle: float = 0.0
    bb_lower: float = 0.0
    atr: float = 0.0
    quote_volume: float = 0.0  # объём в USDT за свечу перед входом
    mode: Optional[str] = None  # "paper"|"live"|None (None = наследует режим бота)
    voting_bases: list = field(default_factory=list)
