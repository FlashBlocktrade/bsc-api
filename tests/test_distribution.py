from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Distribution(unittest.TestCase):
    def test_docs(self):
        for path in [*ROOT.glob("*.md"), *ROOT.glob("docs/*.md"), *ROOT.glob("examples/*.md"),
                     *ROOT.glob("examples/recipes/*.md"), ROOT / "tests/README.md"]:
            for target in re.findall(r"\]\(([^)]+)\)", path.read_text()):
                if not target.startswith(("https://", "#")):
                    self.assertTrue((path.parent / target.split("#")[0]).exists(), (path, target))

    def test_public_mempool_requires_authenticated_grpc(self):
        paths = list((ROOT / "examples").glob("*/public-mempool/*/main.*"))
        self.assertEqual(len(paths), 10)
        for path in paths:
            self.assertIn(path.parent.name, {"new-txs", "new-txs-compatible"})
            self.assertIn("FLASH_BLOCK_API_KEY", path.read_text())
            self.assertIn("new_txs" if path.suffix == ".rs" else "NewTxs", path.read_text())

    def test_entries(self):
        base = ROOT / "examples"
        index = (base / "README.md").read_text()
        entries = list(base.glob("*/*/*/main.*"))
        self.assertEqual(len(entries), 95)
        for path in entries:
            self.assertIn(f"({path.relative_to(base)})", index)
            self.assertNotRegex(path.read_text(), r"[\u4e00-\u9fff]|example\.com/flashblock")
            self.assertEqual("BSC_CONFIRM_MAINNET" in path.read_text(),
                             path.parent.name.startswith(("send-", "broadcast-")), path)
