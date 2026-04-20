import { useState } from "react";
import { open } from "@tauri-apps/api/dialog";
import { invoke } from "@tauri-apps/api/tauri";

type ExportStatus = "idle" | "processing" | "done" | "error";

export default function App() {
  const [inputPath, setInputPath] = useState("");
  const [outputPath, setOutputPath] = useState("");
  const [status, setStatus] = useState<ExportStatus>("idle");
  const [message, setMessage] = useState("请选择 CSV 文件");

  const chooseCsv = async () => {
    const selected = await open({
      multiple: false,
      filters: [{ name: "CSV", extensions: ["csv"] }],
    });

    if (typeof selected !== "string" || !selected) {
      return;
    }

    setInputPath(selected);
    setOutputPath("");
    setStatus("idle");
    setMessage("CSV 已选择，可以开始导出");
  };

  const startExport = async () => {
    if (!inputPath) {
      setStatus("error");
      setMessage("请先选择 CSV 文件");
      return;
    }

    setStatus("processing");
    setMessage("处理中...");

    try {
      const result = await invoke<string>("start_export", { inputPath });
      setOutputPath(result);
      setStatus("done");
      setMessage("导出完成");
    } catch (error) {
      setStatus("error");
      setMessage(String(error));
    }
  };

  return (
    <main className="shell">
      <section className="panel">
        <p className="eyebrow">Ultra V1</p>
        <h1>CSV → PDF</h1>
        <p className="description">最小闭环桌面版，只保留选择 CSV、调用 Python 引擎、返回 PDF 路径。</p>

        <div className="actions">
          <button type="button" onClick={chooseCsv}>
            选择 CSV
          </button>
          <button type="button" onClick={startExport} disabled={!inputPath || status === "processing"}>
            开始导出
          </button>
        </div>

        <div className="field">
          <span className="label">输入文件</span>
          <code>{inputPath || "未选择"}</code>
        </div>

        <div className="field">
          <span className="label">状态</span>
          <strong data-status={status}>{message}</strong>
        </div>

        <div className="field">
          <span className="label">输出路径</span>
          <code>{outputPath || "等待生成"}</code>
        </div>
      </section>
    </main>
  );
}
