# BSC mainnet endpoints

| Service | Endpoint |
|---|---|
| Private RPC Prime | `https://bsc.flashblock.trade/` |
| Private RPC Privacy | `https://bsc.flashblock.trade/privacy` |
| Builder and private bid JSON-RPC | `https://bscbuilder.flashblock.trade/` |
| Private Mempool SSE | `https://bscbuilder.flashblock.trade/stream` |
| Gateway v1, Gateway v2 and Searcher | `bscbuilder.flashblock.trade:443` over TLS |

Use chain ID 56. Set `RPC_URL` for the Private RPC examples. Preserve the exact case and path for dedicated URLs. Keep subscriptions and bids on the same regional instance, e.g. `virginia.bscbuilder.flashblock.trade`. Check [current regions and access](https://doc.flashblock.trade/bsc/block-builder/endpoints/) for your service before sending.
