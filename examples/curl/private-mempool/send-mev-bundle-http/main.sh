#!/usr/bin/env bash
# Mainnet bid. Read a target hash and one signed backrun from stdin. Inclusion costs gas and the bid.
set -euo pipefail
if [[ ${BSC_CONFIRM_MAINNET:-} != 1 ]]; then
  echo "Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet" >&2
  exit 1
fi
: "${FLASH_BLOCK_API_KEY:?Set FLASH_BLOCK_API_KEY}"

offer=$(jq -ces '
  if length == 1 and (.[0].hash | test("^0x[0-9a-fA-F]{64}$"))
     and (.[0].txs | type == "array" and length == 1)
     and (.[0].txs[0] | test("^0x([0-9a-fA-F]{2})+$"))
  then .[0] | {hash, txs} else error("Expected hash and one signed transaction") end')
body=$(jq -c '{jsonrpc:"2.0", id:1, method:"eth_sendMevBundle", params:[.]}' <<< "$offer")
curl -fsS --max-time 15 https://bscbuilder.flashblock.trade/ \
  -H @<(printf 'Authorization: Bearer %s\n' "$FLASH_BLOCK_API_KEY") \
  -H 'Content-Type: application/json' --data-binary @- <<< "$body" | \
  jq -e 'if .error then error(.error.message) else .result end'
