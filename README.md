# ComposeVerdict

When an app can't reach its database, ComposeVerdict checks the configured host and port and suggests what to try next. It distinguishes DNS failure, connection refusal, timeout and an accepted TCP connection. Local checks run on Windows and Linux without Docker or third-party dependencies.

![Terminal demo showing a refused connection on port 64530 and TCP success on alternate port 64531, followed by advice to verify the database before changing settings.](docs/wrong-port-demo.gif)

<details>
<summary>Read the demo transcript</summary>

```text
composeverdict check --host 127.0.0.1 --port 64530 --alternate-port 64531
127.0.0.1:64530 - connection refused. Check that the database is running and listening on this address and port.
127.0.0.1:64531 - TCP accepted. Service identity and authentication are unchecked. Try your database client.
Verify that the alternate port is your database before changing the app configuration.
```

</details>

## Quick start without Docker

From the checkout, run a check with Python 3.11 or later:

```sh
python -m composeverdict check --host 127.0.0.1 --port 5432
```

To install the CLI in your active Python environment and reproduce the demo:

```sh
python -m pip install .
python tests/wrong_port_demo.py
```

The script reserves one loopback port without listening and starts a TCP listener on a second port. It runs the installed `composeverdict` command against both and closes the sockets on exit. The OS chooses the ports for each run.

Both entry points support `--help` and `--version`. Building from source needs setuptools. An already-built wheel installs offline with `python -m pip install --no-index path/to/composeverdict-0.1.0-py3-none-any.whl`.

Local checks use the system resolver and a three-second timeout per TCP connection attempt. Only the supplied host, primary port and optional alternate are checked. Run the command from the app's network environment for a representative result.

## Optional Docker Compose check

From the local Compose project directory, with the CLI installed:

```sh
composeverdict compose --app app --db db --db-port 5432
```

Use a local Docker daemon, Compose v2, one database container and a running app with Python 3.11+ available as `python3`. Supply the database's internal port even if the host publishes a different one. Compose uses your current project selection, including `COMPOSE_FILE` and `COMPOSE_PROJECT_NAME` if set.

The CLI reports database container state first. If it is running, the CLI executes a TCP probe **inside the app** using the container's effective `DB_HOST` and `DB_PORT`. For example, if `localhost:5432` refuses and `db:5432` accepts, it suggests confirming the service before setting `DB_HOST=db`. A configured host outside the named database service and app loopback is left unprobed. Settings computed privately by the app are outside the probe's view. The CLI leaves configuration untouched and sends no database credentials.

Exit codes apply to both entry points:

| Code | Meaning |
| --- | --- |
| 0 | Primary endpoint accepted TCP. In Compose, the database is also running and the configured endpoint matches. |
| 1 | Connectivity, service state or configuration finding, even when an alternate accepts. |
| 2 | Invalid arguments or diagnostic unavailable, such as a missing in-container interpreter. |

## Tests

```sh
python -m unittest discover -s tests -v
python tests/install_smoke.py
```

The first command works offline. The second builds a wheel (build tools may be downloaded), installs it offline in a disposable environment, and runs both entry points outside the source tree.

On Docker-enabled Linux, run `bash tests/compose-scenarios.sh` with port 15432 free. It uses disposable Python and PostgreSQL containers, asserts four diagnoses, and cleans up on exit. GitHub Actions runs the Docker-free checks on Windows and Linux and the real Compose scenarios on Ubuntu.
