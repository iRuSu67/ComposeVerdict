import argparse
import re

from . import __version__
from .advice import ADVICE
from .compose import diagnose
from .postgres import MESSAGES, readiness
from .probe import probe, valid_host, valid_port


def port(value):
    if not valid_port(value):
        raise argparse.ArgumentTypeError("expected a port from 1 to 65535")
    return int(value)


def host(value):
    if not valid_host(value):
        raise argparse.ArgumentTypeError("expected a hostname or IP address")
    return value


def check(args):
    address = f"[{args.host}]" if ":" in args.host else args.host
    results = []
    postgres_results = []
    for number in (args.port, args.alternate_port):
        if number is not None:
            result = probe(args.host, number)
            print(f"{address}:{number} - {result}. {ADVICE[result]}")
            results.append(result)
            if args.postgres:
                status = readiness(args.host, number) if result == "TCP accepted" else None
                postgres_results.append(status)
                if status is not None:
                    print(f"{address}:{number} - {MESSAGES[status]}")
    if args.postgres:
        primary = postgres_results[0]
        if primary not in ("ready", "unavailable") and postgres_results[1:] == ["ready"]:
            print("PostgreSQL is accepting connections on the alternate port. "
                  "Confirm it is the intended instance before updating your app configuration.")
        return 0 if primary == "ready" else 2 if primary == "unavailable" else 1
    if results == ["connection refused", "TCP accepted"]:
        print("Verify that the alternate port is your database before changing the app configuration.")
    return int(results[0] != "TCP accepted")


def service(value):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", value):
        raise argparse.ArgumentTypeError("expected a Compose service name")
    return value


class Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, allow_abbrev=False, **kwargs)

    def error(self, message):
        # argparse can include raw positional arguments or a mistyped command.
        if message.startswith("unrecognized arguments:") or "invalid choice:" in message:
            message = "unrecognized command or argument (see --help)"
        elif "ignored explicit argument" in message:
            message = "this option does not accept a value (see --help)"
        super().error(message)


def main():
    parser = Parser(prog="composeverdict", description="Diagnose TCP reachability to a database endpoint.",
                    epilog="Exit codes: 0 reachable, 1 finding, 2 invalid input or diagnostic unavailable.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(required=True)
    local = commands.add_parser("check", help="test TCP from this machine")
    local.add_argument("--host", type=host, required=True, help="database hostname or IP address")
    local.add_argument("--port", type=port, required=True, help="primary TCP port (1-65535)")
    local.add_argument("--alternate-port", type=port, help="compare one known port on the same host")
    local.add_argument("--postgres", action="store_true", help="check PostgreSQL readiness with pg_isready")
    local.set_defaults(run=check)
    compose = commands.add_parser("compose", help="test TCP from a running Compose app")
    compose.add_argument("--app", type=service, required=True, help="running app service with python3")
    compose.add_argument("--db", type=service, required=True, help="expected database service")
    compose.add_argument("--db-port", type=port, required=True, help="internal TCP port of the database")
    compose.set_defaults(run=diagnose)
    args = parser.parse_args()
    if args.run == check and args.alternate_port == args.port:
        local.error("choose an alternate port different from the primary port")
    return args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
