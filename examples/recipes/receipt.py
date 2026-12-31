"""Check a single transaction receipt without resubmitting anything."""

import re
import sys

from bundle import rpc


def main():
    if len(sys.argv) != 2 or not re.fullmatch(r"0x[0-9a-fA-F]{64}", sys.argv[1]):
        raise SystemExit("Pass one transaction hash")
    receipt = rpc("eth_getTransactionReceipt", [sys.argv[1]])
    if receipt is None:
        print("No receipt yet. The transaction may be pending, dropped or unknown.")
        return
    if receipt["transactionHash"].lower() != sys.argv[1].lower():
        raise SystemExit("Unexpected transaction hash")
    print("Block:", int(receipt["blockNumber"], 16))
    if int(receipt["status"], 16) != 1:
        raise SystemExit("Execution failed")
    print("Execution succeeded")


if __name__ == "__main__":
    main()
