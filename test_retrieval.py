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

    def test_empty_vocabulary(self):
        data = pd.DataFrame([dict(invoice_no="", po_number="", supplier="the",
                                  product_description="and", category="", invoice_date="2025-01-01",
                                  spend_usd=30)])
        self.assertEqual(retrieve(data, "steel"), [])

    @patch("app.retrieval.urllib.request.build_opener")
    def test_generation_unavailable_and_invalid(self, opener):
        from urllib.error import URLError
        client = opener.return_value
        client.open.side_effect = URLError("connection refused")
        with self.assertRaises(OSError):
            answer("what?", [{"product": "paper"}])
        client.open.side_effect = None
        for body in (b'{}', b'{"response":" "}', b'not json', b'[]'):
            client.open.return_value = BytesIO(body)
            with self.assertRaises(ValueError):
                answer("what?", [{"product": "paper"}])
        self.assertEqual(client.open.call_args.kwargs["timeout"], 15)

    @patch("app.retrieval.answer")
    def test_summary_runs_in_background(self, mock_answer):
        from threading import Event
        from app.retrieval import start_summary
        release = Event()
        mock_answer.side_effect = lambda *_: (release.wait(2), "paper [1]")[1]
        future = start_summary("what?", [{"product": "paper"}])
        self.assertFalse(future.done())
        release.set()
        self.assertEqual(future.result(timeout=2), "paper [1]")
