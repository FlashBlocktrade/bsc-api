# Running this submits to BSC mainnet. Send 0 BNB to yourself, then 0.0002 BNB to the Builder Tip EOA.
# The tip is a bid and does not guarantee inclusion. Both transactions also cost gas on inclusion.
import os
import time

import requests
from eth_account import Account


def rpc(method, params, api_key=None):
    response = requests.post(
        "https://bscbuilder.flashblock.trade/" if api_key else "https://bsc.flashblock.trade/",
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
    transfer = {
        "chainId": 56,
        "gas": 21_000,
        "gasPrice": 100_000_000,
        "to": account.address,
        "value": 0,
        "nonce": nonce,
    }
    raw = account.sign_transaction(transfer).raw_transaction.to_0x_hex()

    tip = account.sign_transaction(
        {
            **transfer,
            "to": "0x57680905680223B2ed4b991Fa668aCdaa386F55f",
            "value": 200_000_000_000_000,  # The suggested tip for this example is 0.0002 BNB
            "nonce": nonce + 1,
        }
    ).raw_transaction.to_0x_hex()

    # Target only the fourth block after the current head. Its timestamp must not exceed the current time plus 30 seconds.
    head = int(rpc("eth_blockNumber", []), 16)
    bundle = {
        "txs": [raw, tip],
        "blockNumber": hex(head + 4),
        "maxTimestamp": int(time.time()) + 30,
    }
    print(rpc("eth_sendBundle", [bundle], api_key))


if __name__ == "__main__":
    main()
