// Running this sends submission, replacement and cancellation requests to BSC mainnet.
// Forwarded transactions may still land and cost gas plus a 0.0002 BNB tip.
package main

import (
	"context"
	"crypto/rand"
	"fmt"
	"log"
	"math/big"
	"os"
	"strings"
	"time"

	"github.com/ethereum/go-ethereum/common"
	"github.com/ethereum/go-ethereum/common/hexutil"
	"github.com/ethereum/go-ethereum/core/types"
	"github.com/ethereum/go-ethereum/crypto"
	"github.com/ethereum/go-ethereum/ethclient"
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
	privateKey := os.Getenv("BSC_PRIVATE_KEY")
	if apiKey == "" || privateKey == "" {
		return fmt.Errorf("set FLASH_BLOCK_API_KEY and BSC_PRIVATE_KEY")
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
		return fmt.Errorf("expected BSC mainnet")
	}
	sender := crypto.PubkeyToAddress(key.PublicKey)
	nonce, err := node.PendingNonceAt(ctx, sender)
	if err != nil {
		return err
	}

	// Raise the gas price of the self-transfer for the replacement. Keep both original nonces.
	signer := types.NewEIP155Signer(chainID)
	sign := func(n uint64, to common.Address, value, price int64) (hexutil.Bytes, error) {
		tx, err := types.SignNewTx(key, signer, &types.LegacyTx{
			Nonce: n, To: &to, Value: big.NewInt(value), Gas: 21_000, GasPrice: big.NewInt(price),
		})
		if err != nil {
			return nil, err
		}
		return tx.MarshalBinary()
	}
	first, err := sign(nonce, sender, 0, 100_000_000)
	if err != nil {
		return err
	}
	replacement, err := sign(nonce, sender, 0, 200_000_000)
	if err != nil {
		return err
	}
	recipient := common.HexToAddress("0x57680905680223b2ed4b991fa668acdaa386f55f")
	tip, err := sign(nonce+1, recipient, 200_000_000_000_000, 100_000_000)
	if err != nil {
		return err
	}

	head, err := node.BlockNumber(ctx)
	if err != nil {
		return err
	}
	builder, err := rpc.DialOptions(ctx, "https://bscbuilder.flashblock.trade/",
		rpc.WithHeader("Authorization", "Bearer "+apiKey))
	if err != nil {
		return err
	}
	defer builder.Close()
	uuid := uuidV4()
	fmt.Println("replacementUuid", uuid)

	// Reuse the UUID and API key. Send the full list to replace a bundle or an empty array to cancel it.
	for i, txs := range [][]hexutil.Bytes{{first, tip}, {replacement, tip}, {}} {
		bundle := map[string]any{"replacementUuid": uuid, "replacementNonce": i + 1, "txs": txs}
		expected := "cancellationAccepted"
		if len(txs) > 0 {
			bundle["blockNumber"] = hexutil.Uint64(head + 20)
			expected = "accepted"
		}
		var result map[string]any
		if err := builder.CallContext(ctx, &result, "eth_sendBundle", bundle); err != nil {
			return err
		}
		if result["status"] != expected {
			return fmt.Errorf("expected %s", expected)
		}
		fmt.Println(i+1, result)
	}
	return nil
}

func uuidV4() string {
	var id [16]byte
	rand.Read(id[:])
	id[6] = id[6]&0x0f | 0x40
	id[8] = id[8]&0x3f | 0x80
	return fmt.Sprintf("%x-%x-%x-%x-%x", id[:4], id[4:6], id[6:8], id[8:10], id[10:])
}
