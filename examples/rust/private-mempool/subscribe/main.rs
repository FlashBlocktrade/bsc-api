use std::{env, time::Duration};

use anyhow::{Context, Result, ensure};
use tonic::{Request, transport::Endpoint};

pub mod api {
    tonic::include_proto!("fbl.bsc.searcher.v1");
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
    let mut searcher = api::searcher_client::SearcherClient::new(channel);
    let mut request = Request::new(api::SubscribeRequest { state: false });
    request.metadata_mut().insert("authorization", format!("Bearer {key}").parse()?);
    let mut stream = searcher.subscribe_mempool(request).await?.into_inner();
    let event = tokio::time::timeout(Duration::from_secs(30), stream.message())
        .await??
        .context("stream ended before the first opportunity")?;
    println!("{event:#?}");
    Ok(())
}
