# Contributing

Keep every example independently runnable. Include the environment variables, expected result, cost and error handling in the [English](examples/README.md) and [Chinese](examples/README.zh-CN.md) guides. Write code comments in English.

Keep submission paths behind an explicit mainnet confirmation. Use local mocks and generated wallets for [tests](tests/README.md). Add a successful case and a rejected input for behavior changes.

Edit schemas in [proto/](proto/). Preserve existing field numbers, names, encodings, methods and service names. Reserve removed numbers and names. Run `sh examples/go/pb/generate.sh` with protoc installed and include regenerated bindings with schema changes. Document compatibility changes in [the changelog](CHANGELOG.md).
