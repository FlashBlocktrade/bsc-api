use std::path::Path;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let dir = Path::new("../../proto");
    let files = ["fbl_v1.proto", "fbl_v2.proto", "searcher.proto"].map(|name| dir.join(name));
    for file in &files {
        println!("cargo:rerun-if-changed={}", file.display());
    }
    let mut config = tonic_prost_build::Config::new();
    config.protoc_executable(protoc_bin_vendored::protoc_bin_path()?);
    tonic_prost_build::configure().build_server(false).compile_with_config(config, &files, &[
        dir.to_path_buf(),
        protoc_bin_vendored::include_path()?,
    ])?;
    Ok(())
}
