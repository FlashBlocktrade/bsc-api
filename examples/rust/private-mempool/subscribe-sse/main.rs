use std::{env, time::Duration};

use anyhow::{Context, Result, ensure};
use reqwest::Client;

const STREAM: &str = "https://bscbuilder.flashblock.trade/stream";

#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<()> {
    let key = env::var("FLASH_BLOCK_API_KEY").context("set FLASH_BLOCK_API_KEY")?;
    ensure!(!key.trim().is_empty(), "set FLASH_BLOCK_API_KEY");
    let client = Client::builder()
        .timeout(Duration::from_secs(30))
        .redirect(reqwest::redirect::Policy::none())
        .build()?;
    let mut response = client
        .get(STREAM)
        .header("Accept", "text/event-stream")
        .bearer_auth(key)
        .send()
        .await?
        .error_for_status()?;
    // The service sends LF or CRLF lines. Chunks can split a line or a UTF-8 code point.
    let mut line = Vec::new();
    let mut data = Vec::new();
    while let Some(chunk) = response.chunk().await? {
        for &byte in &chunk {
            if byte != b'\n' {
                ensure!(line.len() + data.len() < 4 * 1024 * 1024, "event too large");
                line.push(byte);
                continue;
            }
            let field = line.strip_suffix(b"\r").unwrap_or(&line);
            if field.is_empty() && !data.is_empty() {
                let event: serde_json::Value = serde_json::from_slice(&data)?;
                println!("{event}");
                return Ok(());
            }
            if let Some(value) = field.strip_prefix(b"data:") {
                data.extend_from_slice(value.strip_prefix(b" ").unwrap_or(value));
                data.push(b'\n');
            }
            line.clear();
        }
    }
    anyhow::bail!("stream ended before the first opportunity")
}
