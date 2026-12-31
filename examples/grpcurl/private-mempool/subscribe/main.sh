#!/usr/bin/env bash
# Read-only subscription. Press Ctrl+C to stop.
set -euo pipefail
: "${FLASH_BLOCK_API_KEY:?Set FLASH_BLOCK_API_KEY}"

# Keep searcher.proto alongside the script when copying it.
dir=$(dirname "${BASH_SOURCE[0]:-main.sh}")
proto="$dir/../../../../proto"
if [[ -f "$dir/searcher.proto" ]]; then proto=$dir; fi

grpcurl -import-path "$proto" -proto searcher.proto \
  -expand-headers -H 'authorization: Bearer ${FLASH_BLOCK_API_KEY}' \
  -d '{}' bscbuilder.flashblock.trade:443 fbl.bsc.searcher.v1.Searcher/SubscribeMempool
