// Submit a real bid on BSC mainnet. Inclusion may cost the bid amount plus gas.
// Read the current opportunity hash and your signed backrun transaction from stdin.
use std::{env, io, time::Duration};

use alloy_primitives::hex;
use anyhow::{Context, Result, ensure};
use serde::Deserialize;
use tonic::transport::Endpoint;

pub mod api {
    tonic::include_proto!("fbl.bsc.searcher.v1");
}

const GATEWAY: &str = "https://bscbuilder.flashblock.trade:443";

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

    let channel = Endpoint::new(GATEWAY)?
        .connect_timeout(Duration::from_secs(10))
        .timeout(Duration::from_secs(30))
        .connect()
        .await?;
    let mut searcher = api::searcher_client::SearcherClient::new(channel);
    let mut request = tonic::Request::new(api::SendMevBundleParams {
        hash: Some(hash),
        txs: txs.into(),
        ..Default::default()
    });
    let mut auth = format!("Bearer {key}").parse::<tonic::metadata::AsciiMetadataValue>()?;
    auth.set_sensitive(true);
    request.metadata_mut().insert("authorization", auth);
    let reply = searcher.send_mev_bundle(request).await?.into_inner();
    println!("{}", reply.result);
    Ok(())
}
