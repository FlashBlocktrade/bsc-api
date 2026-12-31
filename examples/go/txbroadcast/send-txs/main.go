// Running this broadcasts two 0 BNB self-transfers on BSC mainnet. Inclusion costs gas.
package main

import (
	"context"
	"crypto/tls"
	"encoding/hex"
	"fmt"
	"log"
	"math/big"
	"os"
	"strings"
	"time"

	"github.com/ethereum/go-ethereum/core/types"
	"github.com/ethereum/go-ethereum/crypto"
	"github.com/ethereum/go-ethereum/ethclient"
	"github.com/ethereum/go-ethereum/rlp"
	"github.com/flashblocktrade/bsc-api/examples/go/pb/compatible"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials"
	"google.golang.org/grpc/metadata"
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

	privateKey := os.Getenv("BSC_PRIVATE_KEY")
	if privateKey == "" {
		return fmt.Errorf("set BSC_PRIVATE_KEY")
	}
	key, err := crypto.HexToECDSA(strings.TrimPrefix(privateKey, "0x"))
	if err != nil {
		return fmt.Errorf("invalid BSC_PRIVATE_KEY")
	}

	node, err := ethclient.DialContext(ctx, "https://bsc.flashblock.trade/")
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

	// Broadcast two self-transfers in a batch using consecutive nonces.
	signer := types.NewEIP155Signer(chainID)
	txs := make([]*types.Transaction, 2)
	for i := range txs {
		txs[i], err = types.SignNewTx(key, signer, &types.LegacyTx{
			Nonce: nonce + uint64(i), To: &sender, Value: new(big.Int), Gas: 21_000, GasPrice: price,
		})
		if err != nil {
			return err
		}
	}

	// The compatibility protocol expects one hex string for the entire RLP list, even for one transaction.
	encoded, err := rlp.EncodeToBytes(txs)
	if err != nil {
		return err
	}

	transport := credentials.NewTLS(&tls.Config{MinVersion: tls.VersionTLS12})
	conn, err := grpc.NewClient("bscbuilder.flashblock.trade:443", grpc.WithTransportCredentials(transport))
	if err != nil {
		return err
	}
	defer conn.Close()

	ctx = metadata.AppendToOutgoingContext(ctx, "apikey", apiKey)
	client := compatible.NewGatewayClient(conn)
	reply, err := client.SendTxs(ctx, &compatible.SendTxsRequest{Transactions: hex.EncodeToString(encoded)})
	if err != nil {
		return err
	}
	// A returned hash only confirms that the gateway received the request.
	for _, hash := range reply.GetTxHashs() {
		fmt.Println(hash)
	}
	return nil
}
