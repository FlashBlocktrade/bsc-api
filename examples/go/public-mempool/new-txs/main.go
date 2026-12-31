// Read one transaction from the low-latency NewTxs stream, then exit.
package main

import (
	"context"
	"crypto/tls"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/ethereum/go-ethereum/core/types"
	"github.com/flashblocktrade/bsc-api/examples/go/pb/native"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials"
	"google.golang.org/grpc/metadata"
)

func main() {
	if len(os.Args) != 1 {
		log.Fatal("run without arguments")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	if err := run(ctx); err != nil {
		log.Fatal(err)
	}
}

func run(ctx context.Context) error {
	apiKey := os.Getenv("FLASH_BLOCK_API_KEY")
	if apiKey == "" {
		return fmt.Errorf("set FLASH_BLOCK_API_KEY")
	}

	transport := credentials.NewTLS(&tls.Config{MinVersion: tls.VersionTLS12})
	conn, err := grpc.NewClient("bscbuilder.flashblock.trade:443", grpc.WithTransportCredentials(transport))
	if err != nil {
		return err
	}
	defer conn.Close()

	ctx = metadata.AppendToOutgoingContext(ctx, "authorization", apiKey)
	stream, err := native.NewGatewayClient(conn).NewTxs(ctx, &native.NewTxsRequest{})
	if err != nil {
		return err
	}
	reply, err := stream.Recv()
	if err != nil {
		return err
	}
	msg := reply.GetTx()
	var tx types.Transaction
	if err := tx.UnmarshalBinary(msg.GetRawTx()); err != nil {
		return err
	}
	fmt.Printf("source time (ns): %d, tx hash: %s, type: %d, nonce: %d\n", msg.GetIngressAtNs(), tx.Hash(), tx.Type(), tx.Nonce())
	return nil
}
