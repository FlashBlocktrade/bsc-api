package main

import (
	"encoding/json"
	"fmt"
	"io"
	"math/big"
	"net/http"
	"strings"
	"testing"

	"github.com/ethereum/go-ethereum/common"
	"github.com/ethereum/go-ethereum/common/hexutil"
	"github.com/ethereum/go-ethereum/core/types"
	"github.com/ethereum/go-ethereum/crypto"
)

type transport func(*http.Request) (*http.Response, error)

func (f transport) RoundTrip(r *http.Request) (*http.Response, error) { return f(r) }

func TestSendBundle(t *testing.T) {
	key, err := crypto.GenerateKey()
	if err != nil {
		t.Fatal(err)
	}
	sender := crypto.PubkeyToAddress(key.PublicKey)
	privateKey := hexutil.Encode(crypto.FromECDSA(key))

	for _, tc := range []struct {
		name, apiKey, key string
		wantCalls         int
		wantErr           bool
	}{
		{"success", "test", privateKey, 2, false},
		{"no prefix", "test", privateKey[2:], 2, false},
		{"missing API key", "", privateKey, 0, true},
		{"missing private key", "test", "", 0, true},
		{"invalid private key", "test", "invalid", 0, true},
		{"nonce unavailable", "test", privateKey, 1, true},
		{"forbidden", "invalid", privateKey, 2, true},
	} {
		t.Run(tc.name, func(t *testing.T) {
			t.Setenv("FLASH_BLOCK_API_KEY", tc.apiKey)
			t.Setenv("BSC_PRIVATE_KEY", tc.key)
			// Intercept every request, including unexpected RPC methods.
			previous := http.DefaultTransport
			defer func() { http.DefaultTransport = previous }()
			calls := 0
			http.DefaultTransport = transport(func(r *http.Request) (*http.Response, error) {
				calls++
				defer r.Body.Close()
				var req struct {
					ID     int
					Method string
					Params []json.RawMessage
				}
				if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
					t.Fatal(err)
				}
				auth := r.Header.Get("Authorization")
				var result string
				switch calls {
				case 1:
					if r.URL.String() != "https://bsc.flashblock.trade/" || auth != "" ||
						req.Method != "eth_getTransactionCount" || len(req.Params) != 2 ||
						!strings.EqualFold(string(req.Params[0]), fmt.Sprintf("%q", sender.Hex())) ||
						string(req.Params[1]) != `"pending"` {
						t.Fatal("expected pending nonce lookup without builder credentials")
					}
					result = `"result":"0x7"`
					if tc.name == "nonce unavailable" {
						result = `"error":{"code":-32002,"message":"unavailable"}`
					}
				case 2:
					if r.URL.String() != "https://bscbuilder.flashblock.trade/" || auth != "Bearer "+tc.apiKey ||
						req.Method != "eth_sendBundle" || len(req.Params) != 1 {
						t.Fatal("expected an authenticated eth_sendBundle request")
					}
					var bundle struct{ Txs []hexutil.Bytes }
					if err := json.Unmarshal(req.Params[0], &bundle); err != nil || len(bundle.Txs) != 2 {
						t.Fatal("expected two signed transactions")
					}
					hash := checkTransactions(t, bundle.Txs, sender)
					result = fmt.Sprintf(`"result":"%s"`, hash)
					if tc.name == "forbidden" {
						result = `"error":{"code":-32001,"message":"forbidden"}`
					}
				default:
					t.Fatalf("unexpected call %s", req.Method)
				}
				body := fmt.Sprintf(`{"jsonrpc":"2.0","id":%d,%s}`, req.ID, result)
				return &http.Response{StatusCode: 200, Body: io.NopCloser(strings.NewReader(body))}, nil
			})

			err := sendBundle(t.Context())
			if calls != tc.wantCalls || (err != nil) != tc.wantErr {
				t.Fatalf("calls=%d, err=%v", calls, err)
			}
		})
	}
}

func checkTransactions(t *testing.T, raw []hexutil.Bytes, sender common.Address) common.Hash {
	t.Helper()
	var hashes []byte
	for i, data := range raw {
		var tx types.Transaction
		if err := tx.UnmarshalBinary(data); err != nil {
			t.Fatal(err)
		}
		from, err := types.Sender(types.NewEIP155Signer(big.NewInt(56)), &tx)
		if err != nil || !tx.Protected() || from != sender || tx.Nonce() != uint64(7+i) ||
			tx.Gas() != 21_000 || tx.GasPrice().Cmp(big.NewInt(100_000_000)) != 0 {
			t.Fatalf("invalid signature or transaction %d: %v", i, err)
		}
		if i == 0 {
			if tx.To() == nil || *tx.To() != sender || tx.Value().Sign() != 0 {
				t.Fatal("expected zero-value self-transfer")
			}
		} else if tx.To() == nil || *tx.To() != common.HexToAddress("0x57680905680223b2ed4b991fa668acdaa386f55f") ||
			tx.Value().Cmp(big.NewInt(200_000_000_000_000)) != 0 {
			t.Fatal("expected a 0.0002 BNB builder tip")
		}
		hashes = append(hashes, tx.Hash().Bytes()...)
	}
	return crypto.Keccak256Hash(hashes)
}
