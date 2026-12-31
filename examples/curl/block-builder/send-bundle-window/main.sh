#!/usr/bin/env bash
# Running this submits to BSC mainnet. Send 0 BNB to yourself, then 0.0002 BNB to the Builder Tip EOA.
# The tip is a bid and does not guarantee inclusion. Both transactions also cost gas on inclusion.
set -euo pipefail
if [[ ${BSC_CONFIRM_MAINNET:-} != 1 ]]; then
  echo "Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet" >&2
  exit 1
fi
: "${FLASH_BLOCK_API_KEY:?Set FLASH_BLOCK_API_KEY}"
: "${BSC_PRIVATE_KEY:?Set BSC_PRIVATE_KEY}"

# Sign locally with eth-account. Keep private keys out of arguments and requests.
body=$(uv run --no-project --with eth-account==0.13.7 python - <<'PYTHON'
import json
import os
import time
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

def sign(n, to, value=0):
    tx = dict(chainId=56, nonce=n, to=to, value=value, gas=21000, gasPrice=100_000_000)
    return wallet.sign_transaction(tx).raw_transaction

raw = "0x" + sign(nonce, wallet.address).hex()
recipient = to_checksum_address("0x57680905680223b2ed4b991fa668acdaa386f55f")
tip_wei = 200_000_000_000_000  # The suggested tip for this example is 0.0002 BNB
tip = "0x" + sign(nonce + 1, recipient, tip_wei).hex()

# Target only the fourth block after the current head. Its timestamp must not exceed the current time plus 30 seconds.
head = rpc("eth_blockNumber", [])
params = [{
    "txs": [raw, tip],
    "blockNumber": hex(head + 4),
    "maxTimestamp": int(time.time()) + 30,
}]
print(json.dumps(dict(jsonrpc="2.0", id=1, method="eth_sendBundle", params=params)))
PYTHON
)
unset BSC_PRIVATE_KEY

curl -fsS --max-time 15 https://bscbuilder.flashblock.trade/ \
  -H @<(printf 'Authorization: Bearer %s\n' "$FLASH_BLOCK_API_KEY") \
  -H 'Content-Type: application/json' --data-binary @- <<< "$body" | \
  jq -e 'if .error then error(.error.message) else .result end'
