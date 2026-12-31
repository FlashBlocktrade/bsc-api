# BSC 接入示例

[English](README.md) · [首页](../README.zh-CN.md)

从 `bsc-api` 目录运行下列命令。每个入口位于 `examples/<语言或工具>/<产品>/<接口>/main.*`。选择一种语言即可，各示例可独立运行。首次运行会下载公开依赖。

## 订阅 Public Mempool

将已开通 Public Mempool 的 API Key 原文设置为 `FLASH_BLOCK_API_KEY`，再任选一条命令通过 gRPC 订阅 `NewTxs` 低延迟版。只读订阅无需签名。使用 grpcurl 时按 Ctrl+C 退出。

```sh
go -C examples/go run ./public-mempool/new-txs
(cd examples/typescript && bun install --frozen-lockfile && bun public-mempool/new-txs/main.ts)
uv run --locked --project examples/python examples/python/public-mempool/new-txs/main.py
cargo run --locked --manifest-path examples/rust/Cargo.toml --bin public-mempool-new-txs
bash examples/grpcurl/public-mempool/new-txs/main.sh
```

切换接口时，替换命令中的产品和接口名。Rust 用连字符拼接两者，如 `block-builder-call-bundle`。终端脚本选用下表对应的工具目录。

## 凭据与费用

**发送、广播和回传竞价默认关闭。** 核对交易内容后，仅在目标命令前添加 `BSC_CONFIRM_MAINNET=1`。不要在全局环境中开启。订阅和模拟无需此变量。组合示例见 [业务流程](recipes/README.md)。

- `FLASH_BLOCK_API_KEY` 是当前产品的 API Key 原文，不加 Bearer。用同一变量名切换产品时，请核对权限。可从 [FlashBlock](https://flashblock.trade/) 申请。
- `BSC_PRIVATE_KEY` 是本地专用账户的 64 位十六进制私钥，可带 `0x` 前缀。通过本地密钥管理工具注入环境变量。切勿把私钥填入网页、源码或命令历史。
- 运行 `private-rpc/` 下的示例前，先将环境变量 `RPC_URL` 设为选定的完整 HTTPS 地址。共享 Prime 使用 `https://bsc.flashblock.trade/`，Privacy 使用 `https://bsc.flashblock.trade/privacy`，专属地址请从控制台原样复制。未设置时示例停止运行。
- 其他示例内置对应的主网入口。签名示例使用 BSC 主网（链 ID `56`），自动查询 nonce。模拟取 `latest`，提交取 `pending`。
- **发送和广播示例会提交真实主网交易。** 零金额自转入块也会产生 Gas 费用。普通转账使用 21,000 Gas，默认单价 0.1 gwei。Block Builder 的 [Send Bundle](#send-bundle) 示例还会向 Builder Tip EOA 转账 0.0002 BNB，其中原子执行示例会兑换代币。使用专用小额账户，超时后先查交易状态再决定是否重试。

[各接口的完整运行命令](README.md#commands)

## 接口索引

表中权限为所需 API Key 权限，免 Key 的入口不读取该变量。本地签名的示例还需要 `BSC_PRIVATE_KEY`。点击方法名可查看 Go 源码，其他语言按相同路径查找。

| 产品 / 接口目录 | 方法 | 权限 | 本地签名 | 终端 |
| --- | --- | --- | --- | --- |
| `block-builder/send-bundle` | [eth_sendBundle · Builder Tip](go/block-builder/send-bundle/main.go) | submit | 是 | [cURL](curl/block-builder/send-bundle/main.sh) |
| `block-builder/send-bundle-atomic` | [eth_sendBundle · Atomic Execution](go/block-builder/send-bundle-atomic/main.go) | submit | 是 | [cURL](curl/block-builder/send-bundle-atomic/main.sh) |
| `block-builder/send-bundle-window` | [eth_sendBundle · Block & Time](go/block-builder/send-bundle-window/main.go) | submit | 是 | [cURL](curl/block-builder/send-bundle-window/main.sh) |
| `block-builder/send-bundle-replace` | [eth_sendBundle · Replace & Cancel](go/block-builder/send-bundle-replace/main.go) | submit | 是 | [cURL](curl/block-builder/send-bundle-replace/main.sh) |
| `block-builder/send-private-transaction` | [eth_sendPrivateTransaction](go/block-builder/send-private-transaction/main.go) | submit | 是 | [cURL](curl/block-builder/send-private-transaction/main.sh) |
| `block-builder/call-bundle` | [eth_callBundle](go/block-builder/call-bundle/main.go) | simulate | 是 | [cURL](curl/block-builder/call-bundle/main.sh) |
| `private-rpc/send-raw-transaction` | [eth_sendRawTransaction](go/private-rpc/send-raw-transaction/main.go) | 免 Key | 是 | [cURL](curl/private-rpc/send-raw-transaction/main.sh) |
| `private-rpc/send-raw-transaction-sync` | [eth_sendRawTransactionSync](go/private-rpc/send-raw-transaction-sync/main.go) | 免 Key | 是 | [cURL](curl/private-rpc/send-raw-transaction-sync/main.sh) |
| `private-rpc/send-bundle` | [eth_sendBundle](go/private-rpc/send-bundle/main.go) | 免 Key | 是 | [cURL](curl/private-rpc/send-bundle/main.sh) |
| `txbroadcast/broadcast-tx` | [BroadcastTx](go/txbroadcast/broadcast-tx/main.go) | tx_broadcast | 是 | [grpcurl](grpcurl/txbroadcast/broadcast-tx/main.sh) |
| `txbroadcast/broadcast-txs` | [BroadcastTxs](go/txbroadcast/broadcast-txs/main.go) | tx_broadcast | 是 | [grpcurl](grpcurl/txbroadcast/broadcast-txs/main.sh) |
| `txbroadcast/send-tx` | [SendTx](go/txbroadcast/send-tx/main.go) | tx_broadcast | 是 | [grpcurl](grpcurl/txbroadcast/send-tx/main.sh) |
| `txbroadcast/send-txs` | [SendTxs](go/txbroadcast/send-txs/main.go) | tx_broadcast | 是 | [grpcurl](grpcurl/txbroadcast/send-txs/main.sh) |
| `public-mempool/new-txs` | [NewTxs（低延迟版）](go/public-mempool/new-txs/main.go) | public_mempool | 否 | [grpcurl](grpcurl/public-mempool/new-txs/main.sh) |
| `public-mempool/new-txs-compatible` | [NewTxs（兼容）](go/public-mempool/new-txs-compatible/main.go) | public_mempool | 否 | [grpcurl](grpcurl/public-mempool/new-txs-compatible/main.sh) |
| `private-mempool/subscribe` | [SubscribeMempool](go/private-mempool/subscribe/main.go) | private_mempool | 否 | [grpcurl](grpcurl/private-mempool/subscribe/main.sh) |
| `private-mempool/subscribe-sse` | [GET /stream](go/private-mempool/subscribe-sse/main.go) | private_mempool | 否 | [cURL](curl/private-mempool/subscribe-sse/main.sh) |
| `private-mempool/send-mev-bundle` | [SendMevBundle](go/private-mempool/send-mev-bundle/main.go) | 有效 API Key | 否 | [grpcurl](grpcurl/private-mempool/send-mev-bundle/main.sh) |
| `private-mempool/send-mev-bundle-http` | [eth_sendMevBundle](go/private-mempool/send-mev-bundle-http/main.go) | 有效 API Key | 否 | [cURL](curl/private-mempool/send-mev-bundle-http/main.sh) |

## 安装与单文件复用

每个入口包含完整调用逻辑，复制时保留相应语言的依赖声明。gRPC 使用随包的 [协议源文件](../proto/)，无需手工安装 protoc。

| 语言或工具 | 环境与依赖 |
| --- | --- |
| Go | Go 1.26+。使用 [go.mod](go/go.mod) 和 go.sum。gRPC 的 [pb](go/pb/) 是已生成的客户端。复制到其他模块时一同复制相应的包并更新 import 路径。 |
| TypeScript | 使用 Bun 和 [package.json](typescript/package.json)。首次在 typescript 目录执行 `bun install --frozen-lockfile`。 |
| Python | Python 3.11+ 和 uv。使用 [pyproject.toml](python/pyproject.toml) 与 uv.lock，`uv run --locked` 自动准备依赖。 |
| Rust | 使用 Rust 1.96 和 [Cargo.toml](rust/Cargo.toml)。独立包的每个 `[[bin]]` 指向一个 main.rs。[build.rs](rust/build.rs) 从随附协议生成 gRPC 客户端。 |
| cURL、grpcurl | 使用 Bash 运行 main.sh。签名脚本需要 uv，本地调用 eth-account。JSON-RPC 及 MEV 回传还需要 jq。grpcurl 使用支持 `-expand-headers` 的版本。 |

TypeScript、Python 和 grpcurl 的 gRPC 示例也可将对应的 [fbl_v2.proto](../proto/fbl_v2.proto)、[fbl_v1.proto](../proto/fbl_v1.proto) 或 [searcher.proto](../proto/searcher.proto) 放在入口文件旁。分别用于原生 Gateway、兼容 Gateway 和 Searcher。

## Send Bundle

**确认后会向 BSC 主网提交。** 所有示例都从本地环境变量 `BSC_PRIVATE_KEY` 读取签名账户的私钥。请只运行所需的示例。

### 通过 Block Builder 提交

用 `FLASH_BLOCK_API_KEY` 提供有 `submit` 权限的 API Key 原文。程序自动添加 `Bearer` 前缀。四个场景都在本地签名，将小费转账放在交易列表末尾。取消时传空列表。

| 场景 | Go | TypeScript | Python | Rust | Bash |
| --- | --- | --- | --- | --- | --- |
| Builder Tip | [main.go](go/block-builder/send-bundle/main.go) | [main.ts](typescript/block-builder/send-bundle/main.ts) | [main.py](python/block-builder/send-bundle/main.py) | [main.rs](rust/block-builder/send-bundle/main.rs) | [main.sh](curl/block-builder/send-bundle/main.sh) |
| Atomic Execution | [main.go](go/block-builder/send-bundle-atomic/main.go) | [main.ts](typescript/block-builder/send-bundle-atomic/main.ts) | [main.py](python/block-builder/send-bundle-atomic/main.py) | [main.rs](rust/block-builder/send-bundle-atomic/main.rs) | [main.sh](curl/block-builder/send-bundle-atomic/main.sh) |
| Block & Time | [main.go](go/block-builder/send-bundle-window/main.go) | [main.ts](typescript/block-builder/send-bundle-window/main.ts) | [main.py](python/block-builder/send-bundle-window/main.py) | [main.rs](rust/block-builder/send-bundle-window/main.rs) | [main.sh](curl/block-builder/send-bundle-window/main.sh) |
| Replace & Cancel | [main.go](go/block-builder/send-bundle-replace/main.go) | [main.ts](typescript/block-builder/send-bundle-replace/main.ts) | [main.py](python/block-builder/send-bundle-replace/main.py) | [main.rs](rust/block-builder/send-bundle-replace/main.rs) | [main.sh](curl/block-builder/send-bundle-replace/main.sh) |

**Builder Tip** 在同一次 `eth_sendBundle` 请求中按顺序提交两笔交易。

| 顺序 | 同一账户的 nonce | 交易 |
| --- | --- | --- |
| `txs[0]` | `n`，通过 `pending` 查询 | 用 0 BNB 自转演示业务交易。接入时替换为自己的业务交易。 |
| `txs[1]` | `n + 1` | 向 Builder Tip EOA `0x57680905680223b2ed4b991fa668acdaa386f55f` 转入 **0.0002 BNB**。 |

Builder Tip 参与竞价。省略 Tip 可能导致交易包未被收录，支付 Tip 也不保证入块。示例推荐 Tip 为 0.0002 BNB，可根据竞争程度、预期收益和预算调整。按 0.1 gwei 计算，示例两笔交易成功上链共支出 **0.0002042 BNB**，含 0.0000042 BNB Gas 费。

**Atomic Execution** 先授权 PancakeSwap V2 Router 使用 0.0001 WBNB，再兑换成 USDT 转回本账户，最后支付 0.0002 BNB 小费。备好 WBNB 和支付 Gas、小费的 BNB。按当前报价及可接受的滑点设置环境变量 `MIN_USDT_OUT_WEI`，指定最低到账量（正整数，最大值为 2²⁵⁶ − 1，1 USDT = 10¹⁸ 个最小单位）。兑换有效期 120 秒，三笔交易的 Gas 上限依次为 60,000、200,000 和 21,000。默认任一笔失败则整包不收录。

**Block & Time** 使用与 Builder Tip 相同的两笔交易。读取最新块高加 4 后转为十六进制 `blockNumber`，将 `maxTimestamp` 设为当前 Unix 秒数加 30（`minTimestamp` / `maxTimestamp` 仅接受 JSON 整数，不支持十六进制）。只在指定高度且区块时间未超过截止时间时尝试收录。

**Replace & Cancel** 连续发出三次请求。程序生成一个 UUID，沿用同一 API Key，将 `replacementNonce` 从 1 递增到 3。前两次指定当前高度加 20 为目标块。第一次提交自转和小费，第二次将自转的 Gas 单价提高到 0.2 gwei 并重签，连同原小费重新提交。第三次传 `txs: []` 取消。前两次响应应为 `accepted`，最后一次的 `cancellationAccepted` 只表示收到取消请求。已转发的交易仍可能上链并产生费用。

### 通过 PrivateRPC 提交

[Go](go/private-rpc/send-bundle/main.go) · [TypeScript](typescript/private-rpc/send-bundle/main.ts) · [Python](python/private-rpc/send-bundle/main.py) · [Rust](rust/private-rpc/send-bundle/main.rs) · [cURL](curl/private-rpc/send-bundle/main.sh)

PrivateRPC 免 API Key。设置好 `RPC_URL` 后运行示例，提交一笔 0 BNB 自转，无需 Builder Tip，入块后支付 Gas。普通交易包不进入 Private Mempool 的回跑竞价。

### 运行示例

以 Block Builder 为例，在 `bsc-api` 目录中使用 Go 1.26 或更新版本运行。使用 PrivateRPC 时将命令中的 `block-builder` 换成 `private-rpc`。

```sh
go -C examples/go run ./block-builder/send-bundle
```

其他场景将命令中的 `send-bundle` 换为 `send-bundle-atomic`、`send-bundle-window` 或 `send-bundle-replace`。程序输出 Bundle 哈希或替换状态后退出，不模拟、不等待回执。哈希只表示入口已接纳请求。请用包内每笔交易的哈希查询回执，确认入块和执行结果。要在本地检查基础示例的签名和请求格式，可运行 `go -C examples/go test ./block-builder/send-bundle`，无需凭据，也不会提交主网交易。

## Searcher

[订阅](go/private-mempool/subscribe/main.go)需要 `private_mempool` 权限及订单来源授权。SSE 使用 `https://bscbuilder.flashblock.trade/stream`，gRPC 连接 `bscbuilder.flashblock.trade:443`。程序自行添加 Bearer 前缀。

回传需要实时机会的顶层 hash 和自己的一笔已签名 Backrun 交易。通过标准输入提供如下 JSON，替换占位符后保存为 `offer.json`。若事件指定 `proxyBidContract`，在 Backrun 交易中调用该合约的 `proxyBid`，按顺序原样传入事件中的 `rpcRefundAddress`、`rpcRefundRateBps`、`traderRefundAddress` 和 `traderRefundRateBps`，通过 `msg.value` 支付竞价款。不要附带用户交易。

```json
{"hash":"0x<32-byte-opportunity-hash>","txs":["0x<signed-backrun>"]}
```

**确认后会参与真实竞价。** 在事件过期前向同一实例回传，入块后可能支付竞价款和 Gas。示例从 `FLASH_BLOCK_API_KEY` 读取凭据，HTTP 和 gRPC 在同一实例上共享每个 Key 每秒 10 次的额度。成功返回的组合 Bundle 哈希表示服务已接纳。

```sh
go -C examples/go run ./private-mempool/send-mev-bundle < offer.json
```

## gRPC 请求参数

- TxBroadcast 原生方法用 `authorization` metadata，`BroadcastTx` 传一笔签名交易的 `raw_tx` 字节，`BroadcastTxs` 传 `raw_txs` 字节数组。兼容方法用 `apikey` metadata，`SendTx` 的 `transaction` 和 `SendTxs` 的 `transactions` 都传十六进制编码的 RLP 交易列表。批量示例构造两笔连续 nonce 的交易。返回哈希表示网关已收件。
- Public Mempool 的 `NewTxs` 低延迟版 用 `authorization` metadata，发送空请求。兼容 `NewTxs` 用 `apikey` metadata，示例设置 `node_validation=false`。命令行订阅可按 Ctrl+C 退出。

## HTTP 请求参数

以下调用均向对应入口 URL 发送 `POST`，请求头为 `Content-Type: application/json`。将请求体中的 `0x<signed-tx-hex>` 替换为完整已签名交易的 `0x` 十六进制字符串。`id` 由调用方设置，用于匹配响应。

### PrivateRPC

按[凭据与费用](#凭据与费用)设置 `RPC_URL`，保留完整路径和大小写。查询和提交都使用这个地址，无需 `Authorization`。

`eth_sendRawTransaction` 和 `eth_sendRawTransactionSync` 均要求在 `params` 中传入一笔签名交易字符串。前者返回交易哈希，后者等待收据。

```json
{"jsonrpc":"2.0","id":1,"method":"eth_sendRawTransaction","params":["0x<signed-tx-hex>"]}
```

```json
{"jsonrpc":"2.0","id":1,"method":"eth_sendRawTransactionSync","params":["0x<signed-tx-hex>"]}
```

`eth_sendBundle` 的首个参数是对象，必填 `txs` 为签名交易字符串数组。PrivateRPC 可以不附加 Tip 转账。

```json
{"jsonrpc":"2.0","id":1,"method":"eth_sendBundle","params":[{"txs":["0x<signed-tx-hex>"]}]}
```

### Block Builder

使用 `https://bscbuilder.flashblock.trade/` 并发送 `Authorization: Bearer <token>`。

`eth_callBundle` 需 `simulate` 权限。首个参数对象中必填 `txs`，值为非空签名交易字符串数组。`blockNumber` 可省略。示例使用最新父块状态，并省略目标高度。

```json
{"jsonrpc":"2.0","id":1,"method":"eth_callBundle","params":[{"txs":["0x<signed-tx-hex>"]}]}
```

`eth_sendPrivateTransaction` 需 `submit` 权限。首个参数对象中的 `tx` 和 `maxBlockNumber` 均必填。`tx` 为签名交易字符串，`maxBlockNumber` 是允许纳入的最高块高，用 `0x` 十六进制字符串表示。示例用当前块高加 `4`，须在入口允许的范围内。

```json
{"jsonrpc":"2.0","id":1,"method":"eth_sendPrivateTransaction","params":[{"tx":"0x<signed-tx-hex>","maxBlockNumber":"0x2faf084"}]}
```

`eth_sendBundle` 需 `submit` 权限。首个参数是对象，`txs` 为必填的签名交易数组。[示例](#send-bundle)先放业务交易，最后放向 Builder Tip EOA 转账的交易。

```json
{"jsonrpc":"2.0","id":1,"method":"eth_sendBundle","params":[{"txs":["0x<signed-business-tx>","0x<signed-tip-tx>"]}]}
```
