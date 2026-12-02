import argparse
import re

from .advice import ADVICE
from .compose import diagnose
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
    for number in (args.port, args.alternate_port):
        if number is not None:
            result = probe(args.host, number)
            print(f"{address}:{number} - {result}. {ADVICE[result]}")
            results.append(result)
    if results == ["connection refused", "TCP accepted"]:
        print("Verify that the alternate port is your database before changing the app configuration.")
    return int(results[0] != "TCP accepted")


def service(value):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", value):
        raise argparse.ArgumentTypeError("expected a Compose service name")
    return value


def main():
    parser = argparse.ArgumentParser(prog="composeverdict")
    commands = parser.add_subparsers(required=True)
    local = commands.add_parser("check", help="test TCP from this machine")
    local.add_argument("--host", type=host, required=True)
    local.add_argument("--port", type=port, required=True)
    local.add_argument("--alternate-port", type=port)
    local.set_defaults(run=check)
    compose = commands.add_parser("compose", help="test TCP from a running Compose app")
    compose.add_argument("--app", type=service, required=True)
    compose.add_argument("--db", type=service, required=True)
    compose.add_argument("--db-port", type=port, required=True)
    compose.set_defaults(run=diagnose)
    args = parser.parse_args()
    return args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
