from argparse import Namespace
from contextlib import redirect_stdout
import io
import os
from subprocess import CompletedProcess
import unittest
from unittest.mock import patch

from composeverdict.probe import observe
from composeverdict.compose import diagnose


class AppProbeTests(unittest.TestCase):
    def test_matching_endpoint_probed_once(self):
        with patch.dict(os.environ, DB_HOST="db", DB_PORT="5432"), patch(
            "composeverdict.probe.probe", return_value="TCP accepted"
        ) as dial:
            self.assertEqual(observe("db", 5432), ["expected", 5432, "TCP accepted", "TCP accepted"])
            dial.assert_called_once_with("db", 5432)

    def test_unrelated_host_never_dialed(self):
        with patch.dict(os.environ, DB_HOST="other.example", DB_PORT="5432"), patch(
            "composeverdict.probe.probe", return_value="TCP accepted"
        ) as dial:
            self.assertEqual(observe("db", 5432), ["different", 5432, None, "TCP accepted"])
            dial.assert_called_once_with("db", 5432)

    def test_connection_string_is_neither_dialed_nor_returned(self):
        with patch.dict(os.environ, DB_HOST="postgres://user:secret@db", DB_PORT="5432"), patch(
            "composeverdict.probe.probe", return_value="timeout"
        ) as dial:
            self.assertEqual(observe("db", 5432), [None, None, None, "timeout"])
            dial.assert_called_once_with("db", 5432)


class ComposeDiagnosisTests(unittest.TestCase):
    args = Namespace(app="app", db="db", db_port=5432)

    def run_probe(self, *responses):
        output = io.StringIO()
        with patch("composeverdict.compose.docker", side_effect=responses), redirect_stdout(output):
            code = diagnose(self.args)
        return code, output.getvalue()

    def test_stopped_db_needs_no_app_exec(self):
        code, output = self.run_probe(CompletedProcess([], 0, "exited"))
        self.assertEqual(code, 1)
        self.assertIn("bring the service up", output)
        self.assertNotIn("from app", output)

    def test_accepted_alternative_is_not_a_login_check(self):
        state = CompletedProcess([], 0, "running")
        for configured in ("connection refused", "TCP accepted"):
            with self.subTest(configured=configured):
                reply = f'["loopback", 5432, "{configured}", "TCP accepted"]'
                code, output = self.run_probe(state, CompletedProcess([], 0, reply))
                self.assertEqual(code, 1)
                self.assertIn("authentication are unchecked", output)
                self.assertEqual("Set DB_HOST=db" in output, configured == "connection refused")

    def test_probe_errors_hide_raw_output(self):
        for reply, hint in [(CompletedProcess([], 127, "secret", "secret"), "python3"),
                            (CompletedProcess([], 0, "secret"), "Invalid response")]:
            with self.subTest(hint=hint):
                code, output = self.run_probe(CompletedProcess([], 0, "running"), reply)
                self.assertEqual(code, 2)
                self.assertIn(hint, output)
                self.assertNotIn("secret", output)
