# /// script
# requires-python = ">=3.12"
# dependencies = ["openpyxl==3.1.5"]
# ///
"""Rebuild the final two datasets from the UCI archives named in the protocol."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile
from openpyxl import load_workbook
from forge_transfer import ROOT, project

SOURCES = {
    "heat": (
        "499441eee27929a4b00417f58fd8c63c9cc14b8a71520cd0dd27fcb626738351",
        "ENB2012_data.xlsx",
        768,
    ),
    "power": (
        "cc7b2a4977c0a44e8221c91d9a7e5746b3c68186cff7e5c61c70af6432b98c7a",
        "CCPP/Folds5x2_pp.xlsx",
        9568,
    ),
}


def convert(folder, k):
    digest, path, n = SOURCES[k]
    data = (folder / f"{k}.zip").read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError("archive mismatch")
    with ZipFile(BytesIO(data)) as z:
        wb = load_workbook(BytesIO(z.read(path)), read_only=True, data_only=True)
    try:
        rows = wb.worksheets[0].iter_rows(min_row=2, values_only=True)
        lines = [
            " ".join(map(str, project(k, r)))
            for r in rows
            if any(t is not None for t in r)
        ]
    finally:
        wb.close()
    if len(lines) != n:
        raise ValueError("unexpected row count")
    (ROOT / f"forge_{k}.txt").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    for k in SOURCES:
        convert(Path(sys.argv[1]), k)
