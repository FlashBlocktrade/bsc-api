// Broadcast two 0 BNB self-transfers on BSC mainnet. Inclusion costs gas.
use std::{env, time::Duration};

use alloy_consensus::{SignableTransaction, TxEnvelope, TxLegacy};
use alloy_primitives::{U64, hex};
use alloy_signer::SignerSync;
use alloy_signer_local::PrivateKeySigner;
use anyhow::{Context, Result, ensure};
use reqwest::{Client, RequestBuilder};
use serde_json::{Value, json};
use tonic::{Request, transport::Endpoint};

pub mod api {
    tonic::include_proto!("blockchain");
}

const GATEWAY: &str = "https://bscbuilder.flashblock.trade:443";

const RPC: &str = "https://bsc.flashblock.trade/";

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

    let mut txs = Vec::new();
    for nonce in [nonce, nonce.checked_add(1).context("nonce overflow")?] {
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
        txs.push(signed);
    }
    // The compatibility API requires an RLP transaction list. Keep the outer list even for one transaction.
    let payload = hex::encode(alloy_rlp::encode(txs));

    let channel = Endpoint::new(GATEWAY)?
        .connect_timeout(Duration::from_secs(10))
        .timeout(Duration::from_secs(30))
        .connect()
        .await?;
    let mut gateway = api::gateway_client::GatewayClient::new(channel);
    let mut request = Request::new(api::SendTxsRequest { transactions: payload });
    request.metadata_mut().insert("apikey", key.parse()?);
    let reply = gateway.send_txs(request).await?.into_inner();
    for hash in reply.tx_hashs {
        println!("{}", hash);
    }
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
