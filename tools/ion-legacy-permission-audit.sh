#!/bin/bash
set -euo pipefail

ROOT="${1:?Usage: permission-audit.sh SYSTEM_ROOT}"
test -d "$ROOT" || exit 1

echo "=== ION SYSTEM PERMISSION AUDIT ==="

FAILED=0

# Public runtime directories must be traversable by
# unprivileged services. Private directories outside
# these trees are intentionally excluded.
for path in \
  "$ROOT" \
  "$ROOT/etc" \
  "$ROOT/usr" \
  "$ROOT/usr/lib" \
  "$ROOT/usr/share"
do
  if [ ! -d "$path" ] || [ ! -x "$path" ]; then
    echo "FAIL: missing/inaccessible: $path"
    FAILED=1
  fi
done

for subtree in \
  "$ROOT/usr" \
  "$ROOT/etc/dbus-1" \
  "$ROOT/etc/systemd"
do
  [ -d "$subtree" ] || continue

  while IFS= read -r -d '' dir; do
    mode=$(stat -c '%a' "$dir")
    if (( (8#$mode & 0005) != 0005 )); then
      echo "FAIL: $mode $dir"
      FAILED=1
    fi
  done < <(find "$subtree" -type d -print0)
done

if [ "$FAILED" -ne 0 ]; then
  echo "PERMISSION_AUDIT=FAIL"
  exit 1
fi

echo "PERMISSION_AUDIT=PASS"
