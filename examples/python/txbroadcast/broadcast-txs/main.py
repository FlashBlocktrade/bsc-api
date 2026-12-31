# Broadcast two transactions on BSC mainnet. Even 0 BNB self-transfers cost gas on inclusion.
import os
import sys
from pathlib import Path

import grpc
import requests
from eth_account import Account


def rpc(method, params):
    response = requests.post(
        "https://bsc.flashblock.trade/",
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
    raw = account.sign_transaction(transfer).raw_transaction
    second = account.sign_transaction({**transfer, "nonce": nonce + 1}).raw_transaction

    # For a standalone copy, place fbl_v2.proto next to main.py.
    sys.path.append(str(Path(__file__).resolve().parent / "../../../../proto"))
    pb, service = grpc.protos_and_services("fbl_v2.proto")
    with grpc.secure_channel(
        "bscbuilder.flashblock.trade:443", grpc.ssl_channel_credentials()
    ) as channel:
        reply = service.GatewayStub(channel).BroadcastTxs(
            pb.BroadcastTxsRequest(raw_txs=[raw, second]),
            metadata=(("authorization", api_key),),
            timeout=15,
        )
    for tx_hash in reply.tx_hashes:
        print("0x" + tx_hash.hex())


if __name__ == "__main__":
    main()
