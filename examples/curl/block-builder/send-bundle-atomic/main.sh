#!/usr/bin/env bash
# Running this submits to BSC mainnet. Approve PancakeSwap V2 Router to swap 0.0001 WBNB for USDT.
# Inclusion also costs a 0.0002 BNB tip and gas for three transactions.
# Set MIN_USDT_OUT_WEI from a quote using 18 decimal places for USDT.
set -euo pipefail
if [[ ${BSC_CONFIRM_MAINNET:-} != 1 ]]; then
  echo "Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet" >&2
  exit 1
fi
: "${FLASH_BLOCK_API_KEY:?Set FLASH_BLOCK_API_KEY}"
: "${BSC_PRIVATE_KEY:?Set BSC_PRIVATE_KEY}"
: "${MIN_USDT_OUT_WEI:?Set MIN_USDT_OUT_WEI}"

# Sign locally with eth-account. Keep private keys out of arguments and requests.
body=$(uv run --no-project --with eth-account==0.13.7 python - <<'PYTHON'
import json
import os
import time
from urllib.request import Request, urlopen

from eth_abi import encode
from eth_account import Account
from eth_utils import function_signature_to_4byte_selector

WBNB = "0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c"
USDT = "0x55d398326f99059fF775485246999027B3197955"
ROUTER = "0x10ED43C718714eb63d5aA57B78B54704E256024E"
TIP = "0x57680905680223B2ed4b991Fa668aCdaa386F55f"
AMOUNT_IN = 100_000_000_000_000

minimum = os.getenv("MIN_USDT_OUT_WEI", "")
if not minimum.isascii() or not minimum.isdecimal() or not 0 < int(minimum) < 2**256:
    raise SystemExit("Set MIN_USDT_OUT_WEI to a positive uint256")

key = os.environ["BSC_PRIVATE_KEY"]
if len(key.removeprefix("0x")) != 64:
    raise SystemExit("Expected 64 hex digits in BSC_PRIVATE_KEY")
try:
    account = Account.from_key(key)
except (ValueError, TypeError):
    raise SystemExit("Invalid BSC_PRIVATE_KEY") from None


def rpc(method, params):
    data = json.dumps(dict(jsonrpc="2.0", id=1, method=method, params=params)).encode()
    req = Request("https://bsc.flashblock.trade/", data, {"Content-Type": "application/json"})
    with urlopen(req, timeout=10) as response:
        return int(json.load(response)["result"], 16)


if rpc("eth_chainId", []) != 56:
    raise SystemExit("Expected BSC mainnet")
nonce = rpc("eth_getTransactionCount", [account.address, "pending"])

deadline = int(time.time()) + 120
approve = function_signature_to_4byte_selector("approve(address,uint256)") + encode(
    ["address", "uint256"], [ROUTER, AMOUNT_IN]
)
swap = function_signature_to_4byte_selector(
    "swapExactTokensForTokens(uint256,uint256,address[],address,uint256)"
) + encode(
    ["uint256", "uint256", "address[]", "address", "uint256"],
    [AMOUNT_IN, int(minimum), [WBNB, USDT], account.address, deadline],
)


def sign(n, to, gas, data=b"", value=0):
    tx = dict(chainId=56, nonce=n, to=to, gas=gas, gasPrice=100_000_000, data=data, value=value)
    return account.sign_transaction(tx).raw_transaction.to_0x_hex()


txs = [
    sign(nonce, WBNB, 60_000, approve),
    sign(nonce + 1, ROUTER, 200_000, swap),
    sign(nonce + 2, TIP, 21_000, value=200_000_000_000_000),
]
params = [{"txs": txs}]
print(json.dumps(dict(jsonrpc="2.0", id=1, method="eth_sendBundle", params=params)))
PYTHON
)
unset BSC_PRIVATE_KEY

curl -fsS --max-time 15 https://bscbuilder.flashblock.trade/ \
  -H @<(printf 'Authorization: Bearer %s\n' "$FLASH_BLOCK_API_KEY") \
  -H 'Content-Type: application/json' --data-binary @- <<< "$body" | \
  jq -e 'if .error then error(.error.message) else .result end'
