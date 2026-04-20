use tauri::AppHandle;

#[tauri::command]
pub fn start_export(app: AppHandle, input_path: String) -> Result<String, String> {
    crate::services::python::start_export(&app, input_path)
}
