"""Sign a Type 2 self-transfer, simulate it, and optionally submit those exact bytes."""

import os
import sys

import requests
from eth_account import Account

RPC = "https://bsc.flashblock.trade/"
BUILDER = "https://bscbuilder.flashblock.trade/"


def rpc(method, params, api_key=None):
    response = requests.post(
        BUILDER if api_key else RPC,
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
    if sys.argv[1:] not in ([], ["--submit"]):
        raise SystemExit("Usage: bundle.py [--submit]")
    submit = bool(sys.argv[1:])
    if submit and os.getenv("BSC_CONFIRM_MAINNET") != "1":
        raise SystemExit("Set BSC_CONFIRM_MAINNET=1 for live submission")
    key = os.getenv("FLASH_BLOCK_API_KEY")
    if not key:
        raise SystemExit("Set FLASH_BLOCK_API_KEY")
    try:
        account = Account.from_key(os.environ["BSC_PRIVATE_KEY"])
    except (ValueError, KeyError):
        raise SystemExit("Set a valid BSC_PRIVATE_KEY") from None

    if int(rpc("eth_chainId", []), 16) != 56:
        raise SystemExit("Expected BSC mainnet")
    nonce = int(rpc("eth_getTransactionCount", [account.address, "pending"]), 16)
    signed = account.sign_transaction({
        "type": 2, "chainId": 56, "to": account.address, "value": 0,
        "gas": 21_000, "maxFeePerGas": 100_000_000, "maxPriorityFeePerGas": 100_000_000,
        "nonce": nonce,
    })
    print("Transaction hash:", signed.hash.to_0x_hex())
    params = [{"txs": [signed.raw_transaction.to_0x_hex()]}]
    simulation = rpc("eth_callBundle", params, key)
    rows = simulation.get("results", [])
    if simulation.get("success") is not True or len(rows) != 1:
        raise SystemExit("Simulation failed")
    row = rows[0]
    if (row.get("status") != "success" or row.get("included") is not True
            or row.get("txHash", "").lower() != signed.hash.to_0x_hex()):
        raise SystemExit("Simulation did not include the expected successful transaction")
    print("Simulated gas:", row["gasUsed"])
    if submit:
        print("Bundle hash:", rpc("eth_sendBundle", params, key))


if __name__ == "__main__":
    main()
