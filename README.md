# ComposeVerdict

## Quick start without Docker

From this checkout, use Python 3.11 or later on Windows or Linux. The CLI uses only the standard library.

```sh
python -m composeverdict check --host 127.0.0.1 --port 5432
```

Sample output for a refused connection:

```text
127.0.0.1:5432 - connection refused. Check that the database is running and listening on this address and port.
```

To compare one known alternate, append `--alternate-port 15432`. The check connects from the machine running the CLI to the supplied host and ports. DNS uses the system resolver. Each TCP connection attempt has a three-second timeout. An accepted connection leaves database identity, TLS and authentication unchecked.

## Optional Docker Compose mode

Use a local Docker daemon, Compose v2, a running app with `python3` on its PATH, and a single database service container. Supply the service name and the database's **internal** port. The prototype fixture uses a Python app and PostgreSQL.

```sh
python -m composeverdict compose --app app --db db --db-port 5432
```

Compose selects the project as it would for `docker compose ps` in your shell. To use another project's file from this checkout, set `COMPOSE_FILE` to its absolute path and use the same project name you used to start it.

The CLI reads database container state separately. It runs a Python probe inside the app with the container's effective `DB_HOST` and `DB_PORT`. It compares TCP results for that endpoint and the expected one, reporting a setting change only when the configured endpoint fails and the expected endpoint accepts. Custom hostnames from the app environment are hidden. The probe needs both variables and cannot see settings computed inside the application's own process. It sends no credentials, performs no authentication, and leaves configuration files untouched.

Exit codes are `0` for TCP success on the primary endpoint (in Compose, a matching endpoint and running database), `1` for a connectivity or configuration finding, and `2` for invalid arguments or an unavailable diagnostic.

## Verification

```sh
python -m unittest discover -s tests -v
```

The local suite uses loopback sockets and mocks. To run the four real scenarios on a Docker-enabled Linux host with Bash, run:

```sh
bash tests/compose-scenarios.sh
```

The script needs port 15432 free and the two fixture images available locally or pullable. It checks loopback misuse, a host-published port used inside the app, a stopped database, and a successful TCP connection. It prints each diagnosis and removes its disposable project and volumes on exit. GitHub Actions runs both commands on pushes and pull requests.
