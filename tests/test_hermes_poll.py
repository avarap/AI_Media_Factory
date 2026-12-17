import sys
import unittest
from unittest.mock import Mock


@unittest.skipUnless(sys.platform == "linux", "Hermes cron on Linux")
class PollTests(unittest.TestCase):
    def test_only_allowed_fields(self):
        from factory.hermes_poll import poll
        run = Mock(return_value={"status": "DRAFT"})
        row = dict(task="pilot", exercise="wall", format="Routine", style="CORE")
        poll([{}, dict(row, enabled="true"), dict(row, enabled=True, command="no")], "state", run)
        run.assert_called_once_with(dict(id="pilot", exercise="wall", format="Routine", style="CORE"), "state")

    def test_bad_rows_do_not_starve_next_task(self):
        from factory.hermes_poll import poll
        run = Mock(side_effect=[RuntimeError(), {"status": "DRAFT"}])
        row = dict(enabled=True, task="pilot", exercise="wall", format="Routine", style="CORE")
        with self.assertRaises(RuntimeError):
            poll([{"enabled": True}, row, dict(row, task="next")], "state", run)
        self.assertEqual(run.call_count, 2)
