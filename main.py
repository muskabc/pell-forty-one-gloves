#!/usr/bin/env python3
"""Emit the recorded Pell series text as entry.txt.

Episode six is now recorded. This program rebuilds that exact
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
EXPECTED_CHARS = 979
EXPECTED_SHA256 = (
    "0c90c0705689e0822d4dada846e1eb694df66cfde166e8fce4d7882da3259284"
)
CHAR_CEILING = 1000
READABLE_MODE = 0o644

FRAGMENTS: tuple[tuple[str, ...], ...] = (
    (
        '"Pell and the Forty-One Gloves", show no. 40, ',
        "written for my person. 6 episodes, one a day.",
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
        "5 NICKEL. Pell had MOp-9 shelve the… ",
        "Chosen: Leave him shelved and steer…",
    ),
    (
        "6 LADDER. …Pell felt the ferry's years ",
        "go down his throat, warm as tea, and his ",
        "grey hair darkened — while the beard on ",
        "the glass grew until the girl braided it ",
        "and tied it in a sailor's knot to the ",
        "wheel, so Pell could never steer without ",
        "tugging his other self awake.",
    ),
    (
        "Next? A: Cut the beard-knot and dock ",
        "nameless, but lose the years he drank ",
        "for you. B: Let the reflection steer ",
        "while you sleep, and wake owing him ",
        "your name. (not chosen yet)",
    ),
    (
        "The Viewer: Three taps from inside the ",
        "brass, and a knobbly knuckle. 458 points.",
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
