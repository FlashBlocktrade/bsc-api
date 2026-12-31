// Running this places a real bid on BSC mainnet. Inclusion may cost the bid amount plus gas.
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/ethereum/go-ethereum/common"
	"github.com/ethereum/go-ethereum/common/hexutil"
	"github.com/ethereum/go-ethereum/rpc"
)

func main() {
	if os.Getenv("BSC_CONFIRM_MAINNET") != "1" {
		log.Fatal("Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet")
	}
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
	// Read {"hash":"0x…","txs":["0x…"]} from stdin. Include only your own signed transaction.
	var input struct {
		Hash string   `json:"hash"`
		Txs  []string `json:"txs"`
	}
	decoder := json.NewDecoder(os.Stdin)
	decoder.DisallowUnknownFields()
	if err := decoder.Decode(&input); err != nil {
		return fmt.Errorf("expected a JSON object with hash and txs")
	}
	digest, err := hexutil.Decode(input.Hash)
	if err != nil || len(digest) != 32 {
		return fmt.Errorf("expected a 0x-prefixed 32-byte opportunity hash")
	}
	if len(input.Txs) != 1 {
		return fmt.Errorf("expected one signed backrun transaction")
	}
	raw, err := hexutil.Decode(input.Txs[0])
	if err != nil || len(raw) == 0 {
		return fmt.Errorf("expected a signed transaction in 0x hex")
	}

	client, err := rpc.DialContext(ctx, "https://bscbuilder.flashblock.trade/")
	if err != nil {
		return err
	}
	defer client.Close()
	client.SetHeader("Authorization", "Bearer "+apiKey)
	var hash common.Hash
	if err := client.CallContext(ctx, &hash, "eth_sendMevBundle", input); err != nil {
		return err
	}
	fmt.Println(hash.Hex())
	return nil
}
