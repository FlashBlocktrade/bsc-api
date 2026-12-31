import { existsSync } from "node:fs";
import { join } from "node:path";
import * as grpc from "@grpc/grpc-js";
import { loadSync } from "@grpc/proto-loader";
import { hexlify, Transaction } from "ethers";

const apiKey = process.env.FLASH_BLOCK_API_KEY;
if (!apiKey) throw new Error("Set FLASH_BLOCK_API_KEY");

// For a standalone copy, place fbl_v2.proto next to main.ts.
const file = "fbl_v2.proto";
const local = join(import.meta.dirname, file);
const proto = loadSync(existsSync(local) ? local : join(import.meta.dirname, "../../../../proto", file), {
  longs: String,
});
const service = "fbl.bsc.v2.Gateway";
const Gateway = grpc.makeGenericClientConstructor(proto[service] as grpc.ServiceDefinition, service);
const client = new Gateway("bscbuilder.flashblock.trade:443", grpc.credentials.createSsl());
const metadata = new grpc.Metadata();
metadata.set("authorization", apiKey);

const stream = client.NewTxs({}, metadata, { deadline: Date.now() + 30_000 });
try {
  for await (const event of stream) {
    const tx = Transaction.from(hexlify(event.tx.rawTx));
    console.log({ hash: tx.hash, type: tx.type, nonce: tx.nonce });
    break;
  }
} finally {
  stream.cancel();
  client.close();
}
