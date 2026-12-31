// Place a real bid on BSC mainnet. Inclusion may cost the bid amount plus gas.
import { existsSync } from "node:fs";
import { join } from "node:path";
import * as grpc from "@grpc/grpc-js";
import { loadSync } from "@grpc/proto-loader";

if (process.env.BSC_CONFIRM_MAINNET !== "1") {
  throw new Error("Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet");
}

const apiKey = process.env.FLASH_BLOCK_API_KEY;
if (!apiKey) throw new Error("Set FLASH_BLOCK_API_KEY");
// Read the opportunity hash and one signed backrun transaction from stdin.
const { hash, txs } = JSON.parse(await Bun.stdin.text());
if (
  typeof hash !== "string" || !/^0x[0-9a-f]{64}$/i.test(hash) ||
  !Array.isArray(txs) || txs.length !== 1 ||
  typeof txs[0] !== "string" || !/^0x([0-9a-f]{2})+$/i.test(txs[0])
) {
  throw new Error('Expected {"hash":"0x…","txs":["0x…"]}');
}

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
client.SendMevBundle(
  { hash, txs },
  metadata,
  { deadline: Date.now() + 15_000 },
  (error: grpc.ServiceError | null, reply: { result: string }) => {
    client.close();
    if (error) {
      console.error(error.message);
      process.exitCode = 1;
      return;
    }
    console.log(reply.result);
  },
);
