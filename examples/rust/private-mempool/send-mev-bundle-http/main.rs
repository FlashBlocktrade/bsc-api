// Submit a real bid on BSC mainnet. Inclusion may cost the bid amount plus gas.
// Read the current opportunity hash and your signed backrun transaction from stdin.
use std::{env, io, time::Duration};

use alloy_primitives::hex;
use anyhow::{Context, Result, ensure};
use reqwest::Client;
use serde::Deserialize;
use serde_json::{Value, json};
const BUILDER: &str = "https://bscbuilder.flashblock.trade/";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Bid {
    hash: String,
    txs: [String; 1],
}

#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<()> {
    if std::env::var("BSC_CONFIRM_MAINNET").as_deref() != Ok("1") {
        anyhow::bail!("Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet");
    }
    let key = env::var("FLASH_BLOCK_API_KEY").context("set FLASH_BLOCK_API_KEY")?;
    ensure!(!key.trim().is_empty(), "set FLASH_BLOCK_API_KEY");
    let Bid { hash, txs } = serde_json::from_reader(io::stdin().lock())?;
    ensure!(
        hash.starts_with("0x") && hex::decode_to_array::<_, 32>(&hash).is_ok(),
        "expected a 0x-prefixed 32-byte opportunity hash"
    );
    ensure!(
        txs[0].starts_with("0x") && hex::decode(&txs[0]).is_ok_and(|raw| !raw.is_empty()),
        "expected one signed transaction in 0x hex"
    );

    let client = Client::builder()
        .timeout(Duration::from_secs(30))
        .redirect(reqwest::redirect::Policy::none())
        .build()?;
    let reply: Value = client
        .post(BUILDER)
        .bearer_auth(key)
        .json(&json!({
            "jsonrpc":"2.0", "id":1, "method":"eth_sendMevBundle",
            "params":[{"hash":hash,"txs":txs}]
        }))
        .send()
        .await?
        .error_for_status()?
        .json()
        .await?;
    ensure!(reply["error"].is_null(), "{}", reply["error"]);
    ensure!(reply["result"].is_string(), "missing bundle hash");
    println!("{}", reply["result"]);
    Ok(())
}
