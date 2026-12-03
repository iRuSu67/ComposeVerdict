"""Run the installed CLI against two disposable loopback ports."""

import socket
import subprocess


def main():
    with socket.socket() as closed, socket.socket() as live:
        closed.bind(("127.0.0.1", 0))
        live.bind(("127.0.0.1", 0))
        live.listen()
        primary, alternate = closed.getsockname()[1], live.getsockname()[1]
        command = ["composeverdict", "check", "--host", "127.0.0.1", "--port", str(primary),
                   "--alternate-port", str(alternate)]
        print(" ".join(command), flush=True)
        result = subprocess.run(command, capture_output=True, text=True, timeout=15)
        print(result.stdout, end="")
        for evidence in (f"{primary} - connection refused", f"{alternate} - TCP accepted",
                         "authentication are unchecked", "Verify that the alternate port is your database"):
            if result.returncode != 1 or evidence not in result.stdout:
                raise SystemExit(f"Expected a wrong-port finding with evidence: {evidence}")


if __name__ == "__main__":
    main()
