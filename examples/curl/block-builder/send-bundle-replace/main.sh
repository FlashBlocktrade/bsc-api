#!/usr/bin/env bash
# Running this sends submission, replacement and cancellation requests to BSC mainnet.
# Forwarded transactions may still land and cost gas plus a 0.0002 BNB tip.
set -euo pipefail
if [[ ${BSC_CONFIRM_MAINNET:-} != 1 ]]; then
  echo "Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet" >&2
  exit 1
fi
: "${FLASH_BLOCK_API_KEY:?Set FLASH_BLOCK_API_KEY}"
: "${BSC_PRIVATE_KEY:?Set BSC_PRIVATE_KEY}"

# Sign locally with eth-account. Keep private keys out of arguments and requests.
requests=$(uv run --no-project --with eth-account==0.13.7 python - <<'PYTHON'
import json
import os
import sys
from uuid import uuid4
from urllib.request import Request, urlopen
from eth_account import Account
from eth_utils import to_checksum_address

key = os.environ["BSC_PRIVATE_KEY"]
if len(key.removeprefix("0x")) != 64:
    raise SystemExit("Expected 64 hex digits in BSC_PRIVATE_KEY")
try:
    wallet = Account.from_key(key)
except (ValueError, TypeError):
    raise SystemExit("Invalid BSC_PRIVATE_KEY") from None

def rpc(method, params):
    data = json.dumps(dict(jsonrpc="2.0", id=1, method=method, params=params)).encode()
    req = Request("https://bsc.flashblock.trade/", data, {"Content-Type": "application/json"})
    with urlopen(req, timeout=10) as response:
        return int(json.load(response)["result"], 16)

if rpc("eth_chainId", []) != 56:
    raise SystemExit("Expected BSC mainnet")
nonce = rpc("eth_getTransactionCount", [wallet.address, "pending"])

def sign(n, to, value=0, price=100_000_000):
    tx = dict(chainId=56, nonce=n, to=to, value=value, gas=21000, gasPrice=price)
    return wallet.sign_transaction(tx).raw_transaction.to_0x_hex()

# Raise the gas price of the self-transfer for the replacement. Keep both original nonces.
first = sign(nonce, wallet.address)
replacement = sign(nonce, wallet.address, price=200_000_000)
recipient = to_checksum_address("0x57680905680223b2ed4b991fa668acdaa386f55f")
tip = sign(nonce + 1, recipient, 200_000_000_000_000)
target = hex(rpc("eth_blockNumber", []) + 20)
uuid = str(uuid4())
print("replacementUuid", uuid, file=sys.stderr)

# Reuse the UUID and API key. Send the full list to replace a bundle or an empty array to cancel it.
for version, txs in [(1, [first, tip]), (2, [replacement, tip]), (3, [])]:
    bundle = dict(replacementUuid=uuid, replacementNonce=version, txs=txs)
    if txs:
        bundle["blockNumber"] = target
    print(json.dumps(dict(jsonrpc="2.0", id=version, method="eth_sendBundle", params=[bundle])))
PYTHON
)
unset BSC_PRIVATE_KEY

while IFS= read -r body; do
  expected=$(jq -r 'if .params[0].txs == [] then "cancellationAccepted" else "accepted" end' <<< "$body")
  curl -fsS --max-time 15 https://bscbuilder.flashblock.trade/ \
    -H @<(printf 'Authorization: Bearer %s\n' "$FLASH_BLOCK_API_KEY") \
    -H 'Content-Type: application/json' --data-binary @- <<< "$body" | \
    jq -e --arg expected "$expected" '
      if .error then error(.error.message)
      elif .result.status == $expected then .result
      else error("Expected " + $expected) end'
done <<< "$requests"
