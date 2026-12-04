#!/usr/bin/env bash
set -euo pipefail

version=${1:?Release version is required}
revision=${2:?Commit SHA is required}
image=ghcr.io/taikkuus/fantasy-lifepath
semver='^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-rc\.[1-9][0-9]*)?$'

if [[ ! $version =~ $semver || ! $revision =~ ^[0-9a-f]{40}$ ]]; then
  echo "Expected a stable semver or -rc.N prerelease and a full commit SHA." >&2
  exit 1
fi

printf '%s:%s\n' "$image" "$version"
printf '%s:sha-%s\n' "$image" "$revision"
if [[ $version != *-rc.* ]]; then
  printf '%s:latest\n' "$image"
fi
