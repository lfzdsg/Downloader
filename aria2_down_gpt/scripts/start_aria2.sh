#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."

ARIA2="$PWD/vendor/aria2/aria2c"
if [ ! -x "$ARIA2" ]; then
  echo "aria2c not found: $ARIA2"
  echo "Please put aria2c in vendor/aria2 first and make it executable."
  exit 1
fi

"$ARIA2" --conf-path="$PWD/config/aria2.conf" --enable-rpc=true --rpc-listen-port=6800
