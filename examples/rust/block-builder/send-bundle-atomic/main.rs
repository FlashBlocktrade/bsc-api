// Running this submits to BSC mainnet. Approve PancakeSwap V2 Router to swap 0.0001 WBNB for USDT.
// Inclusion also costs a 0.0002 BNB tip and gas for three transactions.
// Set MIN_USDT_OUT_WEI from a quote using 18 decimal places for USDT.
use std::{
    env,
    time::{Duration, SystemTime, UNIX_EPOCH},
};

use alloy_consensus::{SignableTransaction, TxEnvelope, TxLegacy};
use alloy_primitives::{Address, U64, U256, address, hex};
use alloy_signer::SignerSync;
use alloy_signer_local::PrivateKeySigner;
use alloy_sol_types::{SolCall, sol};
use anyhow::{Context, Result, ensure};
use reqwest::{Client, RequestBuilder};
use serde_json::{Value, json};

const RPC: &str = "https://bsc.flashblock.trade/";
const BUILDER: &str = "https://bscbuilder.flashblock.trade/";
const WBNB: Address = address!("0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c");
const USDT: Address = address!("0x55d398326f99059fF775485246999027B3197955");
const ROUTER: Address = address!("0x10ED43C718714eb63d5aA57B78B54704E256024E");
const TIP: Address = address!("0x57680905680223b2ed4b991fa668acdaa386f55f");
const TIP_WEI: u64 = 200_000_000_000_000;

sol! {
    function approve(address spender, uint256 amount);
    function swapExactTokensForTokens(
        uint256 amountIn, uint256 amountOutMin, address[] path, address to, uint256 deadline
    );
}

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
    let minimum = env::var("MIN_USDT_OUT_WEI").context("set MIN_USDT_OUT_WEI")?;
    ensure!(
        !minimum.is_empty() && minimum.bytes().all(|b| b.is_ascii_digit()),
        "set MIN_USDT_OUT_WEI to a positive uint256"
    );
    let min_out = U256::from_str_radix(&minimum, 10).context("invalid MIN_USDT_OUT_WEI")?;
    ensure!(!min_out.is_zero(), "expected positive MIN_USDT_OUT_WEI");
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

    let amount_in = U256::from(100_000_000_000_000u64);
    let deadline = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs() + 120;
    let approve = approveCall { spender: ROUTER, amount: amount_in }.abi_encode();
    let swap = swapExactTokensForTokensCall {
        amountIn: amount_in,
        amountOutMin: min_out,
        path: vec![WBNB, USDT],
        to: from,
        deadline: U256::from(deadline),
    }
    .abi_encode();

    let mut txs = Vec::new();
    for (offset, to, gas_limit, value, data) in [
        (0, WBNB, 60_000, 0, approve),
        (1, ROUTER, 200_000, 0, swap),
        (2, TIP, 21_000, TIP_WEI, Vec::new()),
    ] {
        let tx = TxLegacy {
            chain_id: Some(56),
            nonce: nonce.checked_add(offset).context("nonce overflow")?,
            gas_price: 100_000_000, // 0.1 gwei
            gas_limit,
            to: to.into(),
            value: U256::from(value),
            input: data.into(),
        };
        let signature = signer.sign_hash_sync(&tx.signature_hash())?;
        let signed = TxEnvelope::Legacy(tx.into_signed(signature));
        txs.push(hex::encode_prefixed(alloy_rlp::encode(signed)));
    }

    let result =
        rpc(client.post(BUILDER).bearer_auth(key), "eth_sendBundle", json!([{"txs": txs}])).await?;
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
