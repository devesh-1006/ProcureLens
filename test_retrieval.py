import unittest
from unittest.mock import patch
from io import BytesIO
import pandas as pd
from app.retrieval import retrieve, answer


class RetrievalTest(unittest.TestCase):
    def test_search(self):
        data = pd.DataFrame([dict(invoice_no=str(i), po_number="PO", supplier="Warehouse",
                                  product_description=name, category="Goods", invoice_date="2025-01-01",
                                  spend_usd=30) for i, name in enumerate(["paper", "steel nails"])])
        self.assertEqual(retrieve(data, "steel")[0]["invoice_no"], "1")
        self.assertEqual(retrieve(data.iloc[:1], "steel"), [])
        self.assertEqual(retrieve(data, ""), [])

    @patch("app.retrieval.urllib.request.build_opener")
    def test_generation(self, opener):
        opener.return_value.open.return_value = BytesIO(b'{"response":"paper [1]"}')
        self.assertEqual(answer("what?", [{"product": "paper"}]), "paper [1]")
        request = opener.return_value.open.call_args.args[0]
        self.assertEqual(request.host, "127.0.0.1:11434")
