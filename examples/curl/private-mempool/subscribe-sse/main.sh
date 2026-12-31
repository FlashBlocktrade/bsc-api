#!/usr/bin/env bash
# Read-only subscription. Press Ctrl+C to stop.
set -euo pipefail
: "${FLASH_BLOCK_API_KEY:?Set FLASH_BLOCK_API_KEY}"

curl -fsSN https://bscbuilder.flashblock.trade/stream \
  -H 'Accept: text/event-stream' \
  -H @<(printf 'Authorization: Bearer %s\n' "$FLASH_BLOCK_API_KEY")
