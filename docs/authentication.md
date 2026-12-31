# Authentication

Create a key in the [dashboard](https://flashblock.trade/dash/) for the service you plan to call. Inject its raw value as `FLASH_BLOCK_API_KEY`. Each example sets the wire header. Supplying a preformatted Bearer string can cause authentication failures.

| Interface | Header or gRPC metadata | Access |
|---|---|---|
| Shared Private RPC | None | Preserve the exact RPC path |
| Block Builder JSON-RPC | `Authorization: Bearer <key>` | Submission or simulation, depending on method |
| Gateway v2 | `authorization: <key>` | Public Mempool or TxBroadcast |
| Gateway v1 | `apikey: <key>` | Public Mempool or TxBroadcast |
| Searcher gRPC | `authorization: Bearer <key>` | Private Mempool for subscriptions, any valid key for bids |
| Private Mempool HTTP and SSE | `Authorization: Bearer <key>` | Same rules as Searcher |

See [.env.example](../.env.example) for variable names. Load credentials into the process through a local secret manager. Avoid shell history, query strings, issue reports and logs. A dedicated `RPC_URL` may contain a credential. Never send `BSC_PRIVATE_KEY` to a service.
