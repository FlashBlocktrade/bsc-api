# BSC workflows

[简体中文](../README.zh-CN.md) · [All standalone examples](../README.md)

Run from the repository root using Python 3.11+ and uv. Credentials are described in [authentication](../../docs/authentication.md). Every command below is read-only or simulation-only by default.

## Simulate a Type 2 transaction, then check its receipt

Provide a key with simulation access and a dedicated signing wallet. [bundle.py](bundle.py) signs a 0 BNB self-transfer locally, prints its transaction hash, and checks the simulation status, inclusion and hash before allowing submission. There is no tip in this example. Fees are illustrative and inclusion is not guaranteed.

```sh
uv run --locked --project examples/python examples/recipes/bundle.py
```

For a real submission, append `--submit` and set `BSC_CONFIRM_MAINNET=1` for that command only. This signs and simulates again using the current nonce, then sends the exact bytes it simulated. Gas is payable on inclusion. Use the transaction hash printed on that run to inspect the receipt.

```sh
uv run --locked --project examples/python examples/recipes/receipt.py "$TX_HASH"
```

## Check a block stream

[blocks.py](blocks.py) is a protocol example for endpoints with confirmed NewBlocks access. Set `BLOCKS_ENDPOINT` to the assigned builder hostname with port 443. No default endpoint is assumed.

```sh
uv run --locked --project examples/python examples/recipes/blocks.py
```

## Read a private opportunity and return a bid

[bid.py](bid.py) reads a single SSE opportunity from a regional service. Use an authorized key. Keep the output private.

```sh
BSC_REGION=virginia uv run --locked --project examples/python examples/recipes/bid.py
```

To bid, start the process with `--submit` and `BSC_CONFIRM_MAINNET=1`. Have your local strategy read the first output line and write one JSON object to stdin before the opportunity expires. Close stdin after writing. The program checks the top-level opportunity hash and sends only the signed backrun to the same region. The original transaction stays out of the request. Inclusion may cost the bid amount plus gas.

```json
{"hash":"0x<Bundle.hash>","txs":["0x<signed-backrun>"]}
```

Verify the opportunity, contract and economics before signing. When a proxy bid is required, call the advertised `proxyBidContract` with the four refund fields in [the order specified by the service](https://doc.flashblock.trade/bsc/private-mempool/bid/) and the bid in `msg.value`. This example leaves trade selection and signing to your strategy.
