# Running this sends submission, replacement and cancellation requests to BSC mainnet.
# Forwarded transactions may still land and cost gas plus a 0.0002 BNB tip.
import os
from uuid import uuid4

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

    # Raise the gas price of the self-transfer for the replacement. Keep both original nonces.
    first = account.sign_transaction(transfer).raw_transaction.to_0x_hex()
    replacement = account.sign_transaction(
        {**transfer, "gasPrice": 200_000_000}
    ).raw_transaction.to_0x_hex()
    tip = account.sign_transaction(
        {
            **transfer,
            "nonce": nonce + 1,
            "to": "0x57680905680223B2ed4b991Fa668aCdaa386F55f",
            "value": 200_000_000_000_000,
        }
    ).raw_transaction.to_0x_hex()

    target = hex(int(rpc("eth_blockNumber", []), 16) + 20)
    uuid = str(uuid4())
    print("replacementUuid", uuid, flush=True)

    # Reuse the UUID and API key. Send the full list to replace a bundle or an empty array to cancel it.
    for version, txs in [(1, [first, tip]), (2, [replacement, tip]), (3, [])]:
        bundle = {"replacementUuid": uuid, "replacementNonce": version, "txs": txs}
        if txs:
            bundle["blockNumber"] = target
        result = rpc("eth_sendBundle", [bundle], api_key)
        expected = "accepted" if txs else "cancellationAccepted"
        if not isinstance(result, dict) or result.get("status") != expected:
            raise SystemExit(f"Expected {expected}")
        print(version, result)


if __name__ == "__main__":
    main()
