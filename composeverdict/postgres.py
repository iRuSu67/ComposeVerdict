"""Optional readiness check using PostgreSQL's own client utility."""

import os
import subprocess


MESSAGES = {
    "ready": "PostgreSQL is accepting connections. Login was not checked.",
    "rejecting": "PostgreSQL is rejecting connections. Check startup, recovery, or server logs.",
    "no response": "No PostgreSQL readiness response. Verify the service and check its logs.",
    "unavailable": "PostgreSQL readiness unavailable. Ensure pg_isready can run on your PATH.",
}


def readiness(host, port):
    # Do not inherit libpq settings that can supply passwords or redirect the probe.
    system_keys = {"PATH", "SYSTEMROOT", "WINDIR", "LANG", "LANGUAGE", "LC_ALL", "LC_CTYPE"}
    env = {key: value for key, value in os.environ.items() if key.upper() in system_keys}
    env["PGPASSFILE"] = os.devnull
    env["PGSSLCERTMODE"] = "disable"
    try:
        result = subprocess.run(
            ["pg_isready", "-q", "-h", host, "-p", str(port), "-t", "3"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "unavailable"
    return {0: "ready", 1: "rejecting", 2: "no response"}.get(result.returncode, "unavailable")
