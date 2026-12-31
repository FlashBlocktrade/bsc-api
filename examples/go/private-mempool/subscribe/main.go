// Read the first authorized private transaction hint and save the top-level hash for bidding.
package main

import (
	"context"
	"crypto/tls"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/flashblocktrade/bsc-api/examples/go/pb/searcher"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials"
	"google.golang.org/grpc/metadata"
	"google.golang.org/protobuf/encoding/protojson"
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

	ctx = metadata.AppendToOutgoingContext(ctx, "authorization", "Bearer "+apiKey)
	client := searcher.NewSearcherClient(conn)
	stream, err := client.SubscribeMempool(ctx, &searcher.SubscribeRequest{})
	if err != nil {
		return err
	}
	opportunity, err := stream.Recv()
	if err != nil {
		return err
	}
	data, err := protojson.Marshal(opportunity)
	if err != nil {
		return err
	}
	fmt.Println(string(data))
	return nil
}
