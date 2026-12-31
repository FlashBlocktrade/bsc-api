# Responses and recovery

Check the HTTP status and JSON-RPC body. A successful HTTP response can carry an error. For example, a submission may return a hash like this illustrative response.

```json
{"jsonrpc":"2.0","id":1,"result":"0x1111111111111111111111111111111111111111111111111111111111111111"}
```

A private bid can instead return an unavailable target.

```json
{"jsonrpc":"2.0","id":1,"error":{"code":-32003,"message":"target unavailable"}}
```

| Symptom | Next step |
|---|---|
| HTTP 401, gRPC 16 or bid error -32001 | Verify the [header](authentication.md) and key. Check product access for gRPC 7. |
| JSON-RPC -32602 or gRPC 3 | Check parameter types, chain ID, encoding and batch size before retrying. |
| Bid error -32003 | Verify the opportunity hash and region. Discard expired opportunities. |
| Bid error -32005 or gRPC 8 | Respect quota and back off. Avoid overlapping subscriptions. |
| Timeout or disconnect after submitting | Check receipts by the signed transaction hashes before deciding whether to resubmit. |

A gateway hash confirms acceptance. Only a transaction receipt confirms inclusion. Check `status` for execution success and allow for reorgs. A bundle hash cannot be used as a transaction hash. Cancellation acceptance does not recall transactions already forwarded.
