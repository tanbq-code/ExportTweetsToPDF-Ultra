mod commands;
mod models;
mod services;

fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![commands::start_export])
        .run(tauri::generate_context!())
        .expect("failed to run ExportTweetsToPDF Ultra");
}
