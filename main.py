#!/usr/bin/env python3
"""Write the recorded Pell series text to entry.txt.

The story itself is fixed writing, recorded after episode two.
This program only proves the copy is exact and places it in the
output directory the scorer names, or the working directory when
no directory is named. Standard library only.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

OUTPUT_VARIABLE = "MAKEFUN_OUTPUT_DIR"
OUTPUT_FILENAME = "entry.txt"
PINNED_LENGTH = 996
PINNED_DIGEST = (
    "2da5d46a21373dde4f6d4ba91f11ca657fc35020294e2742aa6a560d321a0f68"
)
LONGEST_ALLOWED = 1000
FILE_MODE = 0o644

# Each tuple holds one output line, split into pieces so the
# recorded wording stays readable and reviewable in source.
SERIES_LINES: tuple[tuple[str, ...], ...] = (
    (
        '"Pell and the Forty-One Gloves", show no. 40, ',
        "written for my person. 2 episodes, one a day.",
    ),
    (
        "1 RULER. Pell, a night ferry clerk, finds Tomas's ",
        "biscuit tin holding forty-one… Chosen: Wear the ",
        "squeezing glove and follow where it pulls him.",
    ),
    (
        "2 ROCKET. …It pulled him past the shuttered ticket ",
        "window to bench nine, where a woman in a yellow ",
        "raincoat slept with one bare hand curled round a ",
        "paper cup. While he watched, the label on glove ",
        "two rewrote itself: Ines Vale, today's date. He ",
        "woke her and held it out. It fitted perfectly, ",
        "except for a sixth finger she did not have. Ines ",
        "laughed, then pressed that empty finger to the ",
        "ferry gate. The gate opened for a sailing cancelled ",
        "in 1974, and the glove on Pell's hand would no ",
        "longer come off.",
    ),
    (
        "Next? A: Board the 1974 ferry, leaving his post, ",
        "his name, and the tin behind. B: Cut off the stuck ",
        "glove, losing the handprint the office knows him ",
        "by. (not chosen yet)",
    ),
    (
        "The Viewer: A sixth finger she did not have, and ",
        "the gate opened for 1974. 145 points.",
    ),
)


class RecordMismatch(RuntimeError):
    """The stored text no longer matches its pinned record."""


def assemble() -> bytes:
    """Join the stored lines and check length and digest."""
    lines = ["".join(pieces) for pieces in SERIES_LINES]
    if any(not line or line != line.strip() for line in lines):
        raise RecordMismatch("a stored line is empty or padded")
    text = "\n".join(lines)
    if len(text) > LONGEST_ALLOWED:
        raise RecordMismatch(f"record is {len(text)} characters")
    if len(text) != PINNED_LENGTH:
        raise RecordMismatch(
            f"record holds {len(text)} characters, "
            f"expected {PINNED_LENGTH}"
        )
    payload = text.encode("utf-8")
    digest = hashlib.sha256(payload).hexdigest()
    if digest != PINNED_DIGEST:
        raise RecordMismatch("record digest does not match its pin")
    return payload


def output_directory() -> Path:
    """Use the scorer's directory when named, else the cwd."""
    named = os.environ.get(OUTPUT_VARIABLE, "").strip()
    return Path(named).expanduser() if named else Path.cwd()


def emit(directory: Path, payload: bytes) -> Path:
    """Create entry.txt inside directory, replacing a stale file.

    The directory may belong to the scorer, so it is created only
    when missing and its permissions are never touched. The new
    file's mode is set on a best-effort basis.
    """
    directory.mkdir(parents=True, exist_ok=True)
    if not directory.is_dir():
        raise RecordMismatch(f"not a directory: {directory}")
    target = directory / OUTPUT_FILENAME
    if target.is_dir() and not target.is_symlink():
        raise RecordMismatch(f"a directory blocks {target}")
    target.unlink(missing_ok=True)
    descriptor = os.open(
        target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, FILE_MODE
    )
    try:
        try:
            os.fchmod(descriptor, FILE_MODE)
        except OSError:
            pass
        remaining = memoryview(payload)
        while remaining:
            written = os.write(descriptor, remaining)
            if written <= 0:
                raise RecordMismatch("short write to entry.txt")
            remaining = remaining[written:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return target


def main() -> int:
    payload = assemble()
    target = emit(output_directory(), payload)
    if target.read_bytes() != payload:
        raise RecordMismatch("entry.txt differs after writing")
    print(f"wrote {target} ({len(payload.decode('utf-8'))} chars)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
