import socket
import subprocess
import sys
import unittest
from unittest.mock import patch

from composeverdict.probe import probe


class LocalTests(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "composeverdict", "check", "--host", "127.0.0.1", *args],
            capture_output=True, text=True, timeout=15,
        )

    def test_listener_and_refused_primary(self):
        with socket.socket() as listener, socket.socket() as refused:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            refused.bind(("127.0.0.1", 0))
            live = str(listener.getsockname()[1])
            result = self.cli("--port", live)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Service identity and authentication are unchecked", result.stdout)
            closed = str(refused.getsockname()[1])
            result = self.cli("--port", closed, "--alternate-port", live)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn(f"{closed} - connection refused", result.stdout)
            self.assertIn(f"{live} - TCP accepted", result.stdout)
            self.assertIn("Verify that the alternate port is your database", result.stdout)

    def test_socket_errors(self):
        for error, expected in [
            (socket.gaierror(), "DNS failure"), (TimeoutError(), "timeout"),
            (ConnectionRefusedError(), "connection refused"), (OSError(), "socket error"),
        ]:
            with self.subTest(expected=expected), patch("socket.create_connection", side_effect=error) as dial:
                self.assertEqual(probe("example.invalid", 5432), expected)
                dial.assert_called_once_with(("example.invalid", 5432), timeout=3)

    def test_invalid_port(self):
        self.assertEqual(self.cli("--port", "65536").returncode, 2)

    def test_flag_value_is_not_echoed(self):
        result = self.cli("--port", "5432", "--help=example-sensitive-value")
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("example-sensitive-value", result.stderr)

    def test_same_alternate_is_usage_error(self):
        self.assertEqual(self.cli("--port", "42", "--alternate-port", "42").returncode, 2)

    def test_invalid_hosts_are_rejected_without_echo(self):
        for value in ("bad..host", "postgres://user:secret@example.com"):
            with self.subTest(value=value):
                result = self.cli("--host", value, "--port", "5432")
                self.assertEqual(result.returncode, 2)
                self.assertNotIn(value, result.stderr)
