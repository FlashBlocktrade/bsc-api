#!/bin/sh
# Regenerate Go clients from proto/. Running the examples needs no protoc.
set -eu
cd "$(dirname "$0")/.."
bin=$(mktemp -d)
trap 'rm -rf "$bin"' EXIT
GOBIN="$bin" go install google.golang.org/protobuf/cmd/protoc-gen-go@v1.36.12
GOBIN="$bin" go install google.golang.org/grpc/cmd/protoc-gen-go-grpc@v1.6.2
export PATH="$bin:$PATH"

module=$(go list -m)
generate() {
    protoc -I ../../proto \
        --go_out=. --go_opt="module=$module" --go_opt="M$1=$module/pb/$2" \
        --go-grpc_out=. --go-grpc_opt="module=$module" --go-grpc_opt="M$1=$module/pb/$2" \
        "$1"
}
generate fbl_v2.proto native
generate fbl_v1.proto compatible
generate searcher.proto searcher
