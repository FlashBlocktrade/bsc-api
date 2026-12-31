// Running this submits a 0 BNB self-transfer to BSC mainnet. Inclusion costs gas.
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"math/big"
	"os"
	"strings"
	"time"

	"github.com/ethereum/go-ethereum/common/hexutil"
	"github.com/ethereum/go-ethereum/core/types"
	"github.com/ethereum/go-ethereum/crypto"
	"github.com/ethereum/go-ethereum/ethclient"
)

func main() {
	if os.Getenv("BSC_CONFIRM_MAINNET") != "1" {
		log.Fatal("Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet")
	}
	if len(os.Args) != 1 {
		log.Fatal("run without arguments")
	}
	ctx, cancel := context.WithTimeout(context.Background(), time.Minute)
	defer cancel()
	if err := run(ctx); err != nil {
		log.Fatal(err)
	}
}

func run(ctx context.Context) error {
	url := strings.TrimSpace(os.Getenv("RPC_URL"))
	if url == "" {
		return fmt.Errorf("set RPC_URL")
	}
	privateKey := os.Getenv("BSC_PRIVATE_KEY")
	if privateKey == "" {
		return fmt.Errorf("set BSC_PRIVATE_KEY")
	}
	key, err := crypto.HexToECDSA(strings.TrimPrefix(privateKey, "0x"))
	if err != nil {
		return fmt.Errorf("invalid BSC_PRIVATE_KEY")
	}

	node, err := ethclient.DialContext(ctx, url)
	if err != nil {
		return err
	}
	defer node.Close()
	chainID, err := node.ChainID(ctx)
	if err != nil {
		return err
	}
	if chainID.Cmp(big.NewInt(56)) != 0 {
		return fmt.Errorf("expected BSC mainnet, got chain ID %s", chainID)
	}
	sender := crypto.PubkeyToAddress(key.PublicKey)
	nonce, err := node.PendingNonceAt(ctx, sender)
	if err != nil {
		return err
	}
	price := big.NewInt(100_000_000) // 0.1 gwei

	// Sign a 0 BNB self-transfer locally.
	signer := types.NewEIP155Signer(chainID)
	tx, err := types.SignNewTx(key, signer, &types.LegacyTx{
		Nonce: nonce, To: &sender, Value: new(big.Int), Gas: 21_000, GasPrice: price,
	})
	if err != nil {
		return err
	}

	raw, err := tx.MarshalBinary()
	if err != nil {
		return err
	}

	var result json.RawMessage
	if err := node.Client().CallContext(ctx, &result, "eth_sendBundle", map[string]any{"txs": []hexutil.Bytes{raw}}); err != nil {
		return err
	}
	fmt.Println(string(result))
	return nil
}
