# Place a real bid on BSC mainnet. Inclusion may cost the bid amount plus gas.
import json
import os
import re
import sys

import requests


def main():
    if os.getenv("BSC_CONFIRM_MAINNET") != "1":
        raise SystemExit("Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet")
    api_key = os.getenv("FLASH_BLOCK_API_KEY")
    if not api_key:
        raise SystemExit("Set FLASH_BLOCK_API_KEY")
    # Read the opportunity hash and one signed backrun transaction from stdin.
    data = json.load(sys.stdin)
    offer = data.get("hash")
    txs = data.get("txs")
    if not (
        isinstance(offer, str)
        and re.fullmatch(r"0x[0-9a-fA-F]{64}", offer)
        and isinstance(txs, list)
        and len(txs) == 1
        and isinstance(txs[0], str)
        and re.fullmatch(r"0x(?:[0-9a-fA-F]{2})+", txs[0])
    ):
        raise SystemExit('Expected {"hash":"0x…","txs":["0x…"]}')

    response = requests.post(
        "https://bscbuilder.flashblock.trade/",
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "eth_sendMevBundle",
            "params": [{"hash": offer, "txs": txs}],
        },
        timeout=15,
        allow_redirects=False,
    )
    response.raise_for_status()
    body = response.json()
    if "error" in body:
        raise SystemExit(body["error"])
    print(body["result"])


if __name__ == "__main__":
    main()
