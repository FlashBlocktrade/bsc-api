// Place a real bid on BSC mainnet. Inclusion may cost the bid amount plus gas.
import { stdin } from "bun";

if (process.env.BSC_CONFIRM_MAINNET !== "1") {
  throw new Error("Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet");
}

const apiKey = process.env.FLASH_BLOCK_API_KEY;
if (!apiKey) throw new Error("Set FLASH_BLOCK_API_KEY");
// Read the opportunity hash and one signed backrun transaction from stdin.
const { hash, txs } = JSON.parse(await stdin.text());
if (
  typeof hash !== "string" || !/^0x[0-9a-f]{64}$/i.test(hash) ||
  !Array.isArray(txs) || txs.length !== 1 ||
  typeof txs[0] !== "string" || !/^0x([0-9a-f]{2})+$/i.test(txs[0])
) {
  throw new Error('Expected {"hash":"0x…","txs":["0x…"]}');
}

const response = await fetch("https://bscbuilder.flashblock.trade/", {
  method: "POST",
  headers: { "Content-Type": "application/json", Authorization: "Bearer " + apiKey },
  body: JSON.stringify({
    jsonrpc: "2.0", id: 1, method: "eth_sendMevBundle", params: [{ hash, txs }],
  }),
  signal: AbortSignal.timeout(15_000),
  redirect: "error",
});
if (!response.ok) throw new Error("HTTP " + response.status);
const body = await response.json() as { result?: unknown; error?: { message: string } };
if (body.error) throw new Error(body.error.message);
console.log(body.result);
