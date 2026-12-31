// Submit a 0 BNB self-transfer to BSC mainnet. Inclusion costs gas.
use std::{env, time::Duration};

use alloy_consensus::{SignableTransaction, TxEnvelope, TxLegacy};
use alloy_primitives::{U64, hex};
use alloy_signer::SignerSync;
use alloy_signer_local::PrivateKeySigner;
use anyhow::{Context, Result, ensure};
use reqwest::{Client, RequestBuilder};
use serde_json::{Value, json};

const RPC: &str = "https://bsc.flashblock.trade/";
const BUILDER: &str = "https://bscbuilder.flashblock.trade/";

#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<()> {
    if std::env::var("BSC_CONFIRM_MAINNET").as_deref() != Ok("1") {
        anyhow::bail!("Set BSC_CONFIRM_MAINNET=1 to submit to BSC mainnet");
    }
    let key = env::var("FLASH_BLOCK_API_KEY").context("set FLASH_BLOCK_API_KEY")?;
    ensure!(!key.trim().is_empty(), "set FLASH_BLOCK_API_KEY");
    let signer: PrivateKeySigner = env::var("BSC_PRIVATE_KEY")
        .context("set BSC_PRIVATE_KEY")?
        .parse()
        .map_err(|_| anyhow::anyhow!("invalid BSC_PRIVATE_KEY"))?;
    let from = signer.address();
    let client = Client::builder()
        .timeout(Duration::from_secs(30))
        .redirect(reqwest::redirect::Policy::none())
        .build()?;

    let chain: U64 =
        serde_json::from_value(rpc(client.post(RPC), "eth_chainId", json!([])).await?)?;
    ensure!(chain == U64::from(56), "expected BSC mainnet");
    let count: U64 = serde_json::from_value(
        rpc(client.post(RPC), "eth_getTransactionCount", json!([from, "pending"])).await?,
    )?;
    let nonce = count.to::<u64>();

    let tx = TxLegacy {
        chain_id: Some(56),
        nonce,
        gas_price: 100_000_000, // 0.1 gwei
        gas_limit: 21_000,
        to: from.into(),
        ..Default::default()
    };
    let signature = signer.sign_hash_sync(&tx.signature_hash())?;
    let signed = TxEnvelope::Legacy(tx.into_signed(signature));
    let raw = hex::encode_prefixed(alloy_rlp::encode(signed));
    let height: U64 =
        serde_json::from_value(rpc(client.post(RPC), "eth_blockNumber", json!([])).await?)?;
    let last = height.to::<u64>().checked_add(4).context("block height overflow")?;

    let result = rpc(
        client.post(BUILDER).bearer_auth(key),
        "eth_sendPrivateTransaction",
        json!([{"tx":raw,"maxBlockNumber":format!("0x{last:x}")}]),
    )
    .await?;
    println!("{result}");
    Ok(())
}

async fn rpc(request: RequestBuilder, method: &str, params: Value) -> Result<Value> {
    let reply: Value = request
        .json(&json!({"jsonrpc":"2.0", "id":1, "method":method, "params":params}))
        .send()
        .await?
        .error_for_status()?
        .json()
        .await?;
    ensure!(reply["error"].is_null(), "{method}: {}", reply["error"]);
    reply.get("result").cloned().context("missing RPC result")
}
