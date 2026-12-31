"""Match one private SSE opportunity to an independently signed backrun."""

import json
import os
import re
import sys

import requests


def main():
    key = os.getenv("FLASH_BLOCK_API_KEY")
    region = os.getenv("BSC_REGION", "")
    if not key or not re.fullmatch(r"[a-z0-9-]+", region):
        raise SystemExit("Set FLASH_BLOCK_API_KEY and BSC_REGION")
    url = f"https://{region}.bscbuilder.flashblock.trade/"
    headers = {"Authorization": f"Bearer {key}"}
    submit = sys.argv[1:] == ["--submit"]
    if sys.argv[1:] and not submit:
        raise SystemExit("Usage: bid.py [--submit]")
    if submit and os.getenv("BSC_CONFIRM_MAINNET") != "1":
        raise SystemExit("Set BSC_CONFIRM_MAINNET=1 for live bidding")
    with requests.get(url + "stream", headers={**headers, "Accept": "text/event-stream"},
                      stream=True, timeout=30, allow_redirects=False) as stream:
        stream.raise_for_status()
        lines = []
        for line in stream.iter_lines(chunk_size=1):
            if line.startswith(b"data:"):
                lines.append(line[5:].lstrip())
            elif not line and lines:
                opportunity = json.loads(b"\n".join(lines))
                break
        else:
            raise SystemExit("No opportunity")
    print(json.dumps(opportunity), flush=True)
    if not submit:
        return
    # An external strategy must choose the opportunity and sign locally.
    bid = json.load(sys.stdin)
    txs = bid.get("txs")
    target = opportunity["hash"]
    if not (re.fullmatch(r"0x[0-9a-fA-F]{64}", target) and bid.get("hash") == target
            and isinstance(txs, list) and len(txs) == 1
            and isinstance(txs[0], str) and re.fullmatch(r"0x(?:[0-9a-fA-F]{2})+", txs[0])):
        raise SystemExit("Expected the current Bundle.hash and one signed backrun")
    response = requests.post(url, headers=headers, timeout=15, allow_redirects=False, json={
        "jsonrpc": "2.0", "id": 1, "method": "eth_sendMevBundle",
        "params": [{"hash": target, "txs": txs}],
    })
    response.raise_for_status()
    body = response.json()
    if "error" in body:
        raise SystemExit(body["error"])
    print(body["result"])


if __name__ == "__main__":
    main()
