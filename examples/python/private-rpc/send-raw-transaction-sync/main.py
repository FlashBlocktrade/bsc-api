# Submit to BSC mainnet. Even a 0 BNB self-transfer costs gas on inclusion.
import os

import requests
from eth_account import Account


def rpc(url, method, params):
    response = requests.post(
        url,
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
        timeout=60,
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
    url = os.getenv("RPC_URL", "").strip()
    if not url:
        raise SystemExit("Set RPC_URL")
    key = os.getenv("BSC_PRIVATE_KEY")
    if not key or len(key.removeprefix("0x")) != 64:
        raise SystemExit("Set BSC_PRIVATE_KEY")
    try:
        account = Account.from_key(key)
    except ValueError:
        raise SystemExit("Invalid BSC_PRIVATE_KEY") from None

    if int(rpc(url, "eth_chainId", []), 16) != 56:
        raise SystemExit("Expected BSC mainnet")
    nonce = int(rpc(url, "eth_getTransactionCount", [account.address, "pending"]), 16)
    transfer = {
        "chainId": 56,
        "gas": 21_000,
        "gasPrice": 100_000_000,
        "to": account.address,
        "value": 0,
        "nonce": nonce,
    }
    raw = account.sign_transaction(transfer).raw_transaction.to_0x_hex()

    print(rpc(url, "eth_sendRawTransactionSync", [raw]))


if __name__ == "__main__":
    main()
