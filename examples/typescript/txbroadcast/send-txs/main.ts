// Broadcast two transactions on BSC mainnet. Even 0 BNB self-transfers cost gas on inclusion.
import { existsSync } from "node:fs";
import { join } from "node:path";
import * as grpc from "@grpc/grpc-js";
import { loadSync } from "@grpc/proto-loader";
import { decodeRlp, encodeRlp, JsonRpcProvider, Wallet } from "ethers";

if (process.env.BSC_CONFIRM_MAINNET !== "1") {
  throw new Error("Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet");
}

const apiKey = process.env.FLASH_BLOCK_API_KEY;
if (!apiKey) throw new Error("Set FLASH_BLOCK_API_KEY");
const key = process.env.BSC_PRIVATE_KEY;
if (!key) throw new Error("Set BSC_PRIVATE_KEY");
let wallet: Wallet;
try {
  wallet = new Wallet(key);
} catch {
  throw new Error("Invalid BSC_PRIVATE_KEY");
}

const rpc = new JsonRpcProvider("https://bsc.flashblock.trade/");
if ((await rpc.getNetwork()).chainId !== 56n) throw new Error("Expected BSC mainnet");
const nonce = await rpc.getTransactionCount(wallet.address, "pending");
const transfer = {
  chainId: 56, type: 0, gasLimit: 21_000, gasPrice: 100_000_000n,
  to: wallet.address, value: 0n, nonce,
};
const raw = await wallet.signTransaction(transfer);
const second = await wallet.signTransaction({ ...transfer, nonce: nonce + 1 });

// Encode a list even for one transaction. Typed envelopes are byte strings.
const toRlpItem = (tx: string) => (parseInt(tx.slice(2, 4), 16) >= 0xc0 ? decodeRlp(tx) : tx);
const payload = encodeRlp([toRlpItem(raw), toRlpItem(second)]).slice(2);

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
client.SendTxs(
  { transactions: payload },
  metadata,
  { deadline: Date.now() + 15_000 },
  (error: grpc.ServiceError | null, reply: { txHashs: string[] }) => {
    client.close();
    if (error) {
      console.error(error.message);
      process.exitCode = 1;
      return;
    }
    for (const hash of reply.txHashs) console.log(hash);
  },
);
