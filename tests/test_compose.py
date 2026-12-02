import os
import unittest
from unittest.mock import patch

from composeverdict.probe import observe


class AppProbeTests(unittest.TestCase):
    def test_matching_endpoint_probed_once(self):
        with patch.dict(os.environ, DB_HOST="db", DB_PORT="5432"), patch(
            "composeverdict.probe.probe", return_value="TCP accepted"
        ) as dial:
            self.assertEqual(observe("db", 5432), ["expected", 5432, "TCP accepted", "TCP accepted"])
            dial.assert_called_once_with("db", 5432)

    def test_connection_string_is_neither_dialed_nor_returned(self):
        with patch.dict(os.environ, DB_HOST="postgres://user:secret@db", DB_PORT="5432"), patch(
            "composeverdict.probe.probe", return_value="timeout"
        ) as dial:
            self.assertEqual(observe("db", 5432), [None, None, None, "timeout"])
            dial.assert_called_once_with("db", 5432)
