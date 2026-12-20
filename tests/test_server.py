import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import http.client
import threading
import unittest
import desk


class Loopback(unittest.TestCase):
    def test_request_boundary(self):
        server = desk.create_server(lambda request: {"ok": True}, 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        def code(method, path, **headers):
            conn = http.client.HTTPConnection("127.0.0.1", server.server_port)
            conn.request(
                method, path, b"{}", {"Content-Type": "application/json", **headers}
            )
            status = conn.getresponse().status
            conn.close()
            return status

        self.assertEqual(code("GET", "/"), 200)
        self.assertEqual(code("GET", "/", Host="untrusted.invalid"), 403)
        self.assertEqual(code("GET", "/../desk.py"), 404)
        self.assertEqual(code("POST", "/api"), 403)
