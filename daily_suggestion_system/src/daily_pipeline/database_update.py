import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

import logging
from datetime import timedelta

sys.path.append(str(Path(__file__).resolve().parents[3] / 'backend'))
from market_calendar import last_closed_day

from data_update.stock_ohlc_update import StockDataUpdater
from data_update.vnindex_ohlc_update import update_vnindex_ohlc


# ===============================
# LOGGING
# ===============================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


# ===============================
# RESOLVE STOCK LIST PATH
# ===============================

# stock_list.txt is in daily_suggestion_system/src/
STOCK_LIST_PATH = str(Path(__file__).resolve().parents[1] / "stock_list.txt")


def update_database_today():
    errors = []

    # Never request a session that is still open: its bar is not a closing price.
    today = last_closed_day()
    # 10 days, not 3. The window is what lets this table repair itself after a
    # missed run, so it has to be wider than the longest plausible outage. A
    # 3-day window could not reach 2026-07-31: no run happened between Jul 31
    # and Aug 3, so that day was never requested again and stayed missing for a
    # week (stock_ohlc, vnindex_ohlc and vn30f1m_intraday all lost it).
    #
    # This costs nothing. StockDataUpdater issues ONE request per ticker
    # regardless of window width, so the 20 req/min vnstock limit and the ~15 min
    # runtime are unchanged - only the response payload grows. Storage is
    # unchanged too: the write is ON CONFLICT DO UPDATE, so re-fetching a day we
    # already hold rewrites the same row rather than adding one.
    start = today - timedelta(days=10)

    today_str = today.strftime("%Y-%m-%d")
    start_str = start.strftime("%Y-%m-%d")

    logger.info("=================================")
    logger.info("DATABASE DAILY UPDATE")
    logger.info(f"Date: {today_str}")
    logger.info("=================================")

    # ---------------------------------
    # UPDATE STOCK OHLC
    # ---------------------------------

    try:

        updater = StockDataUpdater(
            stock_list_path=STOCK_LIST_PATH,
            from_date=start_str,
            to_date=today_str
        )

        stock_df = updater.run()

        if stock_df is None or stock_df.empty:
            raise RuntimeError("Stock OHLC update produced no rows")

        logger.info("Stock OHLC updated")

    except Exception as e:

        logger.error(f"Stock update failed: {e}")
        errors.append(f"stock update failed: {e}")

    # ---------------------------------
    # UPDATE VNINDEX
    # ---------------------------------

    try:

        vnindex_df = update_vnindex_ohlc(
            start=start_str,
            end=today_str
        )

        if vnindex_df is None or vnindex_df.empty:
            raise RuntimeError("VNINDEX update produced no rows")

        logger.info("VNINDEX updated")

    except Exception as e:

        logger.error(f"VNINDEX update failed: {e}")
        errors.append(f"vnindex update failed: {e}")

    logger.info("=================================")
    logger.info("DATABASE UPDATE FINISHED")
    logger.info("=================================")

    if errors:
        raise RuntimeError("; ".join(errors))


if __name__ == "__main__":
    update_database_today()
