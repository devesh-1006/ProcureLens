"""Optional dashboard interaction tests using synthetic data and mocked Ollama."""
import os
import unittest
from concurrent.futures import Future
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class DashboardTests(unittest.TestCase):
    def test_summary_pending_success_and_timeout(self):
        with patch.dict(os.environ, {"PROCURELENS_ENABLE_OLLAMA": "1", "DATABASE_URL": "sqlite:///:memory:"}):
            app = AppTest.from_file("app/main.py", default_timeout=120).run()
            self.assertFalse(app.exception)
            self.assertIn("Total spend · USD", [item.label for item in app.metric])
            app.text_input[0].input("INV-2406-85553")
            next(item for item in app.checkbox if "Summarize" in item.label).check()

            def start(future):
                with patch("app.retrieval.start_summary", return_value=future):
                    next(item for item in app.button if item.label == "Find evidence").click()
                    app.run()
                self.assertFalse(app.exception)

            pending = Future()
            start(pending)
            self.assertTrue(any("Reading matched" in item.value for item in app.info))
            pending.set_result("Mocked evidence summary [1]")
            app.run()
            self.assertTrue(any("Mocked evidence" in item.value for item in app.text))

            slow = Future()
            start(slow)
            app.session_state["purchase_summary_job"]["deadline"] = 0
            app.run()
            self.assertTrue(any("timed out" in item.value for item in app.warning))
            self.assertIn("Total spend · USD", [item.label for item in app.metric])
            slow.set_result("Late result must remain hidden")
            app.run()
            self.assertFalse(any("Late result" in item.value for item in app.text))

            failed = Future()
            failed.set_exception(OSError("simulated unavailable Ollama"))
            start(failed)
            self.assertTrue(any("unavailable" in item.value for item in app.warning))
            self.assertGreaterEqual(len(app.dataframe), 3)


if __name__ == "__main__":
    unittest.main()
