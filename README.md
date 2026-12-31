# FlashBlock BSC API

[简体中文](README.zh-CN.md) · [Service documentation](https://doc.flashblock.trade/) · [Dashboard & API keys](https://flashblock.trade/dash/) · [Technical support](https://t.me/FlashBlock_Official)

Run standalone examples for BNB Smart Chain. The [example index](examples/README.md) lists each entry point and its credentials. Generate your own gRPC clients from [proto/](proto/).

**Example languages**  [Go](examples/go/) · [TypeScript](examples/typescript/) · [Python](examples/python/) · [Rust](examples/rust/) · Bash ([curl](examples/curl/) / [grpcurl](examples/grpcurl/))

## Read a pending transaction

Get an API key with Public Mempool access from the [dashboard](https://flashblock.trade/dash/). Set `FLASH_BLOCK_API_KEY` to the raw key in your local environment. With Git and [uv](https://docs.astral.sh/uv/) installed, run the following commands. The first run installs Python dependencies.

```sh
git clone https://github.com/flashblocktrade/bsc-api.git
cd bsc-api
uv run --locked --project examples/python examples/python/public-mempool/new-txs/main.py
```

The example subscribes to the low-latency `NewTxs` stream over gRPC, prints the first pending transaction hash and exits. No signing wallet is required.

## Choose a service

| Service | Start here | Protocol | Languages |
|---|---|---|---|
| Public Mempool ([docs](https://doc.flashblock.trade/bsc/public-mempool/)) | [NewTxs · Low-latency v2](examples/python/public-mempool/new-txs/main.py) or [NewTxs v1](examples/python/public-mempool/new-txs-compatible/main.py) | gRPC | [Go](examples/go/public-mempool/) · [TypeScript](examples/typescript/public-mempool/) · [Python](examples/python/public-mempool/) · [Rust](examples/rust/public-mempool/) · [Bash](examples/grpcurl/public-mempool/) |
| Private Mempool ([docs](https://doc.flashblock.trade/bsc/private-mempool/)) | [Read an opportunity](examples/python/private-mempool/subscribe-sse/main.py) | SSE, gRPC | [Go](examples/go/private-mempool/) · [TypeScript](examples/typescript/private-mempool/) · [Python](examples/python/private-mempool/) · [Rust](examples/rust/private-mempool/) · Bash ([curl](examples/curl/private-mempool/) / [grpcurl](examples/grpcurl/private-mempool/)) |
| Searcher ([docs](https://doc.flashblock.trade/bsc/private-mempool/bid/)) | [Send MEV Bundle](examples/go/private-mempool/send-mev-bundle/main.go) | JSON-RPC, gRPC | [Go](examples/go/private-mempool/send-mev-bundle/main.go) · [TypeScript](examples/typescript/private-mempool/send-mev-bundle/main.ts) · [Python](examples/python/private-mempool/send-mev-bundle/main.py) · [Rust](examples/rust/private-mempool/send-mev-bundle/main.rs) · Bash ([curl](examples/curl/private-mempool/send-mev-bundle-http/main.sh) / [grpcurl](examples/grpcurl/private-mempool/send-mev-bundle/main.sh)) |
| Private RPC ([docs](https://doc.flashblock.trade/bsc/private-rpc/apps-integrate-rpc/#send-transaction)) | [Send a signed transaction and wait for a receipt](examples/typescript/private-rpc/send-raw-transaction-sync/main.ts) | JSON-RPC | [Go](examples/go/private-rpc/) · [TypeScript](examples/typescript/private-rpc/) · [Python](examples/python/private-rpc/) · [Rust](examples/rust/private-rpc/) · [Bash](examples/curl/private-rpc/) |
| Block Builder ([docs](https://doc.flashblock.trade/bsc/block-builder/)) | [Submit](examples/go/block-builder/send-bundle/main.go), [replace and cancel](examples/rust/block-builder/send-bundle-replace/main.rs), or [simulate](examples/python/block-builder/call-bundle/main.py) | JSON-RPC | [Go](examples/go/block-builder/) · [TypeScript](examples/typescript/block-builder/) · [Python](examples/python/block-builder/) · [Rust](examples/rust/block-builder/) · [Bash](examples/curl/block-builder/) |
| TxBroadcast ([docs](https://doc.flashblock.trade/bsc/txbroadcast/)) | [Broadcast one](examples/go/txbroadcast/broadcast-tx/main.go) or [several transactions](examples/go/txbroadcast/broadcast-txs/main.go) | gRPC | [Go](examples/go/txbroadcast/) · [TypeScript](examples/typescript/txbroadcast/) · [Python](examples/python/txbroadcast/) · [Rust](examples/rust/txbroadcast/) · [Bash](examples/grpcurl/txbroadcast/) |

You can submit one signed backrun without subscribing first, whether your strategy uses Public Mempool, Private Mempool, or third-party data. Set `hash` to `Bundle.hash` for a private opportunity or to the transaction hash for a pending public transaction.

**Mainnet costs real funds.** Submission examples require `BSC_CONFIRM_MAINNET=1` for the individual command. Even self-transfers cost gas. Builder examples pay a 0.0002 BNB tip if included. The atomic example also approves and swaps tokens. Review all recipients and amounts. Use a dedicated low-balance wallet. Never share private keys, signed transactions or private RPC URLs.

[Authentication](docs/authentication.md) · [Endpoints](docs/endpoints.md) · [Errors and receipts](docs/errors.md) · [Gateway migration](docs/migration.md) · [Workflows](examples/recipes/README.md)

## Development

[Local tests](tests/README.md) use temporary credentials and mock services. See [contributing](CONTRIBUTING.md), [security](SECURITY.md) and the [changelog](CHANGELOG.md).

FlashBlock contributions are available under the [MIT license](LICENSE).
