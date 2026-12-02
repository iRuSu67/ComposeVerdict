#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export COMPOSE_FILE="$PWD/tests/fixture/compose.yaml"
export COMPOSE_PROJECT_NAME="composeverdict_test_$(python -c 'import uuid; print(uuid.uuid4().hex)')"
export FIXTURE_PASSWORD="$(python -c 'import secrets; print(secrets.token_hex(24))')"
export FIXTURE_HOST=localhost FIXTURE_PORT=5432
trap 'docker compose down --volumes --remove-orphans' EXIT

assert_check() {
    local expected_code=$1 output actual_code=0
    shift
    output=$(python -m composeverdict compose --app app --db db --db-port 5432) || actual_code=$?
    echo "$output"
    [[ $actual_code == "$expected_code" ]]
    for message in "$@"; do
        grep -Fq -- "$message" <<< "$output"
    done
}

docker compose up -d --wait
assert_check 1 'Configured loopback:5432 from app: connection refused' \
    'Expected db:5432 from app: TCP accepted' 'Set DB_HOST=db'

export FIXTURE_HOST=db FIXTURE_PORT=15432
docker compose up -d --no-deps app
assert_check 1 'Configured db:15432 from app: connection refused' \
    'Expected db:5432 from app: TCP accepted' 'Set DB_PORT=5432'

export FIXTURE_PORT=5432
docker compose up -d --no-deps app
docker compose stop db
assert_check 1 'Database service db: exited' 'bring the service up'

docker compose up -d --wait
assert_check 0 'Database service db: running' 'Configured db:5432 from app: TCP accepted' \
    'Service identity and authentication are unchecked'
