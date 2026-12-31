// Submit to BSC mainnet. Even a 0 BNB self-transfer costs gas on inclusion.
import { JsonRpcProvider, Wallet } from "ethers";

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
const maxBlockNumber = "0x" + ((await rpc.getBlockNumber()) + 4).toString(16);

const response = await fetch("https://bscbuilder.flashblock.trade/", {
  method: "POST",
  headers: { "Content-Type": "application/json", Authorization: "Bearer " + apiKey },
  body: JSON.stringify({
    jsonrpc: "2.0", id: 1, method: "eth_sendPrivateTransaction", params: [{ tx: raw, maxBlockNumber }],
  }),
  signal: AbortSignal.timeout(15_000),
  redirect: "error",
});
if (!response.ok) throw new Error("HTTP " + response.status);
const body = await response.json() as { result?: unknown; error?: { message: string } };
if (body.error) throw new Error(body.error.message);
console.log(body.result);
