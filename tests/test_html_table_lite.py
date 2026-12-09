import http.server, json, os, sys, tempfile, threading, unittest, io, contextlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import html_table_lite as h

PAGE = """<html><body><script>var t='<table><tr><td>no</td></tr></table>'</script>
<table><caption>Prices</caption><tr><th>Item</th><th>Price</th></tr>
<tr><td>Tea &amp; cake</td><td>$4</td></tr><tr><td>=CMD</td><td>$2</td></tr></table>
<table><tr><td rowspan="2">A</td><td colspan="2">wide</td></tr><tr><td>x</td><td>y</td></tr></table>
</body></html>"""


class Handler(http.server.BaseHTTPRequestHandler):
    hits = 0
    def do_GET(self):
        Handler.hits += 1
        if self.path == "/busy" and Handler.hits < 2:
            self.send_response(503); self.end_headers(); return
        if self.path == "/missing":
            self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
        self.wfile.write(PAGE.encode())
    def log_message(self, *a): pass


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_port}"
        h.time.sleep = lambda s: None  # no real waiting in tests

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_parse_and_skip_script(self):
        t = h.parse_tables(PAGE)
        self.assertEqual(len(t), 2)
        self.assertEqual(t[0]["rows"][1], ["Tea & cake", "$4"])
        self.assertTrue(t[0]["header"])

    def test_spans(self):
        t = h.parse_tables(PAGE)[1]["rows"]
        self.assertEqual(t, [["A", "wide", "wide"], ["A", "x", "y"]])

    def test_records_and_csv_guard(self):
        t = h.parse_tables(PAGE)[0]
        self.assertEqual(h.to_records(t)[0], {"Item": "Tea & cake", "Price": "$4"})
        self.assertIn("'=CMD", h.to_csv(t["rows"]))

    def test_url_json(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(h.main([self.base + "/", "--json", "--table", "1"]), 0)
        self.assertEqual(json.loads(buf.getvalue())[0]["rows"][1]["Item"], "=CMD")

    def test_retry_on_busy(self):
        Handler.hits = 0
        self.assertIn("<table>", h.fetch(self.base + "/busy", retries=3))

    def test_errors(self):
        with self.assertRaises(h.InputError):
            h.fetch(self.base + "/missing")
        with self.assertRaises(h.InputError):
            h.fetch("file:///etc/passwd")
        self.assertEqual(h.main(["/no/such/file.html"]), 2)

    def test_files_and_no_overwrite(self):
        d = tempfile.mkdtemp(); src = os.path.join(d, "p.html"); open(src, "w").write(PAGE)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(h.main([src, "--outdir", d]), 0)
            first = open(os.path.join(d, "table-1.csv")).read()
            self.assertEqual(h.main([src, "--outdir", d]), 0)
        self.assertEqual(first, open(os.path.join(d, "table-1.csv")).read())
        self.assertTrue(os.path.exists(os.path.join(d, "table-2.csv")))

    def test_no_tables(self):
        d = tempfile.mkdtemp(); src = os.path.join(d, "e.html"); open(src, "w").write("<p>hi</p>")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(h.main([src]), 1)


if __name__ == "__main__":
    unittest.main()
