import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

from e2e_report import report
from web_batch import WebBatch, multipart, ordered_rows


class Response:
    def __init__(self, status, body, headers=None):
        self.status, self.body, self.headers = status, body, headers or {}

    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return self.body


class FakeOpener:
    def __init__(self, responses): self.responses, self.requests = list(responses), []
    def open(self, request, timeout):
        self.requests.append(request)
        result = self.responses.pop(0)
        if isinstance(result, Exception): raise result
        return result


class WebBatchTests(unittest.TestCase):
    def test_manifest_order_uses_nonce_and_id(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "manifest.csv"
            path.write_text("id,label\nb.jpg,b\na.jpg,a\n", encoding="utf-8")
            rows = ordered_rows(path, "test")
            self.assertEqual({row["id"] for row in rows}, {"a.jpg", "b.jpg"})
            self.assertEqual(rows, ordered_rows(path, "test"))

    def test_login_then_multipart_submit(self):
        opener = FakeOpener([Response(200, b'{"user":{}}'), Response(201, b'{"batchId":4}')])
        client = WebBatch("http://example", "secret", opener)
        client.login()
        with tempfile.TemporaryDirectory() as temp:
            image = Path(temp) / "orig.png"
            image.write_bytes(b"jpeg-data")
            result = client.submit([("sample-id", image)])
        request = opener.requests[1]
        body = request.data
        self.assertEqual(result["batchId"], 4)
        self.assertIn(b'filename="sample-id.jpg"', body)
        self.assertIn(b'name="files"', body)
        self.assertEqual(request.full_url, "http://example/api/submit")

    def test_report_uses_real_fields_from_results_html(self):
        from unittest.mock import patch
        page = b'<tr data-testid="result-row" data-item="slide.jpg" data-request-id="abc123" data-upstream="127.0.0.1:8201" data-attempts="2" data-status="WARN"></tr>'
        with patch("e2e_report.WebBatch") as factory:
            client = factory.return_value
            client.request.return_value = (200, page, {})
            text = report("http://example", "secret")
            client.login.assert_called_once_with("reviewer1")
        self.assertIn("| slide.jpg | abc123 | 127.0.0.1:8201 | 2 | WARN |", text)

    def test_report_conflicts_when_identity_headers_missing(self):
        from unittest.mock import patch
        page = b'<tr data-testid="result-row" data-item="slide.jpg" data-request-id="" data-upstream="" data-attempts="0" data-status="PROCESSING"></tr>'
        with patch("e2e_report.WebBatch") as factory:
            client = factory.return_value
            client.request.return_value = (200, page, {})
            with self.assertRaisesRegex(RuntimeError, "CONFLICT"):
                report("http://example", "secret")


if __name__ == "__main__":
    unittest.main()
