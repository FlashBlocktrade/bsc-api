import io
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from eth_account import Account
from eth_utils import keccak

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples/recipes"))
import bid
import blocks
import bundle
import receipt


class Recipes(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {
            "FLASH_BLOCK_API_KEY": "local", "BSC_REGION": "virginia",
            "BSC_PRIVATE_KEY": Account.create().key.hex(),
        }, clear=True)
        env.start()
        self.addCleanup(env.stop)
        output = patch("sys.stdout", new_callable=io.StringIO)
        self.output = output.start()
        self.addCleanup(output.stop)

    def test_simulation_before_submission(self):
        calls = []

        def rpc(method, params, key=None):
            calls.append(method)
            if method == "eth_chainId":
                return "0x38"
            if method == "eth_getTransactionCount":
                return "0x1"
            if method == "eth_callBundle":
                self.params = json.dumps(params)
                raw = bytes.fromhex(params[0]["txs"][0][2:])
                self.assertEqual(raw[0], 2)
                return {"success": True, "results": [{"txHash": "0x" + keccak(raw).hex(),
                    "status": "success", "included": True, "gasUsed": "0x5208"}]}
            self.assertEqual(method, "eth_sendBundle")
            self.assertEqual(self.params, json.dumps(params))
            return "accepted"

        with patch.object(bundle, "rpc", side_effect=rpc), patch.object(sys, "argv", ["bundle"]):
            bundle.main()
            self.assertNotIn("eth_sendBundle", calls)
            sys.argv.append("--submit")
            with self.assertRaises(SystemExit):
                bundle.main()
            os.environ["BSC_CONFIRM_MAINNET"] = "1"
            bundle.main()
            self.assertEqual(calls.count("eth_sendBundle"), 1)
            for bad in [{"success": False}, {"success": True, "results": [
                {"txHash": "wrong", "status": "success", "included": True}]}]:
                with patch.object(bundle, "rpc", side_effect=["0x38", "0x1", bad]) as mock:
                    with self.assertRaises(SystemExit):
                        bundle.main()
                    self.assertEqual(mock.call_count, 3)

    def test_receipts(self):
        tx = "0x" + "1" * 64
        with patch.object(sys, "argv", ["receipt", tx]), patch.object(receipt, "rpc") as rpc:
            rpc.return_value = None
            receipt.main()
            self.assertIn("No receipt", self.output.getvalue())
            rpc.return_value = {"transactionHash": tx, "blockNumber": "0x2", "status": "0x1"}
            receipt.main()
            self.assertIn("succeeded", self.output.getvalue())
            rpc.return_value["status"] = "0x0"
            with self.assertRaises(SystemExit):
                receipt.main()

    def test_blocks(self):
        with self.assertRaises(SystemExit):
            blocks.main()
        os.environ["BLOCKS_ENDPOINT"] = "bscbuilder.flashblock.trade:443"
        with patch.object(blocks.grpc, "secure_channel"), patch.object(blocks.grpc, "protos_and_services") as load:
            pb, service = unittest.mock.Mock(), unittest.mock.Mock()
            load.return_value = pb, service
            event = unittest.mock.Mock(block_number=123, block_hash=b"block")
            service.GatewayStub.return_value.NewBlocks.return_value = iter([event])
            blocks.main()
            self.assertIn("123 0x626c6f636b", self.output.getvalue())

    def test_bid(self):
        raw = Path(__file__).with_name("fixtures").joinpath("opportunity.json").read_bytes().strip()
        with patch.object(bid.requests, "get") as get, patch.object(bid.requests, "post") as post, \
                patch.object(sys, "argv", ["bid"]):
            get.return_value.__enter__.return_value.iter_lines.return_value = [b": ping", b"", b"data: " + raw, b""]
            bid.main()
            sys.argv.append("--submit")
            with self.assertRaises(SystemExit):
                bid.main()
            os.environ["BSC_CONFIRM_MAINNET"] = "1"
            with patch.object(sys, "stdin", io.StringIO('{"hash":"wrong","txs":["0x01"]}')):
                with self.assertRaises(SystemExit):
                    bid.main()
            post.assert_not_called()
            offer = {"hash": json.loads(raw)["hash"], "txs": ["0x01"]}
            post.return_value.json.return_value = {"result": "accepted"}
            with patch.object(sys, "stdin", io.StringIO(json.dumps(offer))):
                bid.main()
            self.assertEqual(post.call_args.kwargs["json"]["params"], [offer])
            self.assertEqual(get.call_args.args[0], post.call_args.args[0] + "stream")
