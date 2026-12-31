#!/usr/bin/env bash
# Mainnet bid. Read a target hash and one signed backrun from stdin. Inclusion costs gas and the bid.
set -euo pipefail
if [[ ${BSC_CONFIRM_MAINNET:-} != 1 ]]; then
  echo "Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet" >&2
  exit 1
fi
: "${FLASH_BLOCK_API_KEY:?Set FLASH_BLOCK_API_KEY}"

# Keep searcher.proto alongside the script when copying it.
dir=$(dirname "${BASH_SOURCE[0]:-main.sh}")
proto="$dir/../../../../proto"
if [[ -f "$dir/searcher.proto" ]]; then proto=$dir; fi

offer=$(jq -ces '
  if length == 1 and (.[0].hash | test("^0x[0-9a-fA-F]{64}$"))
     and (.[0].txs | type == "array" and length == 1)
     and (.[0].txs[0] | test("^0x([0-9a-fA-F]{2})+$"))
  then .[0] | {hash, txs} else error("Expected hash and one signed transaction") end')
grpcurl -import-path "$proto" -proto searcher.proto \
  -expand-headers -H 'authorization: Bearer ${FLASH_BLOCK_API_KEY}' \
  -d @ bscbuilder.flashblock.trade:443 fbl.bsc.searcher.v1.Searcher/SendMevBundle <<< "$offer"
