from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENGINE_PATH = PROJECT_ROOT / "python" / "engine.py"


def _sample_csv() -> str:
    return (
        "id,created_at,full_text,url\n"
        "1,2026-04-01 08:30:00,Hello Ultra,https://x.com/demo/status/1\n"
        "2,2026-04-02 09:45:00,,https://x.com/demo/status/2\n"
        "3,2026-04-03 10:00:00,Second tweet,https://x.com/demo/status/3\n"
    )


class TestUltraEngine(unittest.TestCase):
    def test_engine_outputs_progress_and_result_json_lines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            input_csv = tmp_path / "input.csv"
            output_pdf = tmp_path / "output.pdf"
            input_csv.write_text(_sample_csv(), encoding="utf-8")

            proc = subprocess.run(
                [
                    sys.executable,
                    str(ENGINE_PATH),
                    "--input",
                    str(input_csv),
                    "--output",
                    str(output_pdf),
                    "--json",
                ],
                check=False,
                capture_output=True,
                text=True,
            )

        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
        self.assertGreaterEqual(len(lines), 3)
        self.assertEqual(lines[0]["type"], "progress")
        self.assertEqual(lines[-1]["type"], "result")
        self.assertEqual(lines[-1]["output"], str(output_pdf.resolve()))

    def test_engine_generates_pdf_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            input_csv = tmp_path / "input.csv"
            output_pdf = tmp_path / "output.pdf"
            input_csv.write_text(_sample_csv(), encoding="utf-8")

            proc = subprocess.run(
                [
                    sys.executable,
                    str(ENGINE_PATH),
                    "--input",
                    str(input_csv),
                    "--output",
                    str(output_pdf),
                    "--json",
                ],
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(output_pdf.exists())
            self.assertGreater(output_pdf.stat().st_size, 0)
            self.assertTrue(output_pdf.read_bytes().startswith(b"%PDF-"))


if __name__ == "__main__":
    unittest.main()
