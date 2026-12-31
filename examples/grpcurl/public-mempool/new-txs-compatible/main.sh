#!/usr/bin/env bash
# Read-only subscription. Press Ctrl+C to stop.
set -euo pipefail
: "${FLASH_BLOCK_API_KEY:?Set FLASH_BLOCK_API_KEY}"

# Keep fbl_v1.proto alongside the script when copying it.
dir=$(dirname "${BASH_SOURCE[0]:-main.sh}")
proto="$dir/../../../../proto"
if [[ -f "$dir/fbl_v1.proto" ]]; then proto=$dir; fi

grpcurl -import-path "$proto" -proto fbl_v1.proto \
  -expand-headers -H 'apikey: ${FLASH_BLOCK_API_KEY}' \
  -d '{}' bscbuilder.flashblock.trade:443 blockchain.Gateway/NewTxs
