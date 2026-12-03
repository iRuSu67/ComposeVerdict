import contextlib
import io
import os
import subprocess
import sys
import unittest
from unittest.mock import patch

from composeverdict.__main__ import main
from composeverdict.postgres import readiness


class PostgresTests(unittest.TestCase):
    @patch("composeverdict.postgres.subprocess.run")
    def test_helper_maps_documented_codes_and_drops_postgres_environment(self, run):
        with patch.dict(os.environ, {"PGPASSWORD": "not-forwarded", "PGHOSTADDR": "192.0.2.1", "DB_PASSWORD": "not-forwarded"}):
            for code, status in enumerate(("ready", "rejecting", "no response", "unavailable", "unavailable")):
                with self.subTest(code=code):
                    run.return_value.returncode = code
                    self.assertEqual(readiness("127.0.0.1", 5432), status)
        args, kwargs = run.call_args
        self.assertEqual(args[0], ["pg_isready", "-q", "-h", "127.0.0.1", "-p", "5432", "-t", "3"])
        self.assertNotIn("PGPASSWORD", kwargs["env"])
        self.assertNotIn("PGHOSTADDR", kwargs["env"])
        self.assertNotIn("DB_PASSWORD", kwargs["env"])
        self.assertEqual(kwargs["env"]["PGPASSFILE"], os.devnull)
        self.assertEqual(kwargs["stderr"], subprocess.DEVNULL)

    @patch("composeverdict.postgres.subprocess.run")
    def test_missing_or_stalled_helper_is_unavailable(self, run):
        for problem in (FileNotFoundError(), subprocess.TimeoutExpired("pg_isready", 5)):
            with self.subTest(problem=problem):
                run.side_effect = problem
                self.assertEqual(readiness("127.0.0.1", 5432), "unavailable")

    def cli(self, probe_result, ready_result, alternate=False, postgres=True):
        args = ["composeverdict", "check", "--host", "127.0.0.1", "--port", "5432"]
        if postgres:
            args += ["--postgres"]
        if alternate:
            args += ["--alternate-port", "5433"]
        output = io.StringIO()
        with (
            patch.object(sys, "argv", args),
            patch("composeverdict.__main__.probe", side_effect=probe_result),
            patch("composeverdict.__main__.readiness", side_effect=ready_result) as ready,
            contextlib.redirect_stdout(output),
        ):
            code = main()
        return code, output.getvalue(), ready

    def test_wrong_primary_and_ready_alternate(self):
        code, out, ready = self.cli(["connection refused", "TCP accepted"], ["ready"], alternate=True)
        self.assertEqual(code, 1)
        self.assertIn("PostgreSQL is accepting connections on the alternate port", out)
        self.assertIn("Login was not checked", out)
        ready.assert_called_once_with("127.0.0.1", 5433)

    def test_open_port_is_not_postgres_readiness(self):
        for result, expected in (("ready", 0), ("rejecting", 1), ("no response", 1), ("unavailable", 2)):
            with self.subTest(result=result):
                code, output, _ = self.cli(["TCP accepted"], [result])
                self.assertEqual(code, expected)
                self.assertIn("TCP accepted", output)

    def test_default_tcp_does_not_call_postgres_helper(self):
        code, _, ready = self.cli(["TCP accepted"], [], postgres=False)
        self.assertEqual(code, 0)
        ready.assert_not_called()
