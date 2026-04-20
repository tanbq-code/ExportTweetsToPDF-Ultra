# ExportTweetsToPDF-Ultra

[English README](./README-EN.md) | 中文

`Ultra` 目前不是“功能最全”的版本，而是一个正在推进中的桌面壳原型。当前这套代码的目标非常明确：用 Tauri 做一个最小闭环桌面版，前端只负责选文件和显示状态，真正的导出工作交给内置的 Python 引擎。

如果你想找完整的命令行能力，请看 `Pro`。如果你想看桌面端最小可运行路径，就是这个仓库。

## 当前已经实现的内容

- React + Vite 前端界面
- Tauri 桌面壳
- 选择 CSV 文件
- 调用 `python/engine.py` 导出 PDF
- 导出完成后返回输出路径

## 目前还没有的内容

下面这些在当前代码里还没实现，不建议在 README 里把它们写成已支持：

- 日期区间筛选
- 高级导出设置
- 媒体下载
- 图片 / 视频嵌入 PDF
- 多渲染引擎切换
- 批量任务管理

## 项目结构

```text
src/                 React 前端
src-tauri/           Tauri/Rust 桌面后端
python/engine.py     当前实际执行导出的 Python 引擎
tests/test_engine.py Python 引擎测试
```

## 运行方式

当前导出链路是：

1. 前端按钮选择 CSV
2. Tauri 调用 Rust 命令 `start_export`
3. Rust 进程启动系统里的 `python3`（Windows 下是 `python`）
4. Python 引擎读取 CSV，生成 PDF
5. 前端显示输出路径

这意味着当前版本虽然把 `engine.py` 作为资源打包进应用，但**仍然依赖本机可用的 Python 解释器**。

## 环境要求

开发这个项目，你至少需要：

- Node.js
- `pnpm`
- Rust 工具链
- 可运行 Tauri 桌面应用的本机环境
- 系统里可直接执行的 Python 3

前端和桌面壳的依赖都在 [`package.json`](./package.json) 和 [`src-tauri/Cargo.toml`](./src-tauri/Cargo.toml) 里。

## 本地开发

安装前端依赖：

```bash
cd /path/to/ExportTweetsToPDF-Ultra
pnpm install
```

启动桌面开发模式：

```bash
pnpm tauri:dev
```

这会先启动 Vite 开发服务器，再启动 Tauri 桌面窗口。

## 打包构建

```bash
pnpm tauri:build
```

当前构建会把 `python/engine.py` 作为资源打进应用包，但运行时依然要求系统里能找到 `python3` / `python`。

## Python 引擎的真实能力

当前 `python/engine.py` 做的是一条非常收敛的导出路径：

- 读取 CSV
- 识别日期、文本、链接列
- 过滤空内容
- 生成简单 HTML
- 用内置的轻量 PDF 写入逻辑输出 PDF

当前 PDF 内容只包含：

- 日期
- 文本
- URL

它**不会**下载媒体，也**不会**把图片或视频内容渲染进 PDF。

## 直接测试 Python 引擎

如果你只想验证导出引擎，不想启动桌面端，可以直接运行：

```bash
python3 python/engine.py \
  --input /path/to/input.csv \
  --output /path/to/output.pdf
```

如果你要跑现有测试：

```bash
python -m unittest tests/test_engine.py
```

## CSV 要求

引擎会自动查找这些列名中的一种：

- 时间列：`Created At` / `created_at` / `Date` / `date` / `Time` / `time`
- 文本列：`Text` / `text` / `Full Text` / `full_text` / `Content` / `content`
- 链接列：`Tweet URL` / `tweet_url` / `URL` / `url` / `Link` / `link`
- ID 列：`ID` / `id` / `tweet_id` / `Tweet ID`

如果缺少必要列，Python 引擎会报错并终止。

## 当前定位

这个仓库现在的价值不在“功能已经补齐”，而在于：

- 桌面壳已经跑通
- 前端到 Rust 再到 Python 的链路已经打通
- 以后继续往真正桌面产品演进时，有一个明确可运行的起点

## 协议

本项目当前已包含 [`LICENSE`](./LICENSE)，使用 Apache License 2.0。

如果你这个阶段把它定位为“桌面端框架仓库”，现在这份协议说明已经可以直接用于公开仓库。
