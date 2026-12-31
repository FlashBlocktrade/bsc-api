// Running this submits to BSC mainnet. Send 0 BNB to yourself, then 0.0002 BNB to the Builder Tip EOA.
// The tip is a bid and does not guarantee inclusion. Both transactions also cost gas on inclusion.
package main

import (
	"context"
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

const (
	rpcURL     = "https://bsc.flashblock.trade/"
	builderURL = "https://bscbuilder.flashblock.trade/"
	tipEOA     = "0x57680905680223b2ed4b991fa668acdaa386f55f"
	chainID    = 56
	gasPrice   = 100_000_000         // 0.1 gwei
	tipWei     = 200_000_000_000_000 // The suggested tip for this example is 0.0002 BNB
)

func main() {
	if os.Getenv("BSC_CONFIRM_MAINNET") != "1" {
		log.Fatal("Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet")
	}
	if len(os.Args) != 1 {
		log.Fatal("run without arguments to submit a real BSC mainnet bundle")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	if err := sendBundle(ctx); err != nil {
		log.Fatal(err)
	}
}

func sendBundle(ctx context.Context) error {
	apiKey := os.Getenv("FLASH_BLOCK_API_KEY")
	privateKey := os.Getenv("BSC_PRIVATE_KEY")
	if apiKey == "" || privateKey == "" {
		return fmt.Errorf("set FLASH_BLOCK_API_KEY and BSC_PRIVATE_KEY")
	}

	// Read the signing account’s next nonce from BSC mainnet.
	key, err := crypto.HexToECDSA(strings.TrimPrefix(privateKey, "0x"))
	if err != nil {
		return fmt.Errorf("invalid BSC_PRIVATE_KEY")
	}
	sender := crypto.PubkeyToAddress(key.PublicKey)
	node, err := ethclient.DialContext(ctx, rpcURL)
	if err != nil {
		return err
	}
	defer node.Close()
	chain, err := node.ChainID(ctx)
	if err != nil {
		return err
	}
	if chain.Cmp(big.NewInt(chainID)) != 0 {
		return fmt.Errorf("expected BSC mainnet")
	}
	nonce, err := node.PendingNonceAt(ctx, sender)
	if err != nil {
		return err
	}

	// Sign both transactions locally. Send 0 BNB to yourself, then pay the builder tip.
	tip := common.HexToAddress(tipEOA)
	price := big.NewInt(gasPrice)
	txs := []*types.LegacyTx{
		{Nonce: nonce, To: &sender, Value: big.NewInt(0), Gas: 21_000, GasPrice: price},
		{Nonce: nonce + 1, To: &tip, Value: big.NewInt(tipWei), Gas: 21_000, GasPrice: price},
	}
	signer := types.NewEIP155Signer(big.NewInt(chainID))
	raw := make([]hexutil.Bytes, len(txs))
	for i, tx := range txs {
		signed, err := types.SignNewTx(key, signer, tx)
		if err != nil {
			return err
		}
		raw[i], err = signed.MarshalBinary()
		if err != nil {
			return err
		}
	}

	// Target only the fourth block after the current head. Its timestamp must not exceed the current time plus 30 seconds.
	head, err := node.BlockNumber(ctx)
	if err != nil {
		return err
	}
	builder, err := rpc.DialOptions(ctx, builderURL, rpc.WithHeader("Authorization", "Bearer "+apiKey))
	if err != nil {
		return err
	}
	defer builder.Close()
	var hash common.Hash
	if err := builder.CallContext(ctx, &hash, "eth_sendBundle", map[string]any{
		"txs":          raw,
		"blockNumber":  hexutil.Uint64(head + 4),
		"maxTimestamp": time.Now().Unix() + 30,
	}); err != nil {
		return err
	}
	fmt.Println("Bundle hash:", hash.Hex())
	return nil
}
