# Place a real bid on BSC mainnet. Inclusion may cost the bid amount plus gas.
import json
import os
import re
import sys
from pathlib import Path

import grpc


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

    # For a standalone copy, place searcher.proto next to main.py.
    sys.path.append(str(Path(__file__).resolve().parent / "../../../../proto"))
    pb, service = grpc.protos_and_services("searcher.proto")
    with grpc.secure_channel(
        "bscbuilder.flashblock.trade:443", grpc.ssl_channel_credentials()
    ) as channel:
        reply = service.SearcherStub(channel).SendMevBundle(
            pb.SendMevBundleParams(hash=offer, txs=txs),
            metadata=(("authorization", f"Bearer {api_key}"),),
            timeout=15,
        )
        print(reply.result)


if __name__ == "__main__":
    main()
