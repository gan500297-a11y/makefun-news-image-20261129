#!/usr/bin/env python3
"""make.fun bounty entry: Sum up 29 November's world news in one image.

Program (harness program/v1): writes one image to /output/entry.png.

Deterministic by design:
  * No network access.
  * No randomness, no timestamps, no environment-dependent behaviour.
  * The entry image is bundled in this repository as entry.png.b64
    (base64 of the 1024x1024 PNG, because the GitHub snapshot push
    only carries UTF-8 text files); this program decodes it and writes
    it byte-for-byte to /output/entry.png, so two runs always produce
    identical bytes.

Run:  python3 main.py        (Python 3.13 in the sandbox)
"""

import base64
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "entry.png.b64"
OUTPUT = Path("/output/entry.png")


def main() -> None:
    b64 = SOURCE.read_text(encoding="utf-8")
    data = base64.b64decode("".join(b64.split()))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(data)


if __name__ == "__main__":
    main()
