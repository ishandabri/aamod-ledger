#!/usr/bin/env bash
set -eu
repo="$1"; tag="$2"; env_file="$3"; compose_file="$4"; project="$5"
cd "$repo"
git fetch --tags origin
git rev-parse --verify "refs/tags/$tag^{commit}" >/dev/null
test "$(git cat-file -t "refs/tags/$tag")" = tag
release="$(mktemp -d)"
trap 'rm -rf "$release"' EXIT
git archive "$tag" | tar -x -C "$release"
docker compose --env-file "$repo/$env_file" -f "$release/$compose_file" -p "$project" config --quiet
docker compose --env-file "$repo/$env_file" -f "$release/$compose_file" -p "$project" up -d --build --remove-orphans --wait
curl --fail --silent --show-error http://localhost:6100/api/health >/dev/null
echo "Raspberry Pi deployment completed for $tag"
