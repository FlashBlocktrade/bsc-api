#!/usr/bin/env bash
# Submit to BSC mainnet. Even 0 BNB transfers cost gas on inclusion.
set -euo pipefail
if [[ ${BSC_CONFIRM_MAINNET:-} != 1 ]]; then
  echo "Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet" >&2
  exit 1
fi
: "${FLASH_BLOCK_API_KEY:?Set FLASH_BLOCK_API_KEY}"
: "${BSC_PRIVATE_KEY:?Set BSC_PRIVATE_KEY}"

# Keep fbl_v1.proto alongside the script when copying it.
dir=$(dirname "${BASH_SOURCE[0]:-main.sh}")
proto="$dir/../../../../proto"
if [[ -f "$dir/fbl_v1.proto" ]]; then proto=$dir; fi

# Sign locally with eth-account. Keep private keys out of arguments and requests.
body=$(uv run --no-project --with eth-account==0.13.7 python - <<'PYTHON'
import json
import os
from urllib.request import Request, urlopen
from eth_account import Account
import rlp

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

txs = [sign(nonce, wallet.address)]
txs.append(sign(nonce + 1, wallet.address))
# Encode a list even for one transaction. Typed envelopes are byte strings.
payload = rlp.encode([rlp.decode(tx) if tx[0] >= 0xC0 else tx for tx in txs]).hex()
print(json.dumps({"transactions": payload}))
PYTHON
)
unset BSC_PRIVATE_KEY

grpcurl -import-path "$proto" -proto fbl_v1.proto \
  -expand-headers -H 'apikey: ${FLASH_BLOCK_API_KEY}' \
  -d @ bscbuilder.flashblock.trade:443 blockchain.Gateway/SendTxs <<< "$body"
