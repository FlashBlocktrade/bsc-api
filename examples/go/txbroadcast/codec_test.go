// Run offline from the repository root without a key or network access.
//
//	go -C examples/go test ./txbroadcast -run '^TestTxBroadcastCodec$' -bench '^BenchmarkTxBroadcast$' -benchmem -cpu=1 -count=5
//
// ns/op measures each stage per message. wire-B/op counts uncompressed
// Protobuf bytes. B/op counts heap allocations. This measures local codecs only.
package txbroadcast_test

import (
	"bytes"
	"encoding/hex"
	"slices"
	"testing"

	"github.com/ethereum/go-ethereum/common/hexutil"
	"github.com/ethereum/go-ethereum/core/types"
	"github.com/ethereum/go-ethereum/crypto"
	"github.com/ethereum/go-ethereum/rlp"
	v1 "github.com/flashblocktrade/bsc-api/examples/go/pb/compatible"
	v2 "github.com/flashblocktrade/bsc-api/examples/go/pb/native"
	"google.golang.org/protobuf/encoding/protowire"
	"google.golang.org/protobuf/proto"
)

type sample struct {
	name        string
	compatible  bool
	txs, hashes [][]byte
}

// Fixed offline batch in type order 2, legacy, 4, 1, 2 including duplicates.
func samples() []sample {
	legacy := must(hex.DecodeString("f86507843b9aca00830186a094111111111111111111111111111111111111111180808194a0f07bf8bcf67c3b331281" +
		"6feb413aee7f9587ab011436ef66668e63d4079f54c2a02c47887bba4e11098fd9f51bde968b78ad8d040ad8259cc26a" +
		"d80c6df682fcfa"))
	type1 := must(hex.DecodeString("01f8663807843b9aca00830186a09411111111111111111111111111111111111111118080c080a03ada9ac52027e113" +
		"25c1e938c93615f60f48af59f07baea8f3c7530288a89544a034b7378e4e7bc06be934094daf01121ac01b1d01448ac1" +
		"4bce67890975eb9b96"))
	type2 := must(hex.DecodeString("02f867380701843b9aca00830186a09411111111111111111111111111111111111111118080c080a0b26eb6c4c016e4" +
		"ec600235def44925718af4ee29f9b990759831b86e18a33b6da0420e583bbe53544c22abbfb2368e3aa9f5fe7143c842" +
		"741ec85082a61d771a4c"))
	type4 := must(hex.DecodeString("04f8c5380701843b9aca00830186a09411111111111111111111111111111111111111118080c0f85cf85a3894111111" +
		"11111111111111111111111111111111110880a0c8b0cf0febcce96e1542811fc59461f277d05af43544b596285435fa" +
		"c3276985a02f50dd6fb035054b2db6dd1b67222bc2267f5666caac81e6362dc22eef7833e901a0a836765f3a0fe5903a" +
		"91b3d57b81fd05184b9d114c535164ceec4e156ed45b26a07ee4065daeaef3c1875fddd0e03ba6a897f55904e8150ed9" +
		"37a02b7502a9f9de"))
	single := [][]byte{legacy}
	batch := [][]byte{type2, legacy, type4, type1, type2}
	cases := []sample{
		{name: "Single/v1", compatible: true, txs: single},
		{name: "Single/v2", txs: single},
		{name: "Batch5/v1", compatible: true, txs: batch},
		{name: "Batch5/v2", txs: batch},
	}
	for i, c := range cases {
		for _, raw := range c.txs {
			cases[i].hashes = append(cases[i].hashes, crypto.Keccak256(raw))
		}
	}
	return cases
}

// Abort the benchmark on any codec error.
func must[T any](value T, err error) T {
	if err != nil {
		panic(err)
	}
	return value
}

func unmarshal[T proto.Message](wire []byte, m T) T {
	if err := proto.Unmarshal(wire, m); err != nil {
		panic(err)
	}
	return m
}

// Legacy transactions are lists. Typed envelopes need a string prefix.
func pack(txs [][]byte) string {
	buf := rlp.NewEncoderBuffer(nil)
	defer buf.Flush()
	list := buf.List()
	for _, raw := range txs {
		if raw[0] >= 0xc0 {
			must(buf.Write(raw))
		} else {
			buf.WriteBytes(raw)
		}
	}
	buf.ListEnd(list)
	return hex.EncodeToString(buf.ToBytes())
}

func unpack(encoded string) [][]byte {
	data, tail, err := rlp.SplitList(must(hex.DecodeString(encoded)))
	if err != nil {
		panic(err)
	}
	if len(tail) != 0 {
		panic("trailing bytes after RLP list")
	}
	var txs [][]byte
	for len(data) > 0 {
		kind, raw, rest, err := rlp.Split(data)
		if err != nil {
			panic(err)
		}
		if kind == rlp.List {
			raw = data[:len(data)-len(rest)]
		}
		txs = append(txs, raw)
		data = rest
	}
	return txs
}

func (s sample) encodeRequest() []byte {
	if s.compatible {
		list := pack(s.txs)
		if len(s.txs) == 1 {
			return must(proto.Marshal(&v1.SendTxRequest{Transaction: list}))
		}
		return must(proto.Marshal(&v1.SendTxsRequest{Transactions: list}))
	}
	if len(s.txs) == 1 {
		return must(proto.Marshal(&v2.BroadcastTxRequest{RawTx: s.txs[0]}))
	}
	return must(proto.Marshal(&v2.BroadcastTxsRequest{RawTxs: s.txs}))
}

func (s sample) decodeRequest(wire []byte) [][]byte {
	if s.compatible {
		if len(s.txs) == 1 {
			return unpack(unmarshal(wire, &v1.SendTxRequest{}).Transaction)
		}
		return unpack(unmarshal(wire, &v1.SendTxsRequest{}).Transactions)
	}
	if len(s.txs) == 1 {
		return [][]byte{unmarshal(wire, &v2.BroadcastTxRequest{}).RawTx}
	}
	return unmarshal(wire, &v2.BroadcastTxsRequest{}).RawTxs
}

func (s sample) encodeResponse() []byte {
	if s.compatible {
		if len(s.txs) == 1 {
			return must(proto.Marshal(&v1.SendTxReply{TxHash: hexutil.Encode(s.hashes[0])}))
		}
		hashes := make([]string, len(s.hashes))
		for i, h := range s.hashes {
			hashes[i] = hexutil.Encode(h)
		}
		return must(proto.Marshal(&v1.SendTxsReply{TxHashs: hashes}))
	}
	if len(s.txs) == 1 {
		return must(proto.Marshal(&v2.BroadcastTxResponse{TxHash: s.hashes[0]}))
	}
	return must(proto.Marshal(&v2.BroadcastTxsResponse{TxHashes: s.hashes}))
}

func (s sample) decodeResponse(wire []byte) [][]byte {
	if s.compatible {
		if len(s.txs) == 1 {
			reply := unmarshal(wire, &v1.SendTxReply{})
			return [][]byte{must(hexutil.Decode(reply.TxHash))}
		}
		reply := unmarshal(wire, &v1.SendTxsReply{})
		hashes := make([][]byte, len(reply.TxHashs))
		for i, h := range reply.TxHashs {
			hashes[i] = must(hexutil.Decode(h))
		}
		return hashes
	}
	if len(s.txs) == 1 {
		return [][]byte{unmarshal(wire, &v2.BroadcastTxResponse{}).TxHash}
	}
	return unmarshal(wire, &v2.BroadcastTxsResponse{}).TxHashes
}

// Compute field 1 independently to catch symmetric codec bugs.
func wireBytes(values [][]byte) []byte {
	var wire []byte
	for _, v := range values {
		wire = protowire.AppendTag(wire, 1, protowire.BytesType)
		wire = protowire.AppendBytes(wire, v)
	}
	return wire
}

func TestTxBroadcastCodec(t *testing.T) {
	for _, s := range samples() {
		t.Run(s.name, func(t *testing.T) {
			txs, hashes := s.txs, s.hashes
			if s.compatible {
				signed := make([]*types.Transaction, len(txs))
				hashes = make([][]byte, len(txs))
				for i, raw := range txs {
					signed[i] = new(types.Transaction)
					if err := signed[i].UnmarshalBinary(raw); err != nil {
						t.Fatal(err)
					}
					hashes[i] = []byte(signed[i].Hash().Hex())
				}
				txs = [][]byte{[]byte(hex.EncodeToString(must(rlp.EncodeToBytes(signed))))}
			}
			request, response := s.encodeRequest(), s.encodeResponse()
			if !bytes.Equal(request, wireBytes(txs)) {
				t.Fatal("unexpected request payload")
			}
			if !bytes.Equal(response, wireBytes(hashes)) {
				t.Fatal("unexpected response payload")
			}
			if !slices.EqualFunc(s.decodeRequest(request), s.txs, bytes.Equal) {
				t.Fatal("signed transactions changed")
			}
			if !slices.EqualFunc(s.decodeResponse(response), s.hashes, bytes.Equal) {
				t.Fatal("transaction hashes changed")
			}
		})
	}
}

// Measure each stage in isolation, excluding transport and signature checks.
// DecodeResponse normalizes hashes to bytes. Skip for v1 hex consumers.
func BenchmarkTxBroadcast(b *testing.B) {
	for _, s := range samples() {
		request, response := s.encodeRequest(), s.encodeResponse()
		for _, stage := range []struct {
			name string
			size int
			run  func()
		}{
			{"EncodeRequest", len(request), func() { s.encodeRequest() }},
			{"DecodeRequest", len(request), func() { s.decodeRequest(request) }},
			{"EncodeResponse", len(response), func() { s.encodeResponse() }},
			{"DecodeResponse", len(response), func() { s.decodeResponse(response) }},
		} {
			b.Run(s.name+"/"+stage.name, func(b *testing.B) {
				b.ReportAllocs()
				for b.Loop() {
					stage.run()
				}
				b.ReportMetric(float64(stage.size), "wire-B/op")
			})
		}
	}
}
