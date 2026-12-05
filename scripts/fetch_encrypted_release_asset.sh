#!/bin/sh
# Request the release asset on the runner so GitHub issues any redirect at download time.
set -eu

asset_id=${1:-}
case "$asset_id" in
    ''|*[!0-9]*)
        printf '%s\n' 'Supply a numeric GitHub release asset ID.' >&2
        exit 2
        ;;
esac
destination=${2:?Supply a destination path.}
: "${GH_TOKEN:?Supply the job’s read-only GitHub token.}"
: "${GITHUB_API_URL:?Run with a configured GitHub API URL.}"
: "${GITHUB_REPOSITORY:?Run with a configured GitHub repository.}"

umask 077
copy=$(mktemp "$destination.XXXXXXXX")
trap 'rm -f -- "$copy"' EXIT
url="$GITHUB_API_URL/repos/$GITHUB_REPOSITORY/releases/assets/$asset_id"
printf 'header = "Authorization: Bearer %s"\n' "$GH_TOKEN" |
    curl --config - --header 'Accept: application/octet-stream' \
        --proto '=https' --proto-redir '=https' --fail --silent --show-error --location \
        --retry 3 --output "$copy" "$url"
test -s "$copy"
mv -- "$copy" "$destination"
