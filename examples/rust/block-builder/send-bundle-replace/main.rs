// Running this sends submission, replacement and cancellation requests to BSC mainnet.
// Forwarded transactions may still land and cost gas plus a 0.0002 BNB tip.
use std::{env, time::Duration};

use alloy_consensus::{SignableTransaction, TxEnvelope, TxLegacy};
use alloy_primitives::{Address, U64, U256, hex};
use alloy_signer::SignerSync;
use alloy_signer_local::PrivateKeySigner;
use anyhow::{Context, Result, ensure};
use reqwest::{Client, RequestBuilder};
use serde_json::{Value, json};

const RPC: &str = "https://bsc.flashblock.trade/";
const BUILDER: &str = "https://bscbuilder.flashblock.trade/";
const TIP: &str = "0x57680905680223b2ed4b991fa668acdaa386f55f";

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
        .timeout(Duration::from_secs(15))
        .redirect(reqwest::redirect::Policy::none())
        .build()?;

    let chain: U64 =
        serde_json::from_value(rpc(client.post(RPC), "eth_chainId", json!([])).await?)?;
    ensure!(chain == U64::from(56), "expected BSC mainnet");
    let count: U64 = serde_json::from_value(
        rpc(client.post(RPC), "eth_getTransactionCount", json!([from, "pending"])).await?,
    )?;
    let nonce = count.to::<u64>();

    // Raise the gas price of the self-transfer for the replacement. Keep both original nonces.
    let sign = |nonce, to: Address, value: u64, gas_price| -> Result<String> {
        let tx = TxLegacy {
            chain_id: Some(56),
            nonce,
            gas_price,
            gas_limit: 21_000,
            to: to.into(),
            value: U256::from(value),
            ..Default::default()
        };
        let signature = signer.sign_hash_sync(&tx.signature_hash())?;
        let signed = TxEnvelope::Legacy(tx.into_signed(signature));
        Ok(hex::encode_prefixed(alloy_rlp::encode(signed)))
    };
    let first = sign(nonce, from, 0, 100_000_000)?;
    let replacement = sign(nonce, from, 0, 200_000_000)?;
    let next_nonce = nonce.checked_add(1).context("nonce overflow")?;
    let tip = sign(next_nonce, TIP.parse()?, 200_000_000_000_000, 100_000_000)?;
    let head: U64 =
        serde_json::from_value(rpc(client.post(RPC), "eth_blockNumber", json!([])).await?)?;
    let target = head.to::<u64>().checked_add(20).context("block height overflow")?;
    let uuid = uuid_v4()?;
    println!("replacementUuid {uuid}");

    // Reuse the UUID and API key. Send the full list to replace a bundle or an empty array to cancel it.
    for (version, txs) in [(1, vec![&first, &tip]), (2, vec![&replacement, &tip]), (3, vec![])] {
        let mut bundle = json!({"replacementUuid":uuid,"replacementNonce":version,"txs":txs});
        let expected = if txs.is_empty() {
            "cancellationAccepted"
        } else {
            bundle["blockNumber"] = json!(format!("0x{target:x}"));
            "accepted"
        };
        let result =
            rpc(client.post(BUILDER).bearer_auth(&key), "eth_sendBundle", json!([bundle])).await?;
        ensure!(result["status"] == expected, "expected {expected}");
        println!("{version} {result}");
    }
    Ok(())
}

fn uuid_v4() -> Result<String> {
    let mut id = [0_u8; 16];
    getrandom::fill(&mut id)?;
    id[6] = (id[6] & 0x0f) | 0x40;
    id[8] = (id[8] & 0x3f) | 0x80;
    let s = hex::encode(id);
    Ok(format!("{}-{}-{}-{}-{}", &s[..8], &s[8..12], &s[12..16], &s[16..20], &s[20..]))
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
