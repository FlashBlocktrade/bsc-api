// Running this submits to BSC mainnet. Approve PancakeSwap V2 Router to swap 0.0001 WBNB for USDT.
// Inclusion also costs a 0.0002 BNB tip and gas for three transactions.
// Set MIN_USDT_OUT_WEI from a quote using 18 decimal places for USDT.
import { Interface, JsonRpcProvider, Wallet } from "ethers";

if (process.env.BSC_CONFIRM_MAINNET !== "1") {
  throw new Error("Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet");
}

const apiKey = process.env.FLASH_BLOCK_API_KEY;
if (!apiKey) throw new Error("Set FLASH_BLOCK_API_KEY");
const key = process.env.BSC_PRIVATE_KEY;
if (!key) throw new Error("Set BSC_PRIVATE_KEY");
const minimum = process.env.MIN_USDT_OUT_WEI ?? "";
const amountOutMin = /^[0-9]+$/.test(minimum) ? BigInt(minimum) : 0n;
if (amountOutMin === 0n || amountOutMin >= 2n ** 256n) {
  throw new Error("Set MIN_USDT_OUT_WEI to a positive uint256");
}
let wallet: Wallet;
try {
  wallet = new Wallet(key);
} catch {
  throw new Error("Invalid BSC_PRIVATE_KEY");
}

const rpc = new JsonRpcProvider("https://bsc.flashblock.trade/");
if ((await rpc.getNetwork()).chainId !== 56n) throw new Error("Expected BSC mainnet");
const nonce = await rpc.getTransactionCount(wallet.address, "pending");
const wbnb = "0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c";
const usdt = "0x55d398326f99059fF775485246999027B3197955";
const router = "0x10ED43C718714eb63d5aA57B78B54704E256024E";
const amountIn = 100_000_000_000_000n;
const deadline = Math.floor(Date.now() / 1000) + 120;
const abi = new Interface([
  "function approve(address spender, uint256 amount)",
  "function swapExactTokensForTokens(uint256 amountIn, uint256 amountOutMin, address[] path, address to, uint256 deadline)",
]);

const base = { chainId: 56, type: 0, gasPrice: 100_000_000n };
const approve = await wallet.signTransaction({
  ...base, nonce, to: wbnb, gasLimit: 60_000,
  data: abi.encodeFunctionData("approve", [router, amountIn]),
});
const swap = await wallet.signTransaction({
  ...base, nonce: nonce + 1, to: router, gasLimit: 200_000,
  data: abi.encodeFunctionData("swapExactTokensForTokens", [
    amountIn, amountOutMin, [wbnb, usdt], wallet.address, deadline,
  ]),
});
const tip = await wallet.signTransaction({
  ...base, nonce: nonce + 2, gasLimit: 21_000,
  to: "0x57680905680223b2ed4b991fa668acdaa386f55f",
  value: 200_000_000_000_000n,
});

const response = await fetch("https://bscbuilder.flashblock.trade/", {
  method: "POST",
  headers: { "Content-Type": "application/json", Authorization: "Bearer " + apiKey },
  body: JSON.stringify({
    jsonrpc: "2.0", id: 1, method: "eth_sendBundle", params: [{ txs: [approve, swap, tip] }],
  }),
  signal: AbortSignal.timeout(15_000),
  redirect: "error",
});
if (!response.ok) throw new Error("HTTP " + response.status);
const body = await response.json() as { result?: unknown; error?: { message: string } };
if (body.error) throw new Error(body.error.message);
console.log(body.result);
