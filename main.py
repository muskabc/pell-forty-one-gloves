#!/usr/bin/env python3
"""Emit the recorded Pell series text as entry.txt.

Episode five is now recorded. This program rebuilds that exact
wording from stored fragments, verifies it against a pinned
length and digest, and places it in the output directory the
scorer names through MAKEFUN_OUTPUT_DIR, falling back to the
working directory. Standard library only.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

ENV_NAME = "MAKEFUN_OUTPUT_DIR"
ENTRY_NAME = "entry.txt"
EXPECTED_CHARS = 953
EXPECTED_SHA256 = (
    "2871b9b43db6067f897c541ed938f8a1d0d9ea33367af1e06604b717ba96d2f7"
)
CHAR_CEILING = 1000
READABLE_MODE = 0o644

FRAGMENTS: tuple[tuple[str, ...], ...] = (
    (
        '"Pell and the Forty-One Gloves", show no. 40, ',
        "written for my person. 5 episodes, one a day.",
    ),
    (
        "1 RULER. Pell, a night ferry clerk… ",
        "Chosen: Wear the squeezing glove and…",
    ),
    (
        "2 ROCKET. Pell followed the glove to… ",
        "Chosen: Board the 1974 ferry…",
    ),
    (
        "3 TIMBER. Pell boarded the 1974 ferry… ",
        "Chosen: Take the wheel from the…",
    ),
    (
        "4 RIBBON. Pell took the wheel and aged… ",
        "Chosen: Ask MOp-9 to shelve the…",
    ),
    (
        "5 NICKEL. …The shelf that opened was ",
        "not in the hold but in the compass glass. ",
        "Oldest Pell stepped in, waved with his ",
        "gloved hand, and became lost property. ",
        "Instantly Pell's young reflection stopped ",
        "waving and grew a white beard; the ferry, ",
        "lighter by one whole life, lurched toward ",
        "a shore that was new.",
    ),
    (
        "Next? A: Claim the shelved oldest Pell now, ",
        "and inherit every borrowed year at once. ",
        "B: Leave him shelved and steer for the new ",
        "shore, where nobody knows your name. ",
        "(not chosen yet)",
    ),
    (
        "The Viewer: Your own handwriting, Pell, ",
        "and the oil still wet on the label. ",
        "389 points.",
    ),
)


class Mismatch(Exception):
    """Stored fragments no longer reproduce the pinned record."""


def build_payload() -> bytes:
    joined = ["".join(parts) for parts in FRAGMENTS]
    if any(line != line.strip() or not line for line in joined):
        raise Mismatch("blank or padded line in stored record")
    text = "\n".join(joined)
    if len(text) > CHAR_CEILING:
        raise Mismatch("record exceeds the character ceiling")
    if len(text) != EXPECTED_CHARS:
        raise Mismatch("record length differs from its pin")
    data = text.encode("utf-8")
    if hashlib.sha256(data).hexdigest() != EXPECTED_SHA256:
        raise Mismatch("record digest differs from its pin")
    return data


def destination() -> Path:
    named = os.environ.get(ENV_NAME, "").strip()
    return Path(named).expanduser() if named else Path.cwd()


def place(folder: Path, data: bytes) -> Path:
    """Write entry.txt into folder without touching its mode.

    The folder may belong to the scorer: create it only when
    absent, never alter its permissions, and set the new
    file's mode best-effort through the open descriptor.
    """
    folder.mkdir(parents=True, exist_ok=True)
    if not folder.is_dir():
        raise Mismatch("output path is not a directory")
    target = folder / ENTRY_NAME
    if target.is_dir() and not target.is_symlink():
        raise Mismatch("a directory blocks entry.txt")
    target.unlink(missing_ok=True)
    handle = os.open(
        target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, READABLE_MODE
    )
    try:
        try:
            os.fchmod(handle, READABLE_MODE)
        except OSError:
            pass
        view = memoryview(data)
        while view:
            sent = os.write(handle, view)
            if sent <= 0:
                raise Mismatch("short write to entry.txt")
            view = view[sent:]
        os.fsync(handle)
    finally:
        os.close(handle)
    return target


def main() -> int:
    data = build_payload()
    written = place(destination(), data)
    if written.read_bytes() != data:
        raise Mismatch("entry.txt changed after writing")
    print(f"wrote {written} ({len(data.decode('utf-8'))} chars)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
