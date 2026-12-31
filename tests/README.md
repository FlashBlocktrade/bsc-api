# Local verification

Use Go 1.26+, Bun, Python 3.11+ with uv, Rust 1.96.0, Bash, curl, jq, grpcurl and OpenSSL 3. From the repository root, prepare public dependencies and run the checks below.

```sh
go -C examples/go mod download
go -C examples/go mod verify
go -C examples/go test ./...
go -C examples/go vet ./...
(cd examples/typescript && bun install --frozen-lockfile && bun run typecheck)
uv sync --locked --project examples/python
uv run --no-project --with eth-account==0.13.7 python -c 'import eth_account'
cargo fetch --locked --manifest-path examples/rust/Cargo.toml
uv run --locked --project examples/python python -m unittest discover -s tests
uv run --locked --project examples/python tests/smoke.py --cli --compiled
```

The smoke suite creates temporary wallets, API credentials and TLS certificates. It maps the sample endpoints to loopback, checks signing and encoding against common transaction vectors, and tests authentication, input rejection and stream handling. Rust gRPC uses plaintext loopback in this suite. Drop `--cli` to skip Bash, or `--compiled` to skip Go and Rust. No mainnet account is required.

For the offline encoding benchmark run `go -C examples/go test ./txbroadcast -run '^TestTxBroadcastCodec$' -bench '^BenchmarkTxBroadcast$' -benchmem -cpu=1`. Results exclude network, validation and inclusion time.
