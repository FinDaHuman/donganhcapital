"""Fail the run when prices or signals do not belong to the last closed session."""

import sys
from pathlib import Path

from sqlalchemy import text

sys.path.append(str(Path(__file__).resolve().parents[3] / 'backend'))
from market_calendar import last_closed_session

from data_access.db_connection import get_engine

# ai_signals and bcd_signals are absent on purpose: a session with none is normal.
LATEST = {
    'stock_ohlc': 'SELECT MAX("Ngay") FROM stock_ohlc',
    'vnindex_ohlc': 'SELECT MAX("Ngay") FROM vnindex_ohlc',
    'ltr_signals': 'SELECT MAX(date) FROM ltr_signals',
    'daily_signal_summary': 'SELECT MAX(date) FROM daily_signal_summary',
}


def check_freshness(now=None):
    """Return the expected session (YYYY-MM-DD), or raise naming every stale table."""
    expected = last_closed_session(now).isoformat()
    with get_engine().connect() as conn:
        latest = {name: str(conn.execute(text(query)).scalar())[:10] for name, query in LATEST.items()}
    stale = [f'{name} is at {day}' for name, day in latest.items() if day != expected]
    if stale:
        raise RuntimeError(f'expected session {expected}, but ' + '; '.join(stale))
    return expected
