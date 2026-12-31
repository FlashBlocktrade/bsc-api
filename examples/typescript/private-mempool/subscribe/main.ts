import { existsSync } from "node:fs";
import { join } from "node:path";
import * as grpc from "@grpc/grpc-js";
import { loadSync } from "@grpc/proto-loader";

const apiKey = process.env.FLASH_BLOCK_API_KEY;
if (!apiKey) throw new Error("Set FLASH_BLOCK_API_KEY");

// For a standalone copy, place searcher.proto next to main.ts.
const file = "searcher.proto";
const local = join(import.meta.dirname, file);
const proto = loadSync(existsSync(local) ? local : join(import.meta.dirname, "../../../../proto", file), {
  longs: String,
});
const service = "fbl.bsc.searcher.v1.Searcher";
const Searcher = grpc.makeGenericClientConstructor(proto[service] as grpc.ServiceDefinition, service);
const client = new Searcher("bscbuilder.flashblock.trade:443", grpc.credentials.createSsl());
const metadata = new grpc.Metadata();
metadata.set("authorization", "Bearer " + apiKey);

const stream = client.SubscribeMempool({}, metadata, { deadline: Date.now() + 30_000 });
try {
  for await (const event of stream) {
    console.log(JSON.stringify(event));
    break;
  }
} finally {
  stream.cancel();
  client.close();
}
