#!/usr/bin/env bash
# Bootstrap the production app schema once from the reviewed Stage 2 custom dump.
set -euo pipefail

snapshot=${1:?Supply a reviewed PostgreSQL custom-format dump.}
: "${PGDATABASE:?Set PGDATABASE to the direct TLS connection URL.}"
if [[ "$(psql --dbname="$PGDATABASE" -X -At -v ON_ERROR_STOP=1 -c "SELECT to_regclass('public.service_requests') IS NULL")" != t ]]; then
    printf '%s\n' 'The history schema already exists. Use the refresh workflow for updates.' >&2
    exit 1
fi

psql --dbname="$PGDATABASE" -X -q -v ON_ERROR_STOP=1 -c 'CREATE EXTENSION IF NOT EXISTS postgis'
# Neon owns its installed extension objects. Restore the application schema and skip
# the standard PostGIS reference table, which Neon has already populated.
pg_restore --list "$snapshot" | awk '!/ TABLE DATA public spatial_ref_sys /' > "$snapshot.toc"
pg_restore --use-list="$snapshot.toc" --schema=public --no-owner --no-privileges --no-comments \
    --exit-on-error --single-transaction --dbname="$PGDATABASE" "$snapshot"

psql --dbname="$PGDATABASE" -X -q -v ON_ERROR_STOP=1 -c 'ANALYZE service_requests; ANALYZE routing;'
expected=426261
actual="$(psql --dbname="$PGDATABASE" -X -At -v ON_ERROR_STOP=1 -c 'SELECT count(*) FROM service_requests')"
if [[ "$actual" != "$expected" ]]; then
    printf 'The Stage 2 snapshot should contain %s rows. Restored %s.\n' "$expected" "$actual" >&2
    exit 1
fi

printf '### Hosted 311 snapshot\n\n'
printf '%s\n' '| Postgres | PostGIS | Requests | In-scope routes | Database bytes |' \
    '| --- | --- | ---: | ---: | ---: |'
psql --dbname="$PGDATABASE" -X -At -F ' | ' -v ON_ERROR_STOP=1 <<'SQL' | sed 's/^/| /; s/$/ |/'
SELECT current_setting('server_version') AS postgres,
       postgis_lib_version() AS postgis,
       (SELECT count(*) FROM service_requests) AS requests,
       (SELECT count(*) FROM routing WHERE in_scope) AS in_scope_routes,
       pg_database_size(current_database()) AS database_bytes;
SQL
