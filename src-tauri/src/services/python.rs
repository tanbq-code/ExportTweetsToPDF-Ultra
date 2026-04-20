use std::io::{BufRead, BufReader, Read};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

use tauri::AppHandle;

use crate::models::engine_message::EngineMessage;

pub fn start_export(app: &AppHandle, input_path: String) -> Result<String, String> {
    let input = PathBuf::from(&input_path);
    if !input.exists() {
        return Err(format!("CSV not found: {}", input.display()));
    }

    let output = default_output_path(&input);
    run_engine(app, &input, &output)
}

fn default_output_path(input: &Path) -> PathBuf {
    input.with_extension("pdf")
}

fn resolve_engine_path(app: &AppHandle) -> Result<PathBuf, String> {
    if let Some(resource_path) = app.path_resolver().resolve_resource("python/engine.py") {
        if resource_path.exists() {
            return Ok(resource_path);
        }
    }

    let dev_path = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../python/engine.py");
    if dev_path.exists() {
        return Ok(dev_path);
    }

    Err("engine.py not found".to_string())
}

fn python_command() -> &'static str {
    if cfg!(target_os = "windows") {
        "python"
    } else {
        "python3"
    }
}

fn run_engine(app: &AppHandle, input: &Path, output: &Path) -> Result<String, String> {
    let engine_path = resolve_engine_path(app)?;
    let mut child = Command::new(python_command())
        .arg(engine_path)
        .arg("--input")
        .arg(input)
        .arg("--output")
        .arg(output)
        .arg("--json")
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|error| format!("failed to start python engine: {error}"))?;

    let stdout = child
        .stdout
        .take()
        .ok_or_else(|| "failed to capture python stdout".to_string())?;
    let mut stderr = child
        .stderr
        .take()
        .ok_or_else(|| "failed to capture python stderr".to_string())?;

    let mut final_output: Option<String> = None;
    for line in BufReader::new(stdout).lines() {
        let line = line.map_err(|error| format!("failed to read python output: {error}"))?;
        if line.trim().is_empty() {
            continue;
        }

        let message: EngineMessage =
            serde_json::from_str(&line).map_err(|error| format!("invalid engine json: {error}"))?;

        match message.message_type.as_str() {
            "progress" => {
                let _ = message.value;
            }
            "result" => {
                final_output = message.output;
            }
            "error" => {
                return Err(message.message.unwrap_or_else(|| "python engine failed".to_string()));
            }
            _ => {}
        }
    }

    let mut stderr_text = String::new();
    stderr
        .read_to_string(&mut stderr_text)
        .map_err(|error| format!("failed to read python stderr: {error}"))?;

    let status = child
        .wait()
        .map_err(|error| format!("failed waiting for python process: {error}"))?;

    if !status.success() {
        if stderr_text.trim().is_empty() {
            return Err("python engine exited with a non-zero status".to_string());
        }
        return Err(stderr_text.trim().to_string());
    }

    final_output.ok_or_else(|| "python engine finished without returning output path".to_string())
}
