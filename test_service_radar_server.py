# test_service_radar_server.py
# Tests for the ServiceRadar web server. Run with:  python -m unittest test_service_radar_server
# Each test starts the server on 127.0.0.1 with a free port the system picks, then stops it.

import http.client
import threading
import unittest
from unittest import mock

from service_radar import HOST, RadarHandler, build_page, make_server


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.quiet = mock.patch.object(RadarHandler, "log_message")     # keep the test output clean
        self.quiet.start()
        self.server = make_server(0)                                    # port 0: the system picks a free port
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(
            target=self.server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
        )
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()
        self.quiet.stop()

    def fetch(self, path="/", method="GET"):
        """Send one request to the test server; return (status, content type, body)."""
        connection = http.client.HTTPConnection(HOST, self.port, timeout=5)
        try:
            connection.request(method, path)
            response = connection.getresponse()
            return response.status, response.getheader("Content-Type"), response.read()
        finally:
            connection.close()

    def test_server_is_bound_to_this_computer_only(self):
        self.assertEqual(HOST, "127.0.0.1")
        self.assertEqual(self.server.server_address[0], "127.0.0.1")

    def test_home_page_is_the_radar_page(self):
        status, content_type, body = self.fetch("/")
        self.assertEqual(status, 200)
        self.assertEqual(content_type, "text/html; charset=utf-8")
        self.assertEqual(body, build_page().encode("utf-8"))
        self.assertIn(b"ranking aid, not a proven breakdown prediction", body)

    def test_index_html_and_a_query_string_also_work(self):
        for path in ("/index.html", "/?x=1"):
            with self.subTest(path=path):
                self.assertEqual(self.fetch(path)[0], 200)

    def test_an_unknown_path_is_404(self):
        self.assertEqual(self.fetch("/nope")[0], 404)

    def test_only_get_is_supported(self):
        self.assertEqual(self.fetch("/", method="POST")[0], 501)

    def test_a_page_failure_is_a_500_that_does_not_leak_details(self):
        with mock.patch("service_radar.build_page", side_effect=ValueError("secret <script>")):
            status, content_type, body = self.fetch("/")
        self.assertEqual(status, 500)
        self.assertTrue(content_type.startswith("text/plain"))
        self.assertNotIn(b"secret", body)


if __name__ == "__main__":
    unittest.main()
