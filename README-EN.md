# ExportTweetsToPDF-Ultra

English | [中文说明](./README.md)

The Ultra edition is not the most feature-complete version yet. In the current codebase, it is a desktop-shell prototype built with Tauri: the frontend selects a CSV file and shows status, while the actual export work is handled by the bundled Python engine.

If you want the full CLI workflow, use `Pro`. If you want the smallest working desktop path, this is the project to look at.

## What Is Implemented Right Now

- React + Vite frontend
- Tauri desktop shell
- CSV file picker
- PDF export through `python/engine.py`
- output path returned to the UI after export

## What Is Not Implemented Yet

These are not present in the current code and should not be documented as available features:

- date-range filtering
- advanced export options
- media download
- image / video embedding in the PDF
- multi-renderer switching
- batch task management

## Project Layout

```text
src/                 React frontend
src-tauri/           Tauri / Rust desktop backend
python/engine.py     current export engine
tests/test_engine.py Python engine tests
```

## How the Current Export Flow Works

The current chain is:

1. the frontend lets the user choose a CSV file
2. Tauri invokes the Rust command `start_export`
3. Rust starts the system Python executable (`python3` on macOS/Linux, `python` on Windows)
4. the Python engine reads the CSV and writes a PDF
5. the frontend shows the output path

That means the current app bundles `engine.py` as a resource, but it still depends on a working Python interpreter being available on the user's machine.

## Requirements

To work on this project locally, you need:

- Node.js
- `pnpm`
- a Rust toolchain
- a local environment capable of running Tauri desktop apps
- a Python 3 interpreter available from the system PATH

The frontend and desktop dependencies are defined in [`package.json`](./package.json) and [`src-tauri/Cargo.toml`](./src-tauri/Cargo.toml).

## Local Development

Install frontend dependencies:

```bash
cd /path/to/ExportTweetsToPDF-Ultra
pnpm install
```

Start desktop development mode:

```bash
pnpm tauri:dev
```

This starts the Vite dev server first and then launches the Tauri window.

## Build

```bash
pnpm tauri:build
```

The current build bundles `python/engine.py` as an app resource, but runtime execution still requires a local `python3` / `python` command to exist.

## What the Python Engine Actually Does

The current `python/engine.py` follows a very narrow export path:

- read the CSV
- detect timestamp, text, and URL columns
- drop empty rows
- generate simple HTML
- write a PDF using the built-in lightweight PDF writer

The generated PDF currently contains only:

- date
- text
- URL

It does not download media and it does not render images or videos into the PDF.

## Run the Python Engine Directly

If you only want to validate the export engine without starting the desktop app:

```bash
python3 python/engine.py \
  --input /path/to/input.csv \
  --output /path/to/output.pdf
```

To run the existing tests:

```bash
python -m unittest tests/test_engine.py
```

## CSV Expectations

The engine searches for one of these column names:

- timestamp: `Created At` / `created_at` / `Date` / `date` / `Time` / `time`
- text: `Text` / `text` / `Full Text` / `full_text` / `Content` / `content`
- URL: `Tweet URL` / `tweet_url` / `URL` / `url` / `Link` / `link`
- ID: `ID` / `id` / `tweet_id` / `Tweet ID`

If the required columns are missing, the engine exits with an error.

## Current Positioning

The value of this repository right now is not “all features are done”. The value is:

- the desktop shell already runs
- the React -> Rust -> Python chain is already connected
- there is now a concrete, working starting point for a future desktop product

## License

This repository now includes its own [`LICENSE`](./LICENSE) file and is licensed under Apache License 2.0.

If you are treating this stage as the desktop framework/scaffolding phase, the repository is already in a publishable state from a licensing perspective.
