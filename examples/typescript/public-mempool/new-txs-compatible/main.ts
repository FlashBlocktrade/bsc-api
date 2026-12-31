import { existsSync } from "node:fs";
import { join } from "node:path";
import * as grpc from "@grpc/grpc-js";
import { loadSync } from "@grpc/proto-loader";
import { decodeRlp, hexlify, Transaction } from "ethers";

const apiKey = process.env.FLASH_BLOCK_API_KEY;
if (!apiKey) throw new Error("Set FLASH_BLOCK_API_KEY");

// For a standalone copy, place fbl_v1.proto next to main.ts.
const file = "fbl_v1.proto";
const local = join(import.meta.dirname, file);
const proto = loadSync(existsSync(local) ? local : join(import.meta.dirname, "../../../../proto", file), {
  longs: String,
});
const service = "blockchain.Gateway";
const Gateway = grpc.makeGenericClientConstructor(proto[service] as grpc.ServiceDefinition, service);
const client = new Gateway("bscbuilder.flashblock.trade:443", grpc.credentials.createSsl());
const metadata = new grpc.Metadata();
metadata.set("apikey", apiKey);

const stream = client.NewTxs({ nodeValidation: false }, metadata, { deadline: Date.now() + 30_000 });
try {
  for await (const event of stream) {
    // Unwrap the v1 RLP string before parsing or hashing a typed transaction.
    const raw: Uint8Array = event.tx.rawTx;
    const canonical = raw.length > 0 && raw[0] < 0xc0 ? (decodeRlp(raw) as string) : hexlify(raw);
    const tx = Transaction.from(canonical);
    console.log({ hash: tx.hash, type: tx.type, nonce: tx.nonce });
    break;
  }
} finally {
  stream.cancel();
  client.close();
}
