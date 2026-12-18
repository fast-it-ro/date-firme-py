import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from date_firme import DateFirme, DateFirmeError, is_valid_cui, normalize_cui

KEY = "ms_" + "a" * 40


class Stub(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        def send(code, obj, extra=None):
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(json.dumps(obj).encode())

        if self.headers.get("Authorization") != f"Bearer {KEY}":
            return send(401, {"valid": False, "error": "invalid_key"})
        cui = self.path.rsplit("/", 1)[-1]
        if cui == "19":
            return send(404, {"error": "not_found", "message": "ANAF nu are nicio firmă cu acest CUI."})
        if cui == "27":
            return send(429, {"error": "quota_exceeded", "message": "Limita lunară"})
        send(200, {"cui": cui, "name": "DANTE INTERNATIONAL SA", "stale": False}, {"X-Quota-Remaining": "41"})


class ClientTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), Stub)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_port}/v1"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_cui(self):
        self.assertEqual(normalize_cui("RO 14.399.840"), "14399840")
        self.assertTrue(is_valid_cui("RO14399840"))
        self.assertFalse(is_valid_cui("14399841"))
        self.assertFalse(is_valid_cui("abc"))

    def test_lookup(self):
        c = DateFirme(KEY, base_url=self.base)
        f = c.lookup("RO14399840")
        self.assertEqual(f["cui"], "14399840")
        self.assertEqual(c.remaining, 41)

    def test_errors(self):
        c = DateFirme(KEY, base_url=self.base)
        for cui, err in (("14399841", "invalid_cui"), ("19", "not_found"), ("27", "quota_exceeded")):
            with self.assertRaises(DateFirmeError) as cm:
                c.lookup(cui)
            self.assertEqual(cm.exception.error, err)
        with self.assertRaises(DateFirmeError) as cm:
            DateFirme("ms_" + "b" * 40, base_url=self.base).lookup("19")
        self.assertEqual(cm.exception.error, "invalid_key")
        with self.assertRaises(DateFirmeError) as cm:
            DateFirme(KEY, base_url="http://127.0.0.1:1/v1").lookup("19")
        self.assertEqual(cm.exception.error, "network_error")
        with self.assertRaises(ValueError):
            DateFirme("nope")


if __name__ == "__main__":
    unittest.main()
