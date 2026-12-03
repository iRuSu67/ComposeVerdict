import json
from pathlib import Path
import subprocess

from .advice import ADVICE


def docker(*args, source=None):
    try:
        return subprocess.run(
            ["docker", "compose", *args], input=source, text=True, encoding="utf-8",
            errors="replace", capture_output=True, timeout=30,
        )
    except FileNotFoundError:
        raise RuntimeError("Docker CLI unavailable. Use check for a local TCP test.") from None
    except (OSError, subprocess.TimeoutExpired):
        raise RuntimeError("Compose command failed or timed out. Check the local Docker daemon.") from None


def diagnose(args):
    try:
        return check_project(args)
    except RuntimeError as error:
        print(error)
        return 2


def check_project(args):
    state = docker("ps", "--all", "--format", "{{.State}}", args.db)
    if state.returncode:
        raise RuntimeError("Cannot inspect the database service. Check the project, service name and daemon.")
    states = state.stdout.split()
    known_states = {"running", "exited", "created", "paused", "restarting", "removing", "dead"}
    if len(states) > 1 or any(item not in known_states for item in states):
        raise RuntimeError("Expected one database container with a recognizable Compose state.")
    status = states[0] if states else "absent"
    print(f"Database service {args.db}: {status}.")
    if status != "running":
        print("Check the database service logs and bring the service up before testing connectivity.")
        return 1

    source = Path(__file__).with_name("probe.py").read_text(encoding="utf-8")
    result = docker("exec", "-T", args.app, "python3", "-I", "-", args.db, str(args.db_port), source=source)
    if result.returncode == 127:
        raise RuntimeError("Cannot start python3 inside the app. The probe requires python3 on its PATH.")
    if result.returncode:
        raise RuntimeError("App probe unavailable. Check that the app is running and python3 is installed in it.")

    try:
        response = json.loads(result.stdout)
        if not isinstance(response, list):
            raise ValueError
        kind, port, configured, expected = response
        if expected not in ADVICE or kind not in (None, "expected", "loopback", "different"):
            raise ValueError
        if kind is not None and (type(port) is not int or not 1 <= port <= 65535):
            raise ValueError
        if kind in ("expected", "loopback") and configured not in ADVICE:
            raise ValueError
        if kind in (None, "different") and configured is not None:
            raise ValueError
    except (ValueError, TypeError):
        raise RuntimeError("Invalid response from the in-container Python probe.") from None

    print(f"Expected {args.db}:{args.db_port} from app: {expected}. {ADVICE[expected]}")
    if kind is None:
        print("Missing or invalid DB_HOST or DB_PORT. Check both in the running app.")
        return 1
    if kind == "different":
        print("DB_HOST differs from the named database service. Verify the intended host. Configured endpoint untested.")
        return 1
    host_label = args.db if kind == "expected" else "loopback"
    print(f"Configured {host_label}:{port} from app: {configured}.")
    if kind == "expected" and port == args.db_port:
        return int(expected != "TCP accepted")
    if expected == "TCP accepted" and configured != "TCP accepted":
        print("Confirm the responding service is your database before applying these settings.")
        if kind != "expected":
            print(f"Set DB_HOST={args.db} to reach the named database service.")
        if port != args.db_port:
            print(f"Set DB_PORT={args.db_port} to use the service's internal port.")
    else:
        print("Configured and expected endpoints differ. Verify the intended database before changing settings.")
    return 1
