import os
import sys
from pathlib import Path

import grpc
from google.protobuf.json_format import MessageToJson


def main():
    api_key = os.getenv("FLASH_BLOCK_API_KEY")
    if not api_key:
        raise SystemExit("Set FLASH_BLOCK_API_KEY")

    # For a standalone copy, place searcher.proto next to main.py.
    sys.path.append(str(Path(__file__).resolve().parent / "../../../../proto"))
    pb, service = grpc.protos_and_services("searcher.proto")
    with grpc.secure_channel(
        "bscbuilder.flashblock.trade:443", grpc.ssl_channel_credentials()
    ) as channel:
        stream = service.SearcherStub(channel).SubscribeMempool(
            pb.SubscribeRequest(),
            metadata=(("authorization", f"Bearer {api_key}"),),
            timeout=30,
        )
        event = next(stream)
        print(MessageToJson(event))


if __name__ == "__main__":
    main()
