import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from app.storage import load_purchases, persist_purchases


class StorageTests(unittest.TestCase):
    def test_snapshot_persistence_and_failed_replace(self):
        with tempfile.TemporaryDirectory() as directory:
            url = f"sqlite:///{Path(directory) / 'purchases.db'}"
            self.assertTrue(load_purchases(url).empty)
            data = pd.DataFrame([{"invoice_date": "2025-01-01", "supplier": "Demo",
                                  "category": "Office", "spend_usd": 30}])
            self.assertEqual(persist_purchases(data, url), 1)
            self.assertEqual(load_purchases(url).iloc[0].spend_usd, 30)
            with patch.object(pd.DataFrame, "to_sql", side_effect=RuntimeError("write failed")):
                with self.assertRaises(RuntimeError):
                    persist_purchases(data.assign(spend_usd=80), url)
            self.assertEqual(load_purchases(url).iloc[0].spend_usd, 30)
            persist_purchases(data.assign(spend_usd=80), url)
            self.assertEqual(load_purchases(url).iloc[0].spend_usd, 80)
