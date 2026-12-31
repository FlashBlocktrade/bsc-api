// Running this submits to BSC mainnet. Send 0 BNB to yourself, then 0.0002 BNB to the Builder Tip EOA.
// The tip is a bid and does not guarantee inclusion. Both transactions also cost gas on inclusion.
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

const tip = await wallet.signTransaction({
  ...transfer,
  to: "0x57680905680223b2ed4b991fa668acdaa386f55f",
  value: 200_000_000_000_000n, // The suggested tip for this example is 0.0002 BNB
  nonce: nonce + 1,
});

// Target only the fourth block after the current head. Its timestamp must not exceed the current time plus 30 seconds.
const blockNumber = "0x" + ((await rpc.getBlockNumber()) + 4).toString(16);
const maxTimestamp = Math.floor(Date.now() / 1000) + 30;

const response = await fetch("https://bscbuilder.flashblock.trade/", {
  method: "POST",
  headers: { "Content-Type": "application/json", Authorization: "Bearer " + apiKey },
  body: JSON.stringify({
    jsonrpc: "2.0", id: 1, method: "eth_sendBundle",
    params: [{ txs: [raw, tip], blockNumber, maxTimestamp }],
  }),
  signal: AbortSignal.timeout(15_000),
  redirect: "error",
});
if (!response.ok) throw new Error("HTTP " + response.status);
const body = await response.json() as { result?: unknown; error?: { message: string } };
if (body.error) throw new Error(body.error.message);
console.log(body.result);
