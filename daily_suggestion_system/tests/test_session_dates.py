"""Which session a run belongs to, and whether its output is current."""

from datetime import date, datetime, timezone
import importlib.util
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'backend'))
from market_calendar import last_closed_day, last_closed_session


def utc(text):
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


class LastClosedTests(unittest.TestCase):
    def test_real_run_times(self):
        for started, expected in (
            ('2026-12-22T08:10:53', '2026-12-22'),  # normal dispatch, 15:10 VN
            ('2026-12-16T03:21:11', '2026-12-15'),  # late schedule, 10:21 VN next day
            ('2026-12-02T05:14:53', '2026-12-01'),  # lunch break
            ('2026-12-21T17:25:34', '2026-12-21'),  # past midnight in Vietnam
            ('2026-12-22T07:59:59', '2026-12-21'),  # one second before the close
        ):
            with self.subTest(started=started):
                self.assertEqual(last_closed_day(utc(started)), date.fromisoformat(expected))

    def test_session_skips_weekend_and_holidays(self):
        self.assertEqual(last_closed_session(utc('2026-12-12T01:00:30')), date(2026, 12, 11))
        self.assertEqual(last_closed_session(utc('2026-12-21T01:00:00')), date(2026, 12, 18))
        self.assertEqual(last_closed_session(utc('2026-09-02T09:00:00')), date(2026, 8, 28))


class FreshnessTests(unittest.TestCase):
    def check(self, days):
        db = ModuleType('data_access.db_connection')
        db.get_engine = MagicMock()
        conn = db.get_engine.return_value.connect.return_value.__enter__.return_value
        conn.execute.return_value.scalar.side_effect = days
        spec = importlib.util.spec_from_file_location(
            'freshness_check', ROOT / 'daily_suggestion_system/src/daily_pipeline/freshness_check.py')
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {'data_access': ModuleType('data_access'), 'data_access.db_connection': db}):
            spec.loader.exec_module(module)
        return module.check_freshness(utc('2026-12-15T08:40:00'))

    def test_current(self):
        # Postgres returns a timestamp for some tables and a date for others.
        self.assertEqual(self.check([datetime(2026, 12, 15), datetime(2026, 12, 15),
                                     date(2026, 12, 15), date(2026, 12, 15)]), '2026-12-15')

    def test_stale_signals_are_named(self):
        with self.assertRaisesRegex(RuntimeError, 'ltr_signals is at 2026-12-14'):
            self.check([date(2026, 12, 15), date(2026, 12, 15), date(2026, 12, 14), date(2026, 12, 15)])


if __name__ == '__main__':
    unittest.main()
