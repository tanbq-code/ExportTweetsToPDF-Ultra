from __future__ import annotations

import argparse
import csv
import html
import json
import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable


CAND_CREATED_AT = ("Created At", "created_at", "Date", "date", "Time", "time")
CAND_TEXT = ("Text", "text", "Full Text", "full_text", "Content", "content")
CAND_URL = ("Tweet URL", "tweet_url", "URL", "url", "Link", "link")
CAND_ID = ("ID", "id", "tweet_id", "Tweet ID")
JSON_MODE = False


@dataclass(slots=True)
class TweetRow:
    tweet_id: str
    created_at: datetime
    text: str
    url: str


def emit_json(message_type: str, **payload: object) -> None:
    if JSON_MODE:
        print(json.dumps({"type": message_type, **payload}, ensure_ascii=False), flush=True)
        return

    if message_type == "progress":
        print(f"progress: {payload.get('value')}", flush=True)
    elif message_type == "result":
        print(f"output: {payload.get('output')}", flush=True)
    elif message_type == "error":
        print(f"error: {payload.get('message')}", flush=True)


def pick_column(header: Iterable[str], candidates: tuple[str, ...]) -> str | None:
    exact = {value.strip(): value for value in header}
    for candidate in candidates:
        if candidate in exact:
            return exact[candidate]

    lowered = {value.strip().lower(): value for value in header}
    for candidate in candidates:
        if candidate.lower() in lowered:
            return lowered[candidate.lower()]
    return None


def parse_datetime(value: str) -> datetime:
    raw = (value or "").strip()
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%Y-%m-%d %H:%M:%S %z",
        "%Y-%m-%d %H:%M %z",
    ):
        try:
            parsed = datetime.strptime(raw, fmt)
            return parsed.replace(tzinfo=None) if parsed.tzinfo else parsed
        except ValueError:
            continue

    parsed = datetime.fromisoformat(raw)
    return parsed.replace(tzinfo=None) if parsed.tzinfo else parsed


def safe_tweet_id(value: str, fallback: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", (value or "").strip())[:80].strip("._")
    return cleaned or fallback


def read_rows(csv_path: Path) -> list[TweetRow]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        created_at_col = pick_column(header, CAND_CREATED_AT)
        text_col = pick_column(header, CAND_TEXT)
        url_col = pick_column(header, CAND_URL)
        id_col = pick_column(header, CAND_ID)

        if not created_at_col or not text_col:
            raise ValueError(f"CSV 缺少必要列，当前表头: {header}")

        rows: list[TweetRow] = []
        for index, row in enumerate(reader, start=1):
            created_at_raw = (row.get(created_at_col, "") or "").strip()
            if not created_at_raw:
                continue

            text = html.unescape((row.get(text_col, "") or "").strip())
            url = (row.get(url_col, "") or "").strip() if url_col else ""
            if not text and not url:
                continue

            rows.append(
                TweetRow(
                    tweet_id=safe_tweet_id(
                        (row.get(id_col, "") or "").strip() if id_col else "",
                        fallback=f"tweet_{index}",
                    ),
                    created_at=parse_datetime(created_at_raw),
                    text=text,
                    url=url,
                )
            )

    rows.sort(key=lambda item: item.created_at)
    return rows


def filter_rows(rows: list[TweetRow]) -> list[TweetRow]:
    return [row for row in rows if row.text or row.url]


def render_html(rows: list[TweetRow], source_name: str) -> str:
    body_rows: list[str] = []
    for row in rows:
        safe_text = html.escape(row.text or "(无文本)").replace("\n", "<br>")
        safe_url = html.escape(row.url)
        url_html = f'<div class="url">{safe_url}</div>' if safe_url else ""
        body_rows.append(
            f"""
            <tr>
              <td class="date">{row.created_at.strftime("%Y-%m-%d %H:%M")}</td>
              <td>
                <div class="text">{safe_text}</div>
                {url_html}
              </td>
            </tr>
            """.strip()
        )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>ExportTweetsToPDF Ultra</title>
  <style>
    @page {{ size: A4; margin: 18mm; }}
    body {{
      font-family: "PingFang SC", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif;
      font-size: 11pt;
      color: #111827;
    }}
    h1 {{ margin: 0 0 8px; font-size: 18pt; }}
    .meta {{ margin: 0 0 18px; color: #4b5563; font-size: 9.5pt; }}
    table {{ width: 100%; border-collapse: collapse; table-layout: fixed; }}
    th, td {{ border: 1px solid #d1d5db; padding: 8px; vertical-align: top; }}
    th {{ background: #f3f4f6; }}
    .date {{ width: 148px; white-space: nowrap; font-size: 9.5pt; }}
    .text {{ white-space: normal; overflow-wrap: anywhere; word-break: break-word; }}
    .url {{ margin-top: 6px; font-size: 9pt; color: #2563eb; }}
  </style>
</head>
<body>
  <h1>ExportTweetsToPDF Ultra</h1>
  <div class="meta">Source: {html.escape(source_name)} | Rows: {len(rows)} | Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</div>
  <table>
    <thead>
      <tr>
        <th class="date">日期</th>
        <th>内容</th>
      </tr>
    </thead>
    <tbody>
      {"".join(body_rows)}
    </tbody>
  </table>
</body>
</html>
"""


class HtmlToTextParser(HTMLParser):
    BLOCK_TAGS = {"p", "div", "tr", "table", "h1", "h2", "h3", "li", "tbody", "thead"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "br":
            self.parts.append("\n")
        elif tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self.BLOCK_TAGS or tag == "td":
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def text(self) -> str:
        raw = html.unescape("".join(self.parts))
        raw = raw.replace("\xa0", " ")
        raw = re.sub(r"\n{3,}", "\n\n", raw)
        return raw.strip()


def html_to_text(document: str) -> str:
    parser = HtmlToTextParser()
    parser.feed(document)
    return parser.text()


def visual_width(text: str) -> int:
    width = 0
    for char in text:
        width += 2 if unicodedata.east_asian_width(char) in {"F", "W"} else 1
    return width


def wrap_line(text: str, width_limit: int) -> list[str]:
    stripped = text.rstrip()
    if not stripped:
        return [""]

    lines: list[str] = []
    current = ""
    current_width = 0
    for char in stripped:
        char_width = 2 if unicodedata.east_asian_width(char) in {"F", "W"} else 1
        if current and current_width + char_width > width_limit:
            lines.append(current)
            current = char
            current_width = char_width
            continue
        current += char
        current_width += char_width

    if current:
        lines.append(current)
    return lines or [""]


def wrap_text(text: str, width_limit: int = 52) -> list[str]:
    output: list[str] = []
    for block in text.splitlines():
        if not block.strip():
            output.append("")
            continue
        output.extend(wrap_line(block, width_limit))
    return output or [""]


def pdf_hex(text: str) -> str:
    return "<FEFF" + text.encode("utf-16-be").hex().upper() + ">"


def build_pdf_bytes(lines: list[str]) -> bytes:
    page_width = 595
    page_height = 842
    margin_x = 42
    margin_top = 800
    line_height = 16
    bottom_limit = 42

    pages: list[list[str]] = [[]]
    y = margin_top
    for line in lines:
        if y < bottom_limit:
            pages.append([])
            y = margin_top
        pages[-1].append(line)
        y -= line_height

    objects: list[bytes] = []
    page_object_ids: list[int] = []
    content_object_ids: list[int] = []

    catalog_id = 1
    pages_id = 2
    font_id = 3
    cid_font_id = 4
    next_id = 5

    for _ in pages:
        page_object_ids.append(next_id)
        next_id += 1
        content_object_ids.append(next_id)
        next_id += 1

    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = " ".join(f"{object_id} 0 R" for object_id in page_object_ids)
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(page_object_ids)} >>".encode("utf-8"))
    objects.append(
        b"<< /Type /Font /Subtype /Type0 /BaseFont /STSong-Light /Encoding /UniGB-UCS2-H /DescendantFonts [4 0 R] >>"
    )
    objects.append(
        b"<< /Type /Font /Subtype /CIDFontType0 /BaseFont /STSong-Light /CIDSystemInfo << /Registry (Adobe) /Ordering (GB1) /Supplement 4 >> /DW 1000 >>"
    )

    for page_index, page_lines in enumerate(pages):
        page_object_id = page_object_ids[page_index]
        content_object_id = content_object_ids[page_index]
        objects.append(
            (
                f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {page_width} {page_height}] "
                f"/Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {content_object_id} 0 R >>"
            ).encode("utf-8")
        )

        stream_lines = ["BT", "/F1 11 Tf", f"{line_height} TL", f"{margin_x} {margin_top} Td"]
        for line_index, line in enumerate(page_lines):
            if line_index:
                stream_lines.append("T*")
            stream_lines.append(f"{pdf_hex(line)} Tj")
        stream_lines.append("ET")
        stream = "\n".join(stream_lines).encode("ascii")
        objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode("utf-8") + stream + b"\nendstream")

    output = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for object_index, obj in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{object_index} 0 obj\n".encode("utf-8"))
        output.extend(obj)
        output.extend(b"\nendobj\n")

    start_xref = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n".encode("utf-8"))
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("utf-8"))
    output.extend(f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n".encode("utf-8"))
    output.extend(f"startxref\n{start_xref}\n%%EOF\n".encode("utf-8"))
    return bytes(output)


def render_pdf(html_document: str, output_path: Path) -> None:
    plain_text = html_to_text(html_document)
    lines = wrap_text(plain_text)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(build_pdf_bytes(lines))


def run_export(input_path: Path, output_path: Path) -> Path:
    emit_json("progress", value=0.1)
    rows = read_rows(input_path)
    filtered_rows = filter_rows(rows)
    if not filtered_rows:
        raise ValueError("CSV 中没有可导出的有效数据。")

    emit_json("progress", value=0.5)
    html_document = render_html(filtered_rows, source_name=input_path.name)
    render_pdf(html_document, output_path)
    emit_json("progress", value=0.9)
    emit_json("result", output=str(output_path.resolve()))
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ExportTweetsToPDF Ultra engine")
    parser.add_argument("--input", required=True, help="Input CSV path")
    parser.add_argument("--output", required=True, help="Output PDF path")
    parser.add_argument("--json", action="store_true", help="Emit newline-delimited JSON")
    return parser.parse_args()


def main() -> int:
    global JSON_MODE
    args = parse_args()
    JSON_MODE = args.json
    input_path = Path(args.input).expanduser().resolve()
    output_path = Path(args.output).expanduser().resolve()

    try:
        run_export(input_path, output_path)
        return 0
    except Exception as exc:
        if args.json:
            emit_json("error", message=str(exc))
        else:
            raise
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
