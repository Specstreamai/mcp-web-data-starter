import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import verify_mcp as v  # noqa: E402


class FakeResponse(io.BytesIO):
    def __init__(self, body, ctype, session=None):
        super().__init__(body.encode())
        self.headers = {"content-type": ctype}
        if session:
            self.headers["mcp-session-id"] = session

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Verify(unittest.TestCase):
    def test_endpoints(self):
        self.assertEqual(v.endpoint("full"), "https://api.specstream.ai/mcp")
        self.assertEqual(v.endpoint("dora"), "https://api.specstream.ai/mcp?tools=dora")

    def test_parse_json_and_sse(self):
        self.assertEqual(v.parse_body('{"id": 1}', "application/json"), {"id": 1})
        sse = 'event: message\ndata: {"id": 2, "result": {}}\n\n'
        self.assertEqual(v.parse_body(sse, "text/event-stream"), {"id": 2, "result": {}})
        with self.assertRaises(ValueError):
            v.parse_body("event: ping\n", "text/event-stream")

    def test_check_reports_missing_tools(self):
        self.assertEqual(v.check(["get_dora_subprocessors"], "dora"), [])
        self.assertEqual(v.check(["search_web"], "links"), sorted(v.EXPECTED["links"]))

    def test_verify_end_to_end_with_session_header(self):
        seen = []

        def fake_urlopen(req, timeout):
            body = json.loads(req.data)
            seen.append((body["method"], req.get_header("Mcp-session-id")))
            if body["method"] == "initialize":
                return FakeResponse(json.dumps({"result": {"serverInfo": {"name": "specstream", "version": "1"}}}), "application/json", "s1")
            tools = [{"name": n} for n in v.EXPECTED["links"]]
            return FakeResponse("data: " + json.dumps({"result": {"tools": tools}}) + "\n\n", "text/event-stream")

        out = io.StringIO()
        with mock.patch("urllib.request.urlopen", fake_urlopen), redirect_stdout(out):
            self.assertEqual(v.verify("links", "k"), 0)
        self.assertEqual(seen, [("initialize", None), ("tools/list", "s1")])
        self.assertIn("OK", out.getvalue())

    def test_missing_key_exits_2(self):
        with mock.patch.dict("os.environ", {}, clear=True), redirect_stdout(io.StringIO()):
            self.assertEqual(v.main(["--preset", "search"]), 2)


if __name__ == "__main__":
    unittest.main()
