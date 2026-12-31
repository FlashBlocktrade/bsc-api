"""Run isolated examples against local mocks with ephemeral credentials."""

import argparse
import json
import os
import shutil
import subprocess
import sys
from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from time import time
from uuid import UUID

import grpc
import rlp
from eth_abi import decode, encode
from eth_account import Account
from eth_utils import keccak

ROOT = Path(__file__).resolve().parents[1] / "examples"
PROTO = ROOT.parent / "proto"
sys.path.append(str(PROTO))
v1, compat = grpc.protos_and_services("fbl_v1.proto")
v2, native = grpc.protos_and_services("fbl_v2.proto")
ofa, searcher = grpc.protos_and_services("searcher.proto")

KEY = "test-only-" + "a" * 32
WALLET = Account.create()
OFFER = "0x" + "1" * 64
RESULT = "0x" + "2" * 64
MIN_OUT = 25_000_000_000_000_000_001


def sign(nonce, tip=False, **fields):
    tx = {
        "nonce": nonce,
        "chainId": 56,
        "gas": 21_000,
        "gasPrice": 100_000_000,
        "to": bytes.fromhex("57680905680223b2ed4b991fa668acdaa386f55f") if tip else WALLET.address,
        "value": 200_000_000_000_000 if tip else 0,
        **fields,
    }
    return bytes(WALLET.sign_transaction(tx).raw_transaction)


def sign_eip1559(nonce, **fields):
    tx = {
        "type": 2,
        "nonce": nonce,
        "chainId": 56,
        "gas": 21_000,
        "maxFeePerGas": 100_000_000,
        "maxPriorityFeePerGas": 100_000_000,
        "to": WALLET.address,
        "value": 0,
        **fields,
    }
    return bytes(WALLET.sign_transaction(tx).raw_transaction)


def rlp_item(tx):
    return rlp.decode(tx) if tx[0] >= 0xC0 else tx


FIRST, SECOND, TIP = sign(42), sign(43), sign(43, True)
EIP1559_FIRST, EIP1559_SECOND = sign_eip1559(42), sign_eip1559(43)
assert EIP1559_FIRST[0] == 2 and EIP1559_SECOND[0] == 2
EIP1559_COMPAT = rlp.encode(EIP1559_FIRST)
assert EIP1559_COMPAT[0] < 0xC0
BID = {"hash": OFFER, "txs": ["0x" + SECOND.hex()]}
RAW = "0x" + FIRST.hex()

# Run clients serially. Replace and cancel makes three ordered requests.
calls = []
interface = ""
tx_mode = "legacy"


def check_atomic(txs):
    router = bytes.fromhex("10ed43c718714eb63d5aa57b78b54704e256024e")
    wbnb = bytes.fromhex("bb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c")
    usdt = bytes.fromhex("55d398326f99059ff775485246999027b3197955")
    amount = 10**14
    approval, swap, tip = [bytes.fromhex(raw.removeprefix("0x")) for raw in txs]
    approve_data = bytes.fromhex("095ea7b3") + encode(["address", "uint256"], [router, amount])
    assert approval == sign(42, to=wbnb, gas=60_000, data=approve_data)
    types = ["uint256", "uint256", "address[]", "address", "uint256"]
    deadline = decode(types, rlp.decode(swap)[5][4:])[-1]
    assert 105 <= deadline - int(time()) <= 120
    swap_data = bytes.fromhex("38ed1739") + encode(
        types, [amount, MIN_OUT, [wbnb, usdt], WALLET.address, deadline]
    )
    assert swap == sign(43, to=router, gas=200_000, data=swap_data)
    assert tip == sign(44, True)


def replacement_result(params):
    version = len(calls) + 1
    assert version <= 3
    uuid = params["replacementUuid"]
    assert UUID(uuid).version == 4
    assert not calls or uuid == calls[0]["replacementUuid"]
    expected = {"replacementUuid": uuid, "replacementNonce": version, "txs": []}
    if version < 3:
        first = RAW if version == 1 else "0x" + sign(42, gasPrice=200_000_000).hex()
        expected.update(txs=[first, "0x" + TIP.hex()], blockNumber=hex(0x1234 + 20))
    assert params == expected
    calls.append(params)
    if version == 3:
        return {"status": "cancellationAccepted", "replacementUuid": uuid, "replacementNonce": 3}
    return {"status": "accepted", "bundleHash": RESULT, "orderId": "bundle:" + uuid, "policyVersion": "0x1"}


class Rpc(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, item):
        method, params = item["method"], item.get("params", [])
        assert item["jsonrpc"] == "2.0"
        if interface.startswith("private-rpc/"):
            assert self.path == "/rpc/My-App"
        builder = self.path == "/builder/"
        auth = f"Bearer {KEY}" if builder else None
        assert self.headers.get("Authorization") == auth
        if method == "eth_chainId":
            result = "0x38"
        elif method == "eth_getTransactionCount":
            assert params[0].lower() == WALLET.address.lower()
            assert params[1] == ("latest" if interface.endswith("call-bundle") else "pending")
            result = "0x2a"
        elif method == "eth_blockNumber":
            result = "0x1234"
        elif interface.startswith("block-builder/send-bundle-"):
            assert builder and method == "eth_sendBundle" and len(params) == 1
            bundle = params[0]
            if interface.endswith("-replace"):
                result = replacement_result(bundle)
            else:
                if interface.endswith("-atomic"):
                    assert set(bundle) == {"txs"}
                    check_atomic(bundle["txs"])
                else:
                    assert interface.endswith("-window")
                    expiry = bundle["maxTimestamp"]
                    assert type(expiry) is int and 15 <= expiry - int(time()) <= 30
                    assert bundle == {
                        "txs": [RAW, "0x" + TIP.hex()],
                        "blockNumber": "0x1238",
                        "maxTimestamp": expiry,
                    }
                calls.append(RESULT)
                result = RESULT
        else:
            assert builder == interface.startswith(("block-builder/", "private-mempool/"))
            expected, args = {
                "send-bundle": (
                    "eth_sendBundle",
                    [{"txs": [RAW, "0x" + TIP.hex()] if builder else [RAW]}],
                ),
                "call-bundle": ("eth_callBundle", [{"txs": [RAW]}]),
                "send-private-transaction": (
                    "eth_sendPrivateTransaction",
                    [{"tx": RAW, "maxBlockNumber": "0x1238"}],
                ),
                "send-raw-transaction": ("eth_sendRawTransaction", [RAW]),
                "send-raw-transaction-sync": ("eth_sendRawTransactionSync", [RAW]),
                "send-mev-bundle-http": ("eth_sendMevBundle", [BID]),
            }[interface.split("/")[1]]
            assert (method, params) == (expected, args)
            calls.append(RESULT)
            result = RESULT
        return {"jsonrpc": "2.0", "id": item["id"], "result": result}

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        reply = [self.reply(item) for item in data] if isinstance(data, list) else self.reply(data)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(reply).encode())

    def do_GET(self):
        assert self.path == "/builder/stream"
        assert self.headers["Authorization"] == f"Bearer {KEY}"
        calls.append(OFFER)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        # Combine multiline data and ignore SSE heartbeats.
        self.wfile.write(b": heartbeat\r\n\r\n")
        self.wfile.write(b'data: {"hash":\r\ndata: "' + OFFER.encode() + b'","txs":[]}\r\n\r\n')


class Gateway(native.GatewayServicer, compat.GatewayServicer, searcher.SearcherServicer):
    def check(self, ctx, expected, name="authorization", value=KEY):
        assert dict(ctx.invocation_metadata()).get(name) == value
        calls.append(expected)

    def BroadcastTx(self, request, ctx):
        assert request.raw_tx == FIRST and interface == "txbroadcast/broadcast-tx"
        self.check(ctx, keccak(FIRST))
        return v2.BroadcastTxResponse(tx_hash=keccak(FIRST))

    def BroadcastTxs(self, request, ctx):
        assert request.raw_txs == [FIRST, SECOND] and interface == "txbroadcast/broadcast-txs"
        self.check(ctx, keccak(FIRST))
        return v2.BroadcastTxsResponse(tx_hashes=[keccak(FIRST), keccak(SECOND)])

    def SendTx(self, request, ctx):
        expected_tx = EIP1559_FIRST if tx_mode == "eip1559" else FIRST
        assert request.transaction.removeprefix("0x") == rlp.encode([rlp_item(expected_tx)]).hex()
        tx_hash = "0x" + keccak(expected_tx).hex()
        self.check(ctx, tx_hash, "apikey")
        return v1.SendTxReply(tx_hash=tx_hash)

    def SendTxs(self, request, ctx):
        expected_txs = (EIP1559_FIRST, EIP1559_SECOND) if tx_mode == "eip1559" else (FIRST, SECOND)
        payload = rlp.encode([rlp_item(tx) for tx in expected_txs]).hex()
        assert request.transactions.removeprefix("0x") == payload
        hashes = ["0x" + keccak(tx).hex() for tx in expected_txs]
        self.check(ctx, hashes[0], "apikey")
        return v1.SendTxsReply(tx_hashs=hashes)

    def NewTxs(self, request, ctx):
        if interface == "public-mempool/new-txs":
            assert isinstance(request, v2.NewTxsRequest)
            raw = EIP1559_FIRST if tx_mode == "eip1559" else FIRST
            self.check(ctx, raw)
            yield v2.NewTxsResponse(tx=v2.Transaction(raw_tx=raw))
        else:
            assert not request.node_validation
            raw = EIP1559_COMPAT if tx_mode == "eip1559" else FIRST
            self.check(ctx, raw, "apikey")
            yield v1.TxsReply(tx=v1.Tx(raw_tx=raw))

    def SubscribeMempool(self, request, ctx):
        self.check(ctx, OFFER, value=f"Bearer {KEY}")
        yield ofa.Bundle(hash=OFFER, chainID="56")

    def SendMevBundle(self, request, ctx):
        assert request.hash == OFFER and request.txs == BID["txs"]
        self.check(ctx, RESULT, value=f"Bearer {KEY}")
        return ofa.SendMevBundleSuccess(result=RESULT)


def local_source(entry, endpoints):
    text = entry.read_text()
    if entry.parts[-3] == "private-rpc":
        if "RPC_URL" not in text or "flashblock.trade" in text:
            raise ValueError(f"PrivateRPC must use RPC_URL: {entry}")
        return text
    for source, local in endpoints.items():
        text = text.replace(source, local)
    if "flashblock.trade" in text or not any(local in text for local in endpoints.values()):
        raise ValueError(f"Unmapped endpoint: {entry}")
    return text.replace("grpcurl -import-path", "grpcurl -cacert cert.pem -import-path")


def compile_clients(tmp, endpoints):
    # Build temporary copies with local endpoints and unique binary names.
    go, rust = tmp / "examples/go", tmp / "examples/rust"
    for language, extension in ((go, "go"), (rust, "rs")):
        for entry in (ROOT / language.name).glob(f"*/*/main.{extension}"):
            name = "-".join(entry.parts[-3:-1])
            folder = go / name if language == go else rust.joinpath(*entry.parts[-3:-1])
            folder.mkdir(parents=True)
            (folder / entry.name).write_text(local_source(entry, endpoints))
    for name in ("go.mod", "go.sum"):
        shutil.copyfile(ROOT / "go" / name, go / name)
    (go / "pb").symlink_to(ROOT / "go/pb")
    # Go on macOS needs fallback roots to trust the test certificate.
    for package in go.glob("*/main.go"):
        if "credentials.NewTLS" not in package.read_text():
            continue
        package.with_name("roots.go").write_text("""package main
import ("crypto/x509"; "os")
func init() {
    roots := x509.NewCertPool()
    cert, _ := os.ReadFile("cert.pem")
    if !roots.AppendCertsFromPEM(cert) { panic("missing test certificate") }
    x509.SetFallbackRoots(roots)
}
""")
    (go / "bin").mkdir()
    subprocess.run(
        ["go", "build", "-mod=readonly", "-o", "bin/", "./..."],
        cwd=go,
        env={**os.environ, "GOPROXY": "off", "GOWORK": "off"},
        check=True,
    )
    for name in ("Cargo.toml", "Cargo.lock", "build.rs"):
        shutil.copyfile(ROOT / "rust" / name, rust / name)
    (tmp / "proto").symlink_to(PROTO)
    subprocess.run(
        [
            "cargo",
            "build",
            "--locked",
            "--offline",
            "--quiet",
            "--bins",
            "--manifest-path",
            rust / "Cargo.toml",
        ],
        cwd=ROOT / "rust",
        env={
            **os.environ,
            "CARGO_TARGET_DIR": str(rust / "target"),
            "CARGO_PROFILE_DEV_DEBUG": "0",
            "CARGO_INCREMENTAL": "0",
        },
        check=True,
    )


def to_eip1559_source(entry, text):
    if entry.suffix == ".ts":
        updated = text.replace(
            "chainId: 56, type: 0, gasLimit: 21_000, gasPrice: 100_000_000n,",
            "chainId: 56, type: 2, gasLimit: 21_000, maxFeePerGas: 100_000_000n, maxPriorityFeePerGas: 100_000_000n,",
        )
    elif entry.suffix == ".py":
        updated = text.replace(
            '"gasPrice": 100_000_000,',
            '"type": 2, "maxFeePerGas": 100_000_000, "maxPriorityFeePerGas": 100_000_000,',
        )
    else:
        assert entry.suffix == ".sh"
        updated = text.replace(
            "gasPrice=100_000_000",
            "type=2, maxFeePerGas=100_000_000, maxPriorityFeePerGas=100_000_000",
        )
    assert updated != text, f"Failed to inject EIP-1559 fixture into {entry}"
    return updated


def run(entry, tmp, endpoints, env):
    global interface, tx_mode
    interface = "/".join(entry.parts[-3:-1])
    tx_mode = "legacy"
    calls.clear()
    text = local_source(entry, endpoints)
    if entry.suffix in (".go", ".rs"):
        folder = "go/bin" if entry.suffix == ".go" else "rust/target/debug"
        args = [tmp / "examples" / folder / interface.replace("/", "-")]
    else:
        file = tmp / entry.name
        file.write_text(text)
        runner = {".ts": "bun", ".py": sys.executable, ".sh": "bash"}[entry.suffix]
        args = [runner, str(file)]
    env = env.copy()
    if entry.suffix == ".go":
        env["GODEBUG"] = "x509usefallbackroots=1"
    if "FLASH_BLOCK_API_KEY" in text:
        env["FLASH_BLOCK_API_KEY"] = KEY
    if "BSC_PRIVATE_KEY" in text:
        env["BSC_PRIVATE_KEY"] = WALLET.key.hex()
    if interface == "block-builder/send-bundle-atomic":
        env["MIN_USDT_OUT_WEI"] = str(MIN_OUT)

    def execute(data):
        return subprocess.run(
            args, cwd=tmp, env=env, input=data, text=True, capture_output=True, timeout=15,
        )

    if entry.parts[-2].startswith(("broadcast-", "send-")):
        failed = execute("")
        assert failed.returncode != 0 and "BSC_CONFIRM_MAINNET" in failed.stderr and not calls, entry
        env["BSC_CONFIRM_MAINNET"] = "1"

    if interface.startswith("private-rpc/"):
        for missing in (None, ""):
            if missing is not None:
                env["RPC_URL"] = missing
            failed = execute("")
            assert failed.returncode != 0 and "RPC_URL" in failed.stderr and not calls, entry
        env["RPC_URL"] = endpoints["https://bsc.flashblock.trade/"] + "My-App"

    def expected_output(item, canonical_tx):
        if isinstance(item, bytes):
            if entry.suffix == ".sh":
                return b64encode(item).decode()
            if entry.suffix == ".rs":
                return "0x" + item.hex()
            return "0x" + keccak(canonical_tx).hex()
        return item

    reply = execute(json.dumps(BID) if "send-mev-bundle" in interface else "")
    assert KEY not in reply.stdout + reply.stderr and WALLET.key.hex() not in reply.stdout + reply.stderr, (
        entry
    )
    replacement = interface == "block-builder/send-bundle-replace"
    assert reply.returncode == 0 and len(calls) == (3 if replacement else 1), (entry, reply.stderr, calls)
    expected = "cancellationAccepted" if replacement else expected_output(calls[0], FIRST)
    calls.clear()
    assert expected in reply.stdout, (entry, reply.stdout)

    # Exercise EIP-1559 and the v1 RLP string wrapper.
    if interface in ("public-mempool/new-txs", "public-mempool/new-txs-compatible"):
        tx_mode = "eip1559"
        try:
            eip_reply = execute("")
            assert eip_reply.returncode == 0 and len(calls) == 1, (entry, "eip1559", eip_reply.stderr, calls)
            eip_expected = expected_output(calls[0], EIP1559_FIRST)
            assert eip_expected in eip_reply.stdout, (entry, "eip1559", eip_reply.stdout, eip_expected)
        finally:
            calls.clear()
            tx_mode = "legacy"
    elif interface in ("txbroadcast/send-tx", "txbroadcast/send-txs") and entry.suffix in (".ts", ".py", ".sh"):
        tx_mode = "eip1559"
        try:
            (tmp / entry.name).write_text(to_eip1559_source(entry, text))
            eip_reply = execute("")
            assert eip_reply.returncode == 0 and len(calls) == 1, (entry, "eip1559", eip_reply.stderr, calls)
            assert calls[0] in eip_reply.stdout, (entry, "eip1559", eip_reply.stdout, calls[0])
        finally:
            (tmp / entry.name).write_text(text)
            calls.clear()
            tx_mode = "legacy"

    if "MIN_USDT_OUT_WEI" in env:
        for value in ("", "0", "-1", "+1", str(2**256)):
            env["MIN_USDT_OUT_WEI"] = value
            assert execute("").returncode != 0 and not calls, (entry, value)
        env["MIN_USDT_OUT_WEI"] = str(MIN_OUT)

    # Invalid keys or bid inputs must fail before any call.
    if "BSC_PRIVATE_KEY" in env:
        env["BSC_PRIVATE_KEY"] = "invalid-key-must-not-leak"
    elif "FLASH_BLOCK_API_KEY" in env:
        del env["FLASH_BLOCK_API_KEY"]
    elif "send-mev-bundle" not in interface:
        return
    failed = execute('{"hash":"bad","txs":[]}')
    assert failed.returncode != 0 and not calls, entry
    assert "invalid-key-must-not-leak" not in failed.stdout + failed.stderr, entry


def smoke(tmp, cli, compiled):
    groups = [
        sorted((ROOT / "python").glob("*/*/main.py")),
        sorted((ROOT / "typescript").glob("*/*/main.ts")),
    ]
    if cli:
        groups.append(
            sorted(e for tool in ("curl", "grpcurl") for e in (ROOT / tool).glob("*/*/main.sh"))
        )
    if compiled:
        groups.append(sorted((ROOT / "go").glob("*/*/main.go")))
        groups.append(sorted((ROOT / "rust").glob("*/*/main.rs")))
    products = {path.parts[-3:-1] for path in groups[0]}
    assert len(products) == 19
    for group in groups:
        assert len(group) == len(products) and {path.parts[-3:-1] for path in group} == products
    entries = [path for group in groups for path in group]
    (tmp / "node_modules").symlink_to(ROOT / "typescript/node_modules")
    for schema in PROTO.glob("*.proto"):
        (tmp / schema.name).symlink_to(schema)

    cert = (
        "openssl req -x509 -newkey rsa:2048 -nodes -subj /CN=localhost -addext subjectAltName=DNS:localhost"
    )
    subprocess.run(
        cert.split() + ["-days", "1", "-keyout", "key.pem", "-out", "cert.pem"],
        cwd=tmp,
        capture_output=True,
        check=True,
    )
    env = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp),
        "GRPC_DEFAULT_SSL_ROOTS_FILE_PATH": str(tmp / "cert.pem"),
        "NODE_EXTRA_CA_CERTS": str(tmp / "cert.pem"),
    }
    if cli:
        env["UV_OFFLINE"] = "1"
        env["UV_PYTHON"] = sys.executable
        env["UV_CACHE_DIR"] = subprocess.check_output(["uv", "cache", "dir"], text=True).strip()

    server = grpc.server(ThreadPoolExecutor(max_workers=4))
    gateway = Gateway()
    compat.add_GatewayServicer_to_server(gateway, server)
    native.add_GatewayServicer_to_server(gateway, server)
    searcher.add_SearcherServicer_to_server(gateway, server)
    pair = (tmp / "key.pem").read_bytes(), (tmp / "cert.pem").read_bytes()
    port = server.add_secure_port("127.0.0.1:0", grpc.ssl_server_credentials([pair]))
    plain = server.add_insecure_port("127.0.0.1:0") if compiled else None
    server.start()
    with ThreadingHTTPServer(("127.0.0.1", 0), Rpc) as http:
        Thread(target=http.serve_forever, daemon=True).start()
        endpoints = {
            "https://bsc.flashblock.trade/": f"http://127.0.0.1:{http.server_port}/rpc/",
            "https://bscbuilder.flashblock.trade/": f"http://127.0.0.1:{http.server_port}/builder/",
            "https://bscbuilder.flashblock.trade:443": f"http://127.0.0.1:{plain}",
            "bscbuilder.flashblock.trade:443": f"localhost:{port}",
        }
        try:
            if compiled:
                compile_clients(tmp, endpoints)
            for entry in entries:
                run(entry, tmp, endpoints, env)
                print("PASS", entry.relative_to(ROOT), flush=True)
        finally:
            http.shutdown()
            server.stop(0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cli", action="store_true", help="Include CLI examples")
    parser.add_argument("--compiled", action="store_true", help="Build and run Go and Rust offline")
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        smoke(Path(directory), args.cli, args.compiled)
