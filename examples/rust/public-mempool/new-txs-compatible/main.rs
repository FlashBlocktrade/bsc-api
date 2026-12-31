use std::{env, time::Duration};

use alloy_primitives::hex;
use anyhow::{Context, Result, ensure};
use tonic::{Request, transport::Endpoint};

pub mod api {
    tonic::include_proto!("blockchain");
}

const GATEWAY: &str = "https://bscbuilder.flashblock.trade:443";

#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<()> {
    let key = env::var("FLASH_BLOCK_API_KEY").context("set FLASH_BLOCK_API_KEY")?;
    ensure!(!key.trim().is_empty(), "set FLASH_BLOCK_API_KEY");
    let channel = Endpoint::new(GATEWAY)?
        .connect_timeout(Duration::from_secs(10))
        .timeout(Duration::from_secs(30))
        .connect()
        .await?;
    let mut gateway = api::gateway_client::GatewayClient::new(channel);
    let mut request = Request::new(api::TxsRequest { node_validation: false });
    request.metadata_mut().insert("apikey", key.parse()?);
    let mut stream = gateway.new_txs(request).await?.into_inner();
    let reply = tokio::time::timeout(Duration::from_secs(30), stream.message())
        .await??
        .context("stream ended before the first transaction")?;
    let tx = reply.tx.context("missing transaction")?;
    println!("Source time (ns): {}", tx.timestamp);
    println!("Raw transaction: {}", hex::encode_prefixed(tx.raw_tx));
    Ok(())
}
