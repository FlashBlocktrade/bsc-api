# Running this submits to BSC mainnet. Approve PancakeSwap V2 Router to swap 0.0001 WBNB for USDT.
# Inclusion also costs a 0.0002 BNB tip and gas for three transactions.
# Set MIN_USDT_OUT_WEI from a quote using 18 decimal places for USDT.
import os
import time

import requests
from eth_abi import encode
from eth_account import Account
from eth_utils import function_signature_to_4byte_selector

WBNB = "0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c"
USDT = "0x55d398326f99059fF775485246999027B3197955"
ROUTER = "0x10ED43C718714eb63d5aA57B78B54704E256024E"
TIP = "0x57680905680223B2ed4b991Fa668aCdaa386F55f"
AMOUNT_IN = 100_000_000_000_000


def rpc(method, params, api_key=None):
    response = requests.post(
        "https://bscbuilder.flashblock.trade/"
        if api_key
        else "https://bsc.flashblock.trade/",
        headers={"Authorization": f"Bearer {api_key}"} if api_key else {},
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
        timeout=15,
        allow_redirects=False,
    )
    response.raise_for_status()
    body = response.json()
    if "error" in body:
        raise SystemExit(body["error"])
    return body["result"]


def main():
    if os.getenv("BSC_CONFIRM_MAINNET") != "1":
        raise SystemExit("Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet")
    api_key = os.getenv("FLASH_BLOCK_API_KEY")
    if not api_key:
        raise SystemExit("Set FLASH_BLOCK_API_KEY")
    minimum = os.getenv("MIN_USDT_OUT_WEI", "")
    if not minimum.isascii() or not minimum.isdecimal() or not 0 < int(minimum) < 2**256:
        raise SystemExit("Set MIN_USDT_OUT_WEI to a positive uint256")
    key = os.getenv("BSC_PRIVATE_KEY")
    if not key or len(key.removeprefix("0x")) != 64:
        raise SystemExit("Set BSC_PRIVATE_KEY")
    try:
        account = Account.from_key(key)
    except ValueError:
        raise SystemExit("Invalid BSC_PRIVATE_KEY") from None

    if int(rpc("eth_chainId", []), 16) != 56:
        raise SystemExit("Expected BSC mainnet")
    nonce = int(rpc("eth_getTransactionCount", [account.address, "pending"]), 16)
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
        tx = {
            "chainId": 56,
            "nonce": n,
            "to": to,
            "gas": gas,
            "gasPrice": 100_000_000,
            "data": data,
            "value": value,
        }
        return account.sign_transaction(tx).raw_transaction.to_0x_hex()

    txs = [
        sign(nonce, WBNB, 60_000, approve),
        sign(nonce + 1, ROUTER, 200_000, swap),
        sign(nonce + 2, TIP, 21_000, value=200_000_000_000_000),
    ]
    print(rpc("eth_sendBundle", [{"txs": txs}], api_key))


if __name__ == "__main__":
    main()
