import importlib.util
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

for _mod in (
    "playwright",
    "playwright.sync_api",
    "bs4",
    "requests",
    "dotenv",
    "openai",
    "google",
    "google.genai",
):
    _top = _mod.split(".")[0]
    if _top in sys.modules or importlib.util.find_spec(_top) is None:
        sys.modules.setdefault(_mod, MagicMock())

from core.database import Database
from engine.monitor import AcademicMonitorAgent


class DailySummaryTimeValidationTests(unittest.TestCase):
    def _run_check_with_time(self, time_str: str, now_dt: datetime) -> MagicMock:
        with tempfile.TemporaryDirectory() as tmpdir:
            db = Database(db_path=str(Path(tmpdir) / "test.db"))
            db.set_setting("daily_summary_enabled", "true")
            db.set_setting("daily_summary_time", time_str)
            db.set_setting("last_daily_summary_date", "")

            notifier = MagicMock()
            notifier.send_message.return_value = (True, "ok")

            agent = AcademicMonitorAgent(
                auth=MagicMock(),
                db=db,
                extractor=MagicMock(),
                notifier=notifier,
                whatsapp_to_number="+10000000000",
            )
            with patch("engine.monitor.datetime") as mock_dt:
                mock_dt.now.return_value = now_dt
                agent._check_daily_summary([])
            return notifier

    def test_out_of_range_time_falls_back_to_08_00(self):
        notifier = self._run_check_with_time("25:99", datetime(2026, 6, 1, 8, 5))
        notifier.send_message.assert_called_once()

    def test_invalid_time_string_falls_back_to_08_00(self):
        notifier = self._run_check_with_time("bad", datetime(2026, 6, 1, 8, 5))
        notifier.send_message.assert_called_once()

    def test_midnight_00_00_is_accepted(self):
        notifier = self._run_check_with_time("00:00", datetime(2026, 6, 1, 0, 1))
        notifier.send_message.assert_called_once()
        notifier_early = self._run_check_with_time("25:99", datetime(2026, 6, 1, 7, 59))
        notifier_early.send_message.assert_not_called()


if __name__ == "__main__":
    unittest.main()
