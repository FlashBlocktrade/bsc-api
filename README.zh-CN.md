# FlashBlock BSC API

[English](README.md) · [服务文档](https://doc.flashblock.trade/zh/) · [控制台与 API Key](https://flashblock.trade/dash/?lang=zh) · [技术支持](https://t.me/FlashBlock_Official)

[示例索引](examples/README.zh-CN.md)列出了 BNB Smart Chain 各接口的权限、源码和运行命令。也可以从 [proto/](proto/) 生成自己的 gRPC 客户端。

**示例语言**  [Go](examples/go/) · [TypeScript](examples/typescript/) · [Python](examples/python/) · [Rust](examples/rust/) · Bash ([curl](examples/curl/) / [grpcurl](examples/grpcurl/))

## 读取第一笔待处理交易

在[控制台](https://flashblock.trade/dash/?lang=zh)获取已开通 Public Mempool 的 API Key，将密钥原文设置为本地环境变量 `FLASH_BLOCK_API_KEY`。安装 Git 和 [uv](https://docs.astral.sh/uv/) 后执行以下命令，首次运行会安装 Python 依赖。

```sh
git clone https://github.com/flashblocktrade/bsc-api.git
cd bsc-api
uv run --locked --project examples/python examples/python/public-mempool/new-txs/main.py
```

程序通过 gRPC 订阅 `NewTxs` 低延迟版，输出第一笔待处理交易的哈希后退出。只读订阅无需签名钱包。

## 按业务选择示例

| 服务 | 常用操作 | 协议 | 示例语言 |
|---|---|---|---|
| Public Mempool（[文档](https://doc.flashblock.trade/zh/bsc/public-mempool/)） | [NewTxs 低延迟版](examples/python/public-mempool/new-txs/main.py)、[NewTxs 兼容版](examples/python/public-mempool/new-txs-compatible/main.py) | gRPC | [Go](examples/go/public-mempool/) · [TypeScript](examples/typescript/public-mempool/) · [Python](examples/python/public-mempool/) · [Rust](examples/rust/public-mempool/) · [Bash](examples/grpcurl/public-mempool/) |
| Private Mempool（[文档](https://doc.flashblock.trade/zh/bsc/private-mempool/)） | [订阅机会](examples/python/private-mempool/subscribe-sse/main.py) | SSE、gRPC | [Go](examples/go/private-mempool/) · [TypeScript](examples/typescript/private-mempool/) · [Python](examples/python/private-mempool/) · [Rust](examples/rust/private-mempool/) · Bash ([curl](examples/curl/private-mempool/) / [grpcurl](examples/grpcurl/private-mempool/)) |
| Searcher（[文档](https://doc.flashblock.trade/zh/bsc/private-mempool/bid/)） | [回传](examples/go/private-mempool/send-mev-bundle/main.go) | JSON-RPC、gRPC | [Go](examples/go/private-mempool/send-mev-bundle/main.go) · [TypeScript](examples/typescript/private-mempool/send-mev-bundle/main.ts) · [Python](examples/python/private-mempool/send-mev-bundle/main.py) · [Rust](examples/rust/private-mempool/send-mev-bundle/main.rs) · Bash ([curl](examples/curl/private-mempool/send-mev-bundle-http/main.sh) / [grpcurl](examples/grpcurl/private-mempool/send-mev-bundle/main.sh)) |
| Private RPC（[文档](https://doc.flashblock.trade/zh/bsc/private-rpc/apps-integrate-rpc/#send-transaction)） | [发送交易并等待收据](examples/typescript/private-rpc/send-raw-transaction-sync/main.ts) | JSON-RPC | [Go](examples/go/private-rpc/) · [TypeScript](examples/typescript/private-rpc/) · [Python](examples/python/private-rpc/) · [Rust](examples/rust/private-rpc/) · [Bash](examples/curl/private-rpc/) |
| Block Builder（[文档](https://doc.flashblock.trade/zh/bsc/block-builder/)） | [提交](examples/go/block-builder/send-bundle/main.go)、[替换与取消](examples/rust/block-builder/send-bundle-replace/main.rs)、[模拟](examples/python/block-builder/call-bundle/main.py) | JSON-RPC | [Go](examples/go/block-builder/) · [TypeScript](examples/typescript/block-builder/) · [Python](examples/python/block-builder/) · [Rust](examples/rust/block-builder/) · [Bash](examples/curl/block-builder/) |
| TxBroadcast（[文档](https://doc.flashblock.trade/zh/bsc/txbroadcast/)） | [单笔](examples/go/txbroadcast/broadcast-tx/main.go)、[批量广播](examples/go/txbroadcast/broadcast-txs/main.go) | gRPC | [Go](examples/go/txbroadcast/) · [TypeScript](examples/typescript/txbroadcast/) · [Python](examples/python/txbroadcast/) · [Rust](examples/rust/txbroadcast/) · [Bash](examples/grpcurl/txbroadcast/) |

无论策略使用公共池、私有池还是第三方数据，都可以回传一笔已签名的 Backrun 交易，无需先订阅。目标为私有机会时，`hash` 填写 `Bundle.hash`。目标为待上链的公开交易时，填写该交易的哈希。

**主网提交会产生真实费用。** 核对收款地址和金额后，仅为当前提交命令设置 `BSC_CONFIRM_MAINNET=1`。零金额自转也会消耗 Gas。Block Builder 交易包入块后会支付 0.0002 BNB 小费，原子交易示例还会授权并兑换代币。请使用小额专用账户，切勿分享私钥、签名交易和专属 RPC 地址。

[鉴权](docs/authentication.md) · [接入地址](docs/endpoints.md) · [错误和收据](docs/errors.md) · [兼容迁移](docs/migration.md) · [组合示例](examples/recipes/README.md)

[本地验证](tests/README.md)使用临时凭据和模拟服务。参阅[贡献指南](CONTRIBUTING.md)、[安全说明](SECURITY.md)、[更新记录](CHANGELOG.md)及[MIT 许可证](LICENSE)。
