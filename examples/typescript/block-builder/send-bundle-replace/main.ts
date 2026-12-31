// Running this sends submission, replacement and cancellation requests to BSC mainnet.
// Forwarded transactions may still land and cost gas plus a 0.0002 BNB tip.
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

// Raise the gas price of the self-transfer for the replacement. Keep both original nonces.
const first = await wallet.signTransaction(transfer);
const replacement = await wallet.signTransaction({ ...transfer, gasPrice: 200_000_000n });
const tip = await wallet.signTransaction({
  ...transfer, nonce: nonce + 1,
  to: "0x57680905680223b2ed4b991fa668acdaa386f55f",
  value: 200_000_000_000_000n,
});

const blockNumber = "0x" + ((await rpc.getBlockNumber()) + 20).toString(16);
const replacementUuid = crypto.randomUUID();
console.log("replacementUuid", replacementUuid);

// Reuse the UUID and API key. Send the full list to replace a bundle or an empty array to cancel it.
for (const bundle of [
  { replacementUuid, replacementNonce: 1, blockNumber, txs: [first, tip] },
  { replacementUuid, replacementNonce: 2, blockNumber, txs: [replacement, tip] },
  { replacementUuid, replacementNonce: 3, txs: [] },
]) {
  const response = await fetch("https://bscbuilder.flashblock.trade/", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: "Bearer " + apiKey },
    body: JSON.stringify({
      jsonrpc: "2.0", id: bundle.replacementNonce, method: "eth_sendBundle", params: [bundle],
    }),
    signal: AbortSignal.timeout(15_000),
    redirect: "error",
  });
  if (!response.ok) throw new Error("HTTP " + response.status);
  const body = await response.json() as { result?: { status: string }; error?: { message: string } };
  if (body.error) throw new Error(body.error.message);
  const expected = bundle.txs.length ? "accepted" : "cancellationAccepted";
  if (body.result?.status !== expected) throw new Error("Expected " + expected);
  console.log(bundle.replacementNonce, body.result);
}
