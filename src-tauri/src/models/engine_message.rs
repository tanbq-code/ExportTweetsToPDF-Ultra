use serde::Deserialize;

#[derive(Debug, Deserialize)]
pub struct EngineMessage {
    #[serde(rename = "type")]
    pub message_type: String,
    pub value: Option<f64>,
    pub output: Option<String>,
    pub message: Option<String>,
}
