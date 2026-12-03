import ipaddress
import json
import os
import re
import socket
import sys


def valid_host(value):
    if not value:
        return False
    if ":" in value:
        try:
            ipaddress.IPv6Address(value)
            return "%" not in value or bool(re.fullmatch(r"[\w.-]+", value.split("%", 1)[1]))
        except ValueError:
            return False
    try:
        hostname = value.removesuffix(".").encode("idna").decode("ascii")
    except UnicodeError:
        return False
    return len(hostname) <= 253 and all(
        re.fullmatch(r"[A-Za-z0-9_](?:[A-Za-z0-9_-]{0,61}[A-Za-z0-9_])?", label)
        for label in hostname.split(".")
    ) and bool(re.fullmatch(r"[\w.-]+", value))


def valid_port(value):
    return bool(value and re.fullmatch(r"[0-9]{1,5}", value) and 1 <= int(value) <= 65535)


def probe(host, port):
    try:
        with socket.create_connection((host, port), timeout=3):
            return "TCP accepted"
    except socket.gaierror:
        return "DNS failure"
    except ConnectionRefusedError:
        return "connection refused"
    except TimeoutError:
        return "timeout"
    except (OSError, UnicodeError):
        return "socket error"


def observe(db, db_port):
    host = os.environ.get("DB_HOST")
    port = os.environ.get("DB_PORT")
    expected = probe(db, db_port)
    if not valid_host(host) or not valid_port(port):
        return [None, None, None, expected]
    number = int(port)
    if host.lower() == db.lower():
        host_kind = "expected"
    elif host.lower() in {"localhost", "127.0.0.1", "::1"}:
        host_kind = "loopback"
    else:
        return ["different", number, None, expected]
    configured = expected if host_kind == "expected" and number == db_port else probe(host, number)
    return [host_kind, number, configured, expected]


if __name__ == "__main__":
    print(json.dumps(observe(sys.argv[1], int(sys.argv[2]))))
