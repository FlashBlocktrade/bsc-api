// Running this submits to BSC mainnet. Send 0 BNB to yourself, then 0.0002 BNB to the Builder Tip EOA.
// The tip is a bid and does not guarantee inclusion. Both transactions also cost gas on inclusion.
use std::{
    env,
    time::{Duration, SystemTime, UNIX_EPOCH},
};

use alloy_consensus::{SignableTransaction, TxEnvelope, TxLegacy};
use alloy_primitives::{U64, hex};
use alloy_signer::SignerSync;
use alloy_signer_local::PrivateKeySigner;
use anyhow::{Context, Result, ensure};
use reqwest::{Client, RequestBuilder};
use serde_json::{Value, json};

const RPC: &str = "https://bsc.flashblock.trade/";
const BUILDER: &str = "https://bscbuilder.flashblock.trade/";
const TIP: &str = "0x57680905680223b2ed4b991fa668acdaa386f55f";
const TIP_WEI: u64 = 200_000_000_000_000; // The suggested tip for this example is 0.0002 BNB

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

    // Send the self-transfer first, then pay the builder tip with the same account’s next nonce.
    let mut txs = Vec::new();
    for (nonce, to, value) in
        [(nonce, from, 0), (nonce.checked_add(1).context("nonce overflow")?, TIP.parse()?, TIP_WEI)]
    {
        let tx = TxLegacy {
            chain_id: Some(56),
            nonce,
            gas_price: 100_000_000, // 0.1 gwei
            gas_limit: 21_000,
            to: to.into(),
            value: alloy_primitives::U256::from(value),
            ..Default::default()
        };
        let signature = signer.sign_hash_sync(&tx.signature_hash())?;
        let signed = TxEnvelope::Legacy(tx.into_signed(signature));
        txs.push(hex::encode_prefixed(alloy_rlp::encode(signed)));
    }

    // Target only the fourth block after the current head. Its timestamp must not exceed the current time plus 30 seconds.
    let head: U64 =
        serde_json::from_value(rpc(client.post(RPC), "eth_blockNumber", json!([])).await?)?;
    let target = head.to::<u64>().checked_add(4).context("block height overflow")?;
    let deadline = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs() + 30;
    let result = rpc(
        client.post(BUILDER).bearer_auth(key),
        "eth_sendBundle",
        json!([{
            "txs": txs,
            "blockNumber": format!("0x{target:x}"),
            "maxTimestamp": deadline,
        }]),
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
