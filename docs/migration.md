# Migrating from Gateway v1 to v2

Use a FlashBlock key and the [TLS endpoint](endpoints.md). Start with a read-only subscription. Match the service name and metadata before trying a broadcast.

| Property | [Compatible v1](../proto/fbl_v1.proto) | [Native v2](../proto/fbl_v2.proto) |
|---|---|---|
| Service | `blockchain.Gateway` | `fbl.bsc.v2.Gateway` |
| Raw key metadata | `apikey` | `authorization` |
| Submission | `SendTx`, `SendTxs` | `BroadcastTx`, `BroadcastTxs` |
| Encoding | Hex of one outer RLP list even for one transaction | Canonical signed bytes, one value per transaction |
| Hash | Hex text | 32 bytes |
| NewTxs | Set `node_validation=false`. Unwrap the RLP string for typed transactions before hashing. | The low-latency stream delivers canonical bytes. Hash them directly. |

Both streams deliver one `response.tx` at a time. The sender can be empty. Use the [local codec test](../examples/go/txbroadcast/codec_test.go) before switching clients. The schema includes NewBlocks. Check service availability before depending on it.
