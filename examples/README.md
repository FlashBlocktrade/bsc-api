# BSC examples

[简体中文](README.zh-CN.md) · [Home](../README.md) · [Workflows](recipes/README.md)

Run **one** command from the repository root. For the low-latency `NewTxs` gRPC stream, install uv and set `FLASH_BLOCK_API_KEY` to a key with Public Mempool access.

```sh
uv run --locked --project examples/python examples/python/public-mempool/new-txs/main.py
```

## Setup

- Go 1.26+ uses the checked-in [Go bindings](go/pb/). When copying an example, copy its pb package and update the import prefix.
- TypeScript uses Bun. Install with `(cd examples/typescript && bun install --frozen-lockfile)`.
- Python uses uv and Python 3.11+. Rust uses Cargo with the pinned 1.96.0 toolchain. Both install dependencies on first run.
- CLI examples use Bash with curl or grpcurl (with `-expand-headers`). Install jq and uv for signing and JSON preparation.
- Keep [proto/](../proto/) in place for gRPC. When copying Python, TypeScript or grpcurl examples, put the corresponding proto next to the entry file.

Use a secret manager to provide the variables in [.env.example](../.env.example). Pass a raw `FLASH_BLOCK_API_KEY` for authenticated methods and a local `BSC_PRIVATE_KEY` for signing. Set the full HTTPS `RPC_URL` for Private RPC. See [authentication](../docs/authentication.md) and [endpoints](../docs/endpoints.md).

**Mainnet submissions are disabled by default.** After reviewing the code, set `BSC_CONFIRM_MAINNET=1` for one sending command only. Never enable it globally. Transactions cost gas, including self-transfers. Simulations can consume your quota. Check [receipts](../docs/errors.md) before any retry.

## Examples

| Scenario | API key access | Local signing | Go | TypeScript | Python | Rust | CLI |
|---|---|---|---|---|---|---|---|
| `block-builder/send-bundle` | submit | Yes | [Go](go/block-builder/send-bundle/main.go) | [TS](typescript/block-builder/send-bundle/main.ts) | [Py](python/block-builder/send-bundle/main.py) | [Rust](rust/block-builder/send-bundle/main.rs) | [curl](curl/block-builder/send-bundle/main.sh) |
| `block-builder/send-bundle-atomic` | submit | Yes | [Go](go/block-builder/send-bundle-atomic/main.go) | [TS](typescript/block-builder/send-bundle-atomic/main.ts) | [Py](python/block-builder/send-bundle-atomic/main.py) | [Rust](rust/block-builder/send-bundle-atomic/main.rs) | [curl](curl/block-builder/send-bundle-atomic/main.sh) |
| `block-builder/send-bundle-window` | submit | Yes | [Go](go/block-builder/send-bundle-window/main.go) | [TS](typescript/block-builder/send-bundle-window/main.ts) | [Py](python/block-builder/send-bundle-window/main.py) | [Rust](rust/block-builder/send-bundle-window/main.rs) | [curl](curl/block-builder/send-bundle-window/main.sh) |
| `block-builder/send-bundle-replace` | submit | Yes | [Go](go/block-builder/send-bundle-replace/main.go) | [TS](typescript/block-builder/send-bundle-replace/main.ts) | [Py](python/block-builder/send-bundle-replace/main.py) | [Rust](rust/block-builder/send-bundle-replace/main.rs) | [curl](curl/block-builder/send-bundle-replace/main.sh) |
| `block-builder/send-private-transaction` | submit | Yes | [Go](go/block-builder/send-private-transaction/main.go) | [TS](typescript/block-builder/send-private-transaction/main.ts) | [Py](python/block-builder/send-private-transaction/main.py) | [Rust](rust/block-builder/send-private-transaction/main.rs) | [curl](curl/block-builder/send-private-transaction/main.sh) |
| `block-builder/call-bundle` | simulate | Yes | [Go](go/block-builder/call-bundle/main.go) | [TS](typescript/block-builder/call-bundle/main.ts) | [Py](python/block-builder/call-bundle/main.py) | [Rust](rust/block-builder/call-bundle/main.rs) | [curl](curl/block-builder/call-bundle/main.sh) |
| `private-rpc/send-raw-transaction` | None | Yes | [Go](go/private-rpc/send-raw-transaction/main.go) | [TS](typescript/private-rpc/send-raw-transaction/main.ts) | [Py](python/private-rpc/send-raw-transaction/main.py) | [Rust](rust/private-rpc/send-raw-transaction/main.rs) | [curl](curl/private-rpc/send-raw-transaction/main.sh) |
| `private-rpc/send-raw-transaction-sync` | None | Yes | [Go](go/private-rpc/send-raw-transaction-sync/main.go) | [TS](typescript/private-rpc/send-raw-transaction-sync/main.ts) | [Py](python/private-rpc/send-raw-transaction-sync/main.py) | [Rust](rust/private-rpc/send-raw-transaction-sync/main.rs) | [curl](curl/private-rpc/send-raw-transaction-sync/main.sh) |
| `private-rpc/send-bundle` | None | Yes | [Go](go/private-rpc/send-bundle/main.go) | [TS](typescript/private-rpc/send-bundle/main.ts) | [Py](python/private-rpc/send-bundle/main.py) | [Rust](rust/private-rpc/send-bundle/main.rs) | [curl](curl/private-rpc/send-bundle/main.sh) |
| `txbroadcast/broadcast-tx` | tx_broadcast | Yes | [Go](go/txbroadcast/broadcast-tx/main.go) | [TS](typescript/txbroadcast/broadcast-tx/main.ts) | [Py](python/txbroadcast/broadcast-tx/main.py) | [Rust](rust/txbroadcast/broadcast-tx/main.rs) | [grpcurl](grpcurl/txbroadcast/broadcast-tx/main.sh) |
| `txbroadcast/broadcast-txs` | tx_broadcast | Yes | [Go](go/txbroadcast/broadcast-txs/main.go) | [TS](typescript/txbroadcast/broadcast-txs/main.ts) | [Py](python/txbroadcast/broadcast-txs/main.py) | [Rust](rust/txbroadcast/broadcast-txs/main.rs) | [grpcurl](grpcurl/txbroadcast/broadcast-txs/main.sh) |
| `txbroadcast/send-tx` | tx_broadcast | Yes | [Go](go/txbroadcast/send-tx/main.go) | [TS](typescript/txbroadcast/send-tx/main.ts) | [Py](python/txbroadcast/send-tx/main.py) | [Rust](rust/txbroadcast/send-tx/main.rs) | [grpcurl](grpcurl/txbroadcast/send-tx/main.sh) |
| `txbroadcast/send-txs` | tx_broadcast | Yes | [Go](go/txbroadcast/send-txs/main.go) | [TS](typescript/txbroadcast/send-txs/main.ts) | [Py](python/txbroadcast/send-txs/main.py) | [Rust](rust/txbroadcast/send-txs/main.rs) | [grpcurl](grpcurl/txbroadcast/send-txs/main.sh) |
| `public-mempool/new-txs` · Low-latency | public_mempool | No | [Go](go/public-mempool/new-txs/main.go) | [TS](typescript/public-mempool/new-txs/main.ts) | [Py](python/public-mempool/new-txs/main.py) | [Rust](rust/public-mempool/new-txs/main.rs) | [grpcurl](grpcurl/public-mempool/new-txs/main.sh) |
| `public-mempool/new-txs-compatible` | public_mempool | No | [Go](go/public-mempool/new-txs-compatible/main.go) | [TS](typescript/public-mempool/new-txs-compatible/main.ts) | [Py](python/public-mempool/new-txs-compatible/main.py) | [Rust](rust/public-mempool/new-txs-compatible/main.rs) | [grpcurl](grpcurl/public-mempool/new-txs-compatible/main.sh) |
| `private-mempool/subscribe` | private_mempool | No | [Go](go/private-mempool/subscribe/main.go) | [TS](typescript/private-mempool/subscribe/main.ts) | [Py](python/private-mempool/subscribe/main.py) | [Rust](rust/private-mempool/subscribe/main.rs) | [grpcurl](grpcurl/private-mempool/subscribe/main.sh) |
| `private-mempool/subscribe-sse` | private_mempool | No | [Go](go/private-mempool/subscribe-sse/main.go) | [TS](typescript/private-mempool/subscribe-sse/main.ts) | [Py](python/private-mempool/subscribe-sse/main.py) | [Rust](rust/private-mempool/subscribe-sse/main.rs) | [curl](curl/private-mempool/subscribe-sse/main.sh) |
| `private-mempool/send-mev-bundle` | Valid key | No | [Go](go/private-mempool/send-mev-bundle/main.go) | [TS](typescript/private-mempool/send-mev-bundle/main.ts) | [Py](python/private-mempool/send-mev-bundle/main.py) | [Rust](rust/private-mempool/send-mev-bundle/main.rs) | [grpcurl](grpcurl/private-mempool/send-mev-bundle/main.sh) |
| `private-mempool/send-mev-bundle-http` | Valid key | No | [Go](go/private-mempool/send-mev-bundle-http/main.go) | [TS](typescript/private-mempool/send-mev-bundle-http/main.ts) | [Py](python/private-mempool/send-mev-bundle-http/main.py) | [Rust](rust/private-mempool/send-mev-bundle-http/main.rs) | [curl](curl/private-mempool/send-mev-bundle-http/main.sh) |

## Send Bundle

Builder bundles pay 0.0002 BNB to the tip address `0x57680905680223b2ed4b991fa668acdaa386f55f` as their final transaction. The basic example first transfers 0 BNB to yourself. At 0.1 gwei with 21,000 gas per transaction, both transfers cost 0.0002042 BNB in total. A tip cannot guarantee inclusion. The Private RPC bundle does not include this transfer.

- Atomic execution approves a 0.0001 WBNB swap for USDT on PancakeSwap V2. Set `MIN_USDT_OUT_WEI` from a current quote and your slippage budget, in 18-decimal base units. The value must be a positive uint256.
- The window example targets the latest height plus four blocks and sets a 30-second deadline.
- Replace and cancel uses one UUID and increasing replacement nonces. A cancellation acknowledgement cannot recall a forwarded transaction.

## Searcher bids

Save the current top-level opportunity hash and one locally signed backrun in `offer.json`. Keep the original user transaction out of the file. A bid can spend the bid amount and gas. See the [regional bidding workflow](recipes/README.md#read-a-private-opportunity-and-return-a-bid) for refund terms.

```json
{"hash":"0x<32-byte-opportunity-hash>","txs":["0x<signed-backrun>"]}
```

## Commands

Choose one language per scenario. Set the required variables first. Sending commands stop before signing or making a request unless you explicitly confirm mainnet submission.

<details>
<summary>block-builder/send-bundle</summary>

```sh
go -C examples/go run ./block-builder/send-bundle
(cd examples/typescript && bun block-builder/send-bundle/main.ts)
uv run --locked --project examples/python examples/python/block-builder/send-bundle/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin block-builder-send-bundle
bash examples/curl/block-builder/send-bundle/main.sh
```

</details>

<details>
<summary>block-builder/send-bundle-atomic</summary>

```sh
go -C examples/go run ./block-builder/send-bundle-atomic
(cd examples/typescript && bun block-builder/send-bundle-atomic/main.ts)
uv run --locked --project examples/python examples/python/block-builder/send-bundle-atomic/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin block-builder-send-bundle-atomic
bash examples/curl/block-builder/send-bundle-atomic/main.sh
```

</details>

<details>
<summary>block-builder/send-bundle-window</summary>

```sh
go -C examples/go run ./block-builder/send-bundle-window
(cd examples/typescript && bun block-builder/send-bundle-window/main.ts)
uv run --locked --project examples/python examples/python/block-builder/send-bundle-window/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin block-builder-send-bundle-window
bash examples/curl/block-builder/send-bundle-window/main.sh
```

</details>

<details>
<summary>block-builder/send-bundle-replace</summary>

```sh
go -C examples/go run ./block-builder/send-bundle-replace
(cd examples/typescript && bun block-builder/send-bundle-replace/main.ts)
uv run --locked --project examples/python examples/python/block-builder/send-bundle-replace/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin block-builder-send-bundle-replace
bash examples/curl/block-builder/send-bundle-replace/main.sh
```

</details>

<details>
<summary>block-builder/send-private-transaction</summary>

```sh
go -C examples/go run ./block-builder/send-private-transaction
(cd examples/typescript && bun block-builder/send-private-transaction/main.ts)
uv run --locked --project examples/python examples/python/block-builder/send-private-transaction/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin block-builder-send-private-transaction
bash examples/curl/block-builder/send-private-transaction/main.sh
```

</details>

<details>
<summary>block-builder/call-bundle</summary>

```sh
go -C examples/go run ./block-builder/call-bundle
(cd examples/typescript && bun block-builder/call-bundle/main.ts)
uv run --locked --project examples/python examples/python/block-builder/call-bundle/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin block-builder-call-bundle
bash examples/curl/block-builder/call-bundle/main.sh
```

</details>

<details>
<summary>private-rpc/send-raw-transaction</summary>

```sh
go -C examples/go run ./private-rpc/send-raw-transaction
(cd examples/typescript && bun private-rpc/send-raw-transaction/main.ts)
uv run --locked --project examples/python examples/python/private-rpc/send-raw-transaction/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin private-rpc-send-raw-transaction
bash examples/curl/private-rpc/send-raw-transaction/main.sh
```

</details>

<details>
<summary>private-rpc/send-raw-transaction-sync</summary>

```sh
go -C examples/go run ./private-rpc/send-raw-transaction-sync
(cd examples/typescript && bun private-rpc/send-raw-transaction-sync/main.ts)
uv run --locked --project examples/python examples/python/private-rpc/send-raw-transaction-sync/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin private-rpc-send-raw-transaction-sync
bash examples/curl/private-rpc/send-raw-transaction-sync/main.sh
```

</details>

<details>
<summary>private-rpc/send-bundle</summary>

```sh
go -C examples/go run ./private-rpc/send-bundle
(cd examples/typescript && bun private-rpc/send-bundle/main.ts)
uv run --locked --project examples/python examples/python/private-rpc/send-bundle/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin private-rpc-send-bundle
bash examples/curl/private-rpc/send-bundle/main.sh
```

</details>

<details>
<summary>txbroadcast/broadcast-tx</summary>

```sh
go -C examples/go run ./txbroadcast/broadcast-tx
(cd examples/typescript && bun txbroadcast/broadcast-tx/main.ts)
uv run --locked --project examples/python examples/python/txbroadcast/broadcast-tx/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin txbroadcast-broadcast-tx
bash examples/grpcurl/txbroadcast/broadcast-tx/main.sh
```

</details>

<details>
<summary>txbroadcast/broadcast-txs</summary>

```sh
go -C examples/go run ./txbroadcast/broadcast-txs
(cd examples/typescript && bun txbroadcast/broadcast-txs/main.ts)
uv run --locked --project examples/python examples/python/txbroadcast/broadcast-txs/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin txbroadcast-broadcast-txs
bash examples/grpcurl/txbroadcast/broadcast-txs/main.sh
```

</details>

<details>
<summary>txbroadcast/send-tx</summary>

```sh
go -C examples/go run ./txbroadcast/send-tx
(cd examples/typescript && bun txbroadcast/send-tx/main.ts)
uv run --locked --project examples/python examples/python/txbroadcast/send-tx/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin txbroadcast-send-tx
bash examples/grpcurl/txbroadcast/send-tx/main.sh
```

</details>

<details>
<summary>txbroadcast/send-txs</summary>

```sh
go -C examples/go run ./txbroadcast/send-txs
(cd examples/typescript && bun txbroadcast/send-txs/main.ts)
uv run --locked --project examples/python examples/python/txbroadcast/send-txs/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin txbroadcast-send-txs
bash examples/grpcurl/txbroadcast/send-txs/main.sh
```

</details>

<details>
<summary>public-mempool/new-txs · Low-latency</summary>

```sh
go -C examples/go run ./public-mempool/new-txs
(cd examples/typescript && bun public-mempool/new-txs/main.ts)
uv run --locked --project examples/python examples/python/public-mempool/new-txs/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin public-mempool-new-txs
bash examples/grpcurl/public-mempool/new-txs/main.sh
```

</details>

<details>
<summary>public-mempool/new-txs-compatible</summary>

```sh
go -C examples/go run ./public-mempool/new-txs-compatible
(cd examples/typescript && bun public-mempool/new-txs-compatible/main.ts)
uv run --locked --project examples/python examples/python/public-mempool/new-txs-compatible/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin public-mempool-new-txs-compatible
bash examples/grpcurl/public-mempool/new-txs-compatible/main.sh
```

</details>

<details>
<summary>private-mempool/subscribe</summary>

```sh
go -C examples/go run ./private-mempool/subscribe
(cd examples/typescript && bun private-mempool/subscribe/main.ts)
uv run --locked --project examples/python examples/python/private-mempool/subscribe/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin private-mempool-subscribe
bash examples/grpcurl/private-mempool/subscribe/main.sh
```

</details>

<details>
<summary>private-mempool/subscribe-sse</summary>

```sh
go -C examples/go run ./private-mempool/subscribe-sse
(cd examples/typescript && bun private-mempool/subscribe-sse/main.ts)
uv run --locked --project examples/python examples/python/private-mempool/subscribe-sse/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin private-mempool-subscribe-sse
bash examples/curl/private-mempool/subscribe-sse/main.sh
```

</details>

<details>
<summary>private-mempool/send-mev-bundle</summary>

```sh
go -C examples/go run ./private-mempool/send-mev-bundle < offer.json
(cd examples/typescript && bun private-mempool/send-mev-bundle/main.ts) < offer.json
uv run --locked --project examples/python examples/python/private-mempool/send-mev-bundle/main.py < offer.json
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin private-mempool-send-mev-bundle < offer.json
bash examples/grpcurl/private-mempool/send-mev-bundle/main.sh < offer.json
```

</details>

<details>
<summary>private-mempool/send-mev-bundle-http</summary>

```sh
go -C examples/go run ./private-mempool/send-mev-bundle-http < offer.json
(cd examples/typescript && bun private-mempool/send-mev-bundle-http/main.ts) < offer.json
uv run --locked --project examples/python examples/python/private-mempool/send-mev-bundle-http/main.py < offer.json
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin private-mempool-send-mev-bundle-http < offer.json
bash examples/curl/private-mempool/send-mev-bundle-http/main.sh < offer.json
```

</details>
