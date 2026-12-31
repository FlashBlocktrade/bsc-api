// Running this submits to BSC mainnet. Approve PancakeSwap V2 Router to swap 0.0001 WBNB for USDT.
// Inclusion also costs a 0.0002 BNB tip and gas for three transactions.
// Set MIN_USDT_OUT_WEI from a quote using 18 decimal places for USDT.
package main

import (
	"context"
	"fmt"
	"log"
	"math/big"
	"os"
	"strings"
	"time"

	"github.com/ethereum/go-ethereum/accounts/abi"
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
	gasPrice   = 100_000_000 // 0.1 gwei
	tipWei     = 200_000_000_000_000
	methodsABI = `[
        {"type":"function","name":"approve","inputs":[{"type":"address"},{"type":"uint256"}]},
        {"type":"function","name":"swapExactTokensForTokens","inputs":[
            {"type":"uint256"},{"type":"uint256"},{"type":"address[]"},{"type":"address"},{"type":"uint256"}
        ]}
    ]`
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

	rawMin := os.Getenv("MIN_USDT_OUT_WEI")
	if rawMin == "" || strings.IndexFunc(rawMin, func(r rune) bool { return r < '0' || r > '9' }) != -1 {
		return fmt.Errorf("set MIN_USDT_OUT_WEI to a positive uint256")
	}
	minimum, ok := new(big.Int).SetString(rawMin, 10)
	if !ok || minimum.Sign() <= 0 || minimum.BitLen() > 256 {
		return fmt.Errorf("set MIN_USDT_OUT_WEI to a positive uint256")
	}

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

	wbnb := common.HexToAddress("0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c")
	usdt := common.HexToAddress("0x55d398326f99059fF775485246999027B3197955")
	router := common.HexToAddress("0x10ED43C718714eb63d5aA57B78B54704E256024E")
	amountIn := big.NewInt(100_000_000_000_000)
	deadline := big.NewInt(time.Now().Unix() + 120)
	methods, err := abi.JSON(strings.NewReader(methodsABI))
	if err != nil {
		return err
	}
	approve, err := methods.Pack("approve", router, amountIn)
	if err != nil {
		return err
	}
	swap, err := methods.Pack("swapExactTokensForTokens", amountIn, minimum,
		[]common.Address{wbnb, usdt}, sender, deadline)
	if err != nil {
		return err
	}

	tip := common.HexToAddress(tipEOA)
	price := big.NewInt(gasPrice)
	txs := []*types.LegacyTx{
		{Nonce: nonce, To: &wbnb, Data: approve, Gas: 60_000, GasPrice: price},
		{Nonce: nonce + 1, To: &router, Data: swap, Gas: 200_000, GasPrice: price},
		{Nonce: nonce + 2, To: &tip, Value: big.NewInt(tipWei), Gas: 21_000, GasPrice: price},
	}
	signer := types.NewEIP155Signer(chain)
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

	// Pass only txs in one bundle. All three transactions must succeed in order.
	builder, err := rpc.DialOptions(ctx, builderURL, rpc.WithHeader("Authorization", "Bearer "+apiKey))
	if err != nil {
		return err
	}
	defer builder.Close()
	var hash common.Hash
	if err := builder.CallContext(ctx, &hash, "eth_sendBundle", map[string]any{"txs": raw}); err != nil {
		return err
	}
	fmt.Println("Bundle hash:", hash.Hex())
	return nil
}
