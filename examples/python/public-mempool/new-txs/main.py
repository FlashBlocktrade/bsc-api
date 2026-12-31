import os
import sys
from pathlib import Path

import grpc
from eth_utils import keccak


def main():
    api_key = os.getenv("FLASH_BLOCK_API_KEY")
    if not api_key:
        raise SystemExit("Set FLASH_BLOCK_API_KEY")

    # For a standalone copy, place fbl_v2.proto next to main.py.
    sys.path.append(str(Path(__file__).resolve().parent / "../../../../proto"))
    pb, service = grpc.protos_and_services("fbl_v2.proto")
    with grpc.secure_channel(
        "bscbuilder.flashblock.trade:443", grpc.ssl_channel_credentials()
    ) as channel:
        stream = service.GatewayStub(channel).NewTxs(
            pb.NewTxsRequest(),
            metadata=(("authorization", api_key),),
            timeout=30,
        )
        event = next(stream)
        raw = event.tx.raw_tx
        print("0x" + keccak(raw).hex())


if __name__ == "__main__":
    main()
