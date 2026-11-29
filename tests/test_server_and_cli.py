from __future__ import annotations

import io
import json
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stdout

from pytutor import PROBLEMS
from pytutor.cli import main as cli_main
from pytutor.server import create_server


class TestServerAndCLI(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_server(host="127.0.0.1", port=0, verbose_logs=False)
        host, port = cls.server.server_address[:2]
        cls.base_url = f"http://{host}:{port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2.0)

    def test_get_index_serves_playground_html(self) -> None:
        with urllib.request.urlopen(f"{self.base_url}/") as resp:
            self.assertEqual(resp.status, 200)
            html = resp.read().decode("utf-8")
            self.assertIn("PyTutor", html)
            self.assertIn("/api/evaluate", html)

    def test_get_health_endpoint(self) -> None:
        with urllib.request.urlopen(f"{self.base_url}/api/health") as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(data["status"], "ok")

    def test_get_problems_hides_secret_test_cases(self) -> None:
        with urllib.request.urlopen(f"{self.base_url}/api/problems") as resp:
            self.assertEqual(resp.status, 200)
            payload = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(len(payload["problems"]), 5)
            two_sum_pub = next(p for p in payload["problems"] if p["id"] == "two_sum")
            self.assertEqual(len(two_sum_pub["public_test_cases"]), 3)
            self.assertEqual(two_sum_pub["hidden_test_count"], 3)
            # Ensure hidden test values from problem bank are not exposed
            self.assertNotIn("-5, 12, -3", json.dumps(two_sum_pub))

    def test_post_evaluate_grades_optimal_and_blocks_unsafe_code(self) -> None:
        req = urllib.request.Request(
            f"{self.base_url}/api/evaluate",
            data=json.dumps(
                {
                    "problem_id": "fibonacci_dp",
                    "code": PROBLEMS["fibonacci_dp"].reference_solution,
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req) as resp:
            self.assertEqual(resp.status, 200)
            report = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(report["verdict"], "Accepted")
            self.assertEqual(report["score"], 100)

        # Unsafe submission via REST API
        bad_req = urllib.request.Request(
            f"{self.base_url}/api/evaluate",
            data=json.dumps(
                {
                    "problem_id": "fibonacci_dp",
                    "code": "import subprocess\ndef fibonacci_dp(n): return 0",
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(bad_req) as resp:
            report_bad = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(report_bad["verdict"], "SecurityBlocked")
            self.assertEqual(report_bad["score"], 0)

    def test_post_evaluate_rejects_unknown_problem_and_invalid_json(self) -> None:
        unknown_req = urllib.request.Request(
            f"{self.base_url}/api/evaluate",
            data=json.dumps({"problem_id": "non_existent", "code": "def f(): pass"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx404:
            urllib.request.urlopen(unknown_req)
        self.assertEqual(ctx404.exception.code, 404)
        ctx404.exception.close()

        malformed_req = urllib.request.Request(
            f"{self.base_url}/api/evaluate",
            data=b"{not-valid-json",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx400:
            urllib.request.urlopen(malformed_req)
        self.assertEqual(ctx400.exception.code, 400)
        ctx400.exception.close()

    def test_cli_list_problems_and_demo_run_cleanly(self) -> None:
        buf_list = io.StringIO()
        with redirect_stdout(buf_list):
            rc_list = cli_main(["--list-problems", "--lang", "pt-BR"])
        self.assertEqual(rc_list, 0)
        self.assertIn("two_sum", buf_list.getvalue())

        buf_demo = io.StringIO()
        with redirect_stdout(buf_demo):
            rc_demo = cli_main(["--demo"])
        self.assertEqual(rc_demo, 0)
        demo_out = buf_demo.getvalue()
        self.assertIn("100/100", demo_out)
        self.assertIn("SecurityBlocked", demo_out)
        self.assertIn("TimeLimitExceeded", demo_out)


if __name__ == "__main__":
    unittest.main()
