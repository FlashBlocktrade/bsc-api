"""Read a block only from a TLS endpoint confirmed to support Gateway v2 NewBlocks."""

import os
import re
import sys
from pathlib import Path

import grpc


def main():
    endpoint = os.getenv("BLOCKS_ENDPOINT", "")
    key = os.getenv("FLASH_BLOCK_API_KEY")
    if not key or not re.fullmatch(r"(?:[a-z0-9-]+\.)*bscbuilder\.flashblock\.trade:443", endpoint):
        raise SystemExit("Set FLASH_BLOCK_API_KEY and a confirmed BLOCKS_ENDPOINT (hostname:443)")
    sys.path.append(str(Path(__file__).resolve().parents[2] / "proto"))
    pb, service = grpc.protos_and_services("fbl_v2.proto")
    with grpc.secure_channel(endpoint, grpc.ssl_channel_credentials()) as channel:
        stream = service.GatewayStub(channel).NewBlocks(
            pb.NewBlocksRequest(), metadata=(("authorization", key),), timeout=30,
        )
        block = next(stream)
        print(block.block_number, "0x" + block.block_hash.hex())


if __name__ == "__main__":
    main()
