#!/usr/bin/env bash
# Submit to BSC mainnet. Even 0 BNB transfers cost gas on inclusion.
set -euo pipefail
if [[ ${BSC_CONFIRM_MAINNET:-} != 1 ]]; then
  echo "Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet" >&2
  exit 1
fi
: "${RPC_URL:?Set RPC_URL}"
: "${BSC_PRIVATE_KEY:?Set BSC_PRIVATE_KEY}"

# Sign locally with eth-account. Keep private keys out of arguments and requests.
body=$(uv run --no-project --with eth-account==0.13.7 python - <<'PYTHON'
import json
import os
from urllib.request import Request, urlopen
from eth_account import Account

key = os.environ["BSC_PRIVATE_KEY"]
if len(key.removeprefix("0x")) != 64:
    raise SystemExit("Expected 64 hex digits in BSC_PRIVATE_KEY")
try:
    wallet = Account.from_key(key)
except (ValueError, TypeError):
    raise SystemExit("Invalid BSC_PRIVATE_KEY") from None

def rpc(method, params):
    data = json.dumps(dict(jsonrpc="2.0", id=1, method=method, params=params)).encode()
    req = Request(os.environ["RPC_URL"], data, {"Content-Type": "application/json"})
    with urlopen(req, timeout=10) as response:
        return int(json.load(response)["result"], 16)

if rpc("eth_chainId", []) != 56:
    raise SystemExit("Expected BSC mainnet")
nonce = rpc("eth_getTransactionCount", [wallet.address, "pending"])

def sign(n, to, value=0):
    tx = dict(chainId=56, nonce=n, to=to, value=value, gas=21000, gasPrice=100_000_000)
    return wallet.sign_transaction(tx).raw_transaction

raw = "0x" + sign(nonce, wallet.address).hex()
params = [raw]
print(json.dumps(dict(jsonrpc="2.0", id=1, method="eth_sendRawTransactionSync", params=params)))
PYTHON
)
unset BSC_PRIVATE_KEY

curl -fsS --max-time 60 "$RPC_URL" \
  -H 'Content-Type: application/json' --data-binary @- <<< "$body" | \
  jq -e 'if .error then error(.error.message) else .result end'
