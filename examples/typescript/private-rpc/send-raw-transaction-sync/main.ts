// Submit to BSC mainnet. Even a 0 BNB self-transfer costs gas on inclusion.
import { JsonRpcProvider, Wallet } from "ethers";

if (process.env.BSC_CONFIRM_MAINNET !== "1") {
  throw new Error("Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet");
}

const url = process.env.RPC_URL?.trim();
if (!url) throw new Error("Set RPC_URL");
const key = process.env.BSC_PRIVATE_KEY;
if (!key) throw new Error("Set BSC_PRIVATE_KEY");
let wallet: Wallet;
try {
  wallet = new Wallet(key);
} catch {
  throw new Error("Invalid BSC_PRIVATE_KEY");
}

const rpc = new JsonRpcProvider(url);
if ((await rpc.getNetwork()).chainId !== 56n) throw new Error("Expected BSC mainnet");
const nonce = await rpc.getTransactionCount(wallet.address, "pending");
const transfer = {
  chainId: 56, type: 0, gasLimit: 21_000, gasPrice: 100_000_000n,
  to: wallet.address, value: 0n, nonce,
};
const raw = await wallet.signTransaction(transfer);

console.log(await rpc.send("eth_sendRawTransactionSync", [raw]));
