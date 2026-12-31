import { EventSourceParserStream } from "eventsource-parser/stream";

const apiKey = process.env.FLASH_BLOCK_API_KEY;
if (!apiKey) throw new Error("Set FLASH_BLOCK_API_KEY");

const response = await fetch("https://bscbuilder.flashblock.trade/stream", {
  headers: { Accept: "text/event-stream", Authorization: "Bearer " + apiKey },
  signal: AbortSignal.timeout(30_000),
  redirect: "error",
});
if (!response.ok || !response.body) throw new Error("HTTP " + response.status);

const events = response.body
  .pipeThrough(new TextDecoderStream())
  .pipeThrough(new EventSourceParserStream());
for await (const event of events) {
  console.log(event.data);
  break;
}
