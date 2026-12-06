#!/usr/bin/env bash
# Exercises bin/cfgmerge against temporary fixtures. No network access.
set -euo pipefail

ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

pass=0
fail=0

check() {
  local label=$1 expected=$2 actual=$3
  if [ "$expected" = "$actual" ]; then
    pass=$((pass + 1))
  else
    fail=$((fail + 1))
    printf 'FAIL %s\n  expected: %s\n  actual:   %s\n' "$label" "$expected" "$actual"
  fi
}

cat >"$WORK/base.json" <<'JSON'
{
  "debug": true,
  "records": [{"name": "api", "type": "A"}],
  "zone": {"origin": "internal.", "ttl": 300}
}
JSON

cat >"$WORK/prod.json" <<'JSON'
{
  "debug": null,
  "records": [{"name": "api", "type": "A"}, {"name": "mail", "type": "MX"}],
  "zone": {"ttl": 60}
}
JSON

merged=$("$ROOT/bin/cfgmerge" -q -c "$WORK/base.json" "$WORK/prod.json")
check "deep merge" \
  '{"records":[{"name":"api","type":"A"},{"name":"mail","type":"MX"}],"zone":{"origin":"internal.","ttl":60}}' \
  "$merged"

cat >"$WORK/defaults.toml" <<'TOML'
[resolver]
timeout_ms = 800
retries = 3
TOML

with_defaults=$("$ROOT/bin/cfgmerge" -q -c -t "$WORK/defaults.toml" "$WORK/base.json")
case $with_defaults in
  *'"resolver":{"retries":3,"timeout_ms":800}'*) pass=$((pass + 1)) ;;
  *)
    fail=$((fail + 1))
    printf 'FAIL toml defaults\n  actual: %s\n' "$with_defaults"
    ;;
esac

printf '{"zone": ' >"$WORK/broken.json"
if "$ROOT/bin/cfgmerge" -q "$WORK/broken.json" >/dev/null 2>&1; then
  fail=$((fail + 1))
  printf 'FAIL broken json should exit 2\n'
else
  pass=$((pass + 1))
fi

"$ROOT/bin/cfgmerge" -q -o "$WORK/out.json" "$WORK/base.json"
check "output file" "true" "$(test -s "$WORK/out.json" && echo true || echo false)"

printf '%s passed, %s failed\n' "$pass" "$fail"
[ "$fail" -eq 0 ]
