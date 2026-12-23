"""A ticker that trades again after a long silence keeps its first new bar."""
import importlib.util
from pathlib import Path
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import MagicMock, patch

import pandas as pd

SRC = Path(__file__).resolve().parents[1] / 'src'


def load_updater():
    db = ModuleType('data_access.db_connection')
    db.get_engine = MagicMock()
    spec = importlib.util.spec_from_file_location('stock_ohlc_update', SRC / 'data_update' / 'stock_ohlc_update.py')
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {'data_access': ModuleType('data_access'), 'data_access.db_connection': db}):
        spec.loader.exec_module(module)
    return module


def bars(days, closes):
    return pd.DataFrame({'time': pd.to_datetime(days), 'open': closes, 'high': closes,
                         'low': closes, 'close': closes, 'volume': [100] * len(days)})


class ResumedTickerTests(unittest.TestCase):
    def fetch(self, fetched, previous):
        module = load_updater()
        with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False) as tickers:
            tickers.write('IDP')
        updater = module.StockDataUpdater(tickers.name, '2026-09-19', '2026-09-29')
        with patch.object(updater, '_download_with_retry', return_value=fetched), \
             patch.object(updater, '_previous_closes', return_value=previous),              patch.object(updater, '_latest_stored_dates', return_value={}), \
             patch.object(module.time, 'sleep'):
            return updater.fetch_all()

    def test_first_bar_after_silence_uses_the_stored_close(self):
        # IDP: last traded 2026-09-07, then again on 2026-09-28 (KBS, captured 2026-09-29).
        result = self.fetch(bars(['2026-09-28'], [238.5]), {'IDP': 238.5})
        self.assertEqual(result.Ngay.tolist(), [pd.Timestamp('2026-09-28')])
        self.assertEqual(result['return'].tolist(), [0.0])
        self.assertEqual(result.log_return.tolist(), [0.0])

    def test_ticker_without_history_is_still_skipped(self):
        self.assertTrue(self.fetch(bars(['2026-09-28'], [238.5]), {}).empty)

    def test_continuous_trading_is_unchanged(self):
        result = self.fetch(bars(['2026-09-18', '2026-09-21', '2026-09-22'], [10.0, 11.0, 9.9]), {'IDP': 50.0})
        self.assertEqual(result.Ngay.tolist(), [pd.Timestamp('2026-09-21'), pd.Timestamp('2026-09-22')])
        self.assertAlmostEqual(result['return'].iloc[0], 0.1)
        self.assertAlmostEqual(result['return'].iloc[1], -0.1)


class QuietTickerTests(unittest.TestCase):
    """KBS has no bars at all for a ticker that stopped trading long ago."""

    def download(self, error, last_stored):
        module = load_updater()
        with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False) as tickers:
            tickers.write('LGC')
        updater = module.StockDataUpdater(tickers.name, '2026-10-18', '2026-10-28')
        with patch.object(module, 'history', side_effect=error),              patch.object(module.time, 'sleep'),              patch('builtins.print'):
            stored = pd.Timestamp(last_stored) if last_stored else None
            return updater._download_with_retry('LGC', last_stored=stored)

    def test_ticker_silent_past_the_probe_is_skipped(self):
        # LGC: last traded 2026-04-29, so the 180-day probe found nothing from 2026-10-27.
        result = self.download(ValueError('KBS returned no 1d data for LGC'), '2026-04-29')
        self.assertTrue(result is not None and result.empty)

    def test_ticker_that_traded_inside_the_window_still_fails(self):
        self.assertIsNone(self.download(ValueError('KBS returned no 1d data for LGC'), '2026-10-27'))

    def test_network_error_still_fails(self):
        self.assertIsNone(self.download(ConnectionError('KBS timed out'), '2026-04-29'))

    def test_unknown_ticker_still_fails(self):
        self.assertIsNone(self.download(ValueError('KBS returned no 1d data for LGC'), None))


class FallbackTests(unittest.TestCase):
    """KBS broken (2026-12-15: 'Invalid date 07:00' for every ticker)."""

    def updater(self, module, tickers):
        with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False) as listed:
            listed.write(','.join(tickers))
        updater = module.StockDataUpdater(listed.name, '2026-12-05', '2026-12-15')
        updater._previous_closes = lambda: {}
        updater._latest_stored_dates = lambda: {}
        return updater

    def run_fetch(self, tickers, answer):
        module, calls = load_updater(), []

        def history(stock_id, source='KBS', **_):
            calls.append((stock_id, source))
            return answer(stock_id, source)

        updater = self.updater(module, tickers)
        # Started here, not in a `with`: the test calls fetch_all after this returns.
        for patcher in (patch.object(module, 'history', side_effect=history),
                        patch.object(module.time, 'sleep'), patch('builtins.print')):
            patcher.start()
            self.addCleanup(patcher.stop)
        return updater, calls, updater.fetch_all

    def test_broken_kbs_uses_vci_and_stops_asking_kbs(self):
        def answer(stock_id, source):
            if source == 'KBS':
                raise ValueError('Unknown datetime string format, unable to parse: Invalid date 07:00')
            frame = bars(['2026-12-10', '2026-12-11', '2026-12-14', '2026-12-15'], [10.0, 10.0, 10.0, 11.0])
            frame['volume'] = [500, 0, 4, 500]
            return frame

        tickers = ['AAA', 'ABB', 'ACB', 'ACG', 'ACV']
        updater, calls, fetch = self.run_fetch(tickers, answer)
        result = fetch()
        self.assertEqual(updater.failed_tickers, [])
        # No-trade and odd-lot bars are dropped, so 12-15 is measured from 12-10.
        self.assertEqual(result.Ngay.unique().tolist(), [pd.Timestamp('2026-12-15')])
        self.assertAlmostEqual(result['return'].iloc[0], 0.1)
        self.assertEqual({t for t, source in calls if source == 'KBS'}, {'AAA', 'ABB', 'ACB'})

    def test_dormant_ticker_is_skipped_only_when_the_database_agrees(self):
        def answer(stock_id, source):
            if source == 'KBS':
                raise ConnectionError('down')
            frame = bars(['2026-12-14'], [10.0])
            frame['volume'] = 0
            return frame

        for last_stored, failed in (('2026-04-29', []), ('2026-12-14', ['LGC'])):
            with self.subTest(last_stored=last_stored):
                updater, _, fetch = self.run_fetch(['LGC'], answer)
                updater._latest_stored_dates = lambda: {'LGC': pd.Timestamp(last_stored)}
                self.assertTrue(fetch().empty)
                self.assertEqual(updater.failed_tickers, failed)

    def test_gives_up_when_both_sources_are_dead(self):
        def answer(stock_id, source):
            raise ConnectionError('down')

        _, calls, fetch = self.run_fetch([f'T{n:02}' for n in range(20)], answer)
        with self.assertRaisesRegex(RuntimeError, 'both failed for 5 tickers'):
            fetch()
        self.assertEqual(len({t for t, _ in calls}), 5)


if __name__ == '__main__':
    unittest.main()
