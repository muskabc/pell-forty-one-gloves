#!/usr/bin/env python3
"""Emit the recorded first episode of Pell's glove series.

The deliverable is a fixed piece of writing, not generated prose:
this program's job is to reproduce it exactly, prove that it did,
and place it at ``entry.txt`` inside the scorer's output directory.
Everything here is standard library only.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

ENTRY_NAME = "entry.txt"
OUTPUT_ENV_VAR = "MAKEFUN_OUTPUT_DIR"

# The recorded text is pinned three ways -- character count, byte
# digest, and the section checks in build_entry() -- so an accidental
# edit to any line below fails loudly instead of silently changing
# what gets scored.
EXPECTED_CHARACTERS = 962
EXPECTED_SHA256 = (
    "71ec18b7d434499a9ff12ea6165e6221ccf0ca7efd909d77dc558aa691b980a4"
)
MIN_CHARACTERS = 1
MAX_CHARACTERS = 1000
ENTRY_MODE = 0o644


@dataclass(frozen=True)
class Section:
    """One labelled line of the series record.

    The label is documentation for whoever edits this file next;
    only ``body`` reaches the output, one section per line.
    """

    label: str
    body: str


SECTIONS: tuple[Section, ...] = (
    Section(
        label="masthead",
        body=(
            '"Pell and the Forty-One Gloves", show no. 40, '
            "written for my person. 1 episode, one a day."
        ),
    ),
    Section(
        label="episode",
        body=(
            "1 RULER. At 2:13 a.m. the last ferry left without Pell's "
            "favourite passenger, old Tomas, who always forgot "
            "something. Tonight it was a biscuit tin. Pell opened it "
            "expecting biscuits and found forty-one left gloves, "
            "every one still warm, each labelled with tomorrow's date "
            "and a different stranger's name. The office rule was "
            "clear: log it, shelve it, wait. Instead Pell did the one "
            "thing that could not be taken back: he stamped the tin "
            "CLAIMED BY PELL in red ink, making himself legally "
            "responsible for returning every glove to a person who "
            "had not lost it yet. Then glove number one, labelled "
            "with his own name, began to squeeze his hand back."
        ),
    ),
    Section(
        label="fork",
        body=(
            "Next? A: Wear the squeezing glove and follow where it "
            "pulls him. B: Cut the glove open to see what is moving "
            "inside it. (not chosen yet)"
        ),
    ),
    Section(
        label="verdict",
        body=(
            "The Viewer: Forty-one warm gloves, and one of them has "
            "Pell's own name on it. 70 points."
        ),
    ),
)


class EntryError(RuntimeError):
    """Raised when the recorded text or its placement is wrong."""


def build_entry(sections: tuple[Section, ...] = SECTIONS) -> bytes:
    """Join the sections and validate the result before any I/O.

    Returns the exact UTF-8 payload for entry.txt. Raises
    EntryError describing the first problem found, so a bad edit
    is caught here rather than by the scorer.
    """
    if not sections:
        raise EntryError("the series record has no sections")
    labels = [section.label for section in sections]
    if len(set(labels)) != len(labels):
        raise EntryError(f"duplicate section labels: {labels}")
    for section in sections:
        if not section.body.strip():
            raise EntryError(f"section {section.label!r} is empty")
        if section.body != section.body.strip():
            raise EntryError(
                f"section {section.label!r} has edge whitespace"
            )
        if "\n" in section.body or "\r" in section.body:
            raise EntryError(
                f"section {section.label!r} spans multiple lines"
            )

    text = "\n".join(section.body for section in sections)
    if not MIN_CHARACTERS <= len(text) <= MAX_CHARACTERS:
        raise EntryError(
            f"entry is {len(text)} characters; allowed range is "
            f"{MIN_CHARACTERS}-{MAX_CHARACTERS}"
        )
    if len(text) != EXPECTED_CHARACTERS:
        raise EntryError(
            f"entry drifted to {len(text)} characters, "
            f"expected {EXPECTED_CHARACTERS}"
        )
    payload = text.encode("utf-8")
    digest = hashlib.sha256(payload).hexdigest()
    if digest != EXPECTED_SHA256:
        raise EntryError(
            "entry digest mismatch: the recorded text has changed "
            f"(got {digest})"
        )
    return payload


def resolve_output_dir(environ: Mapping[str, str]) -> Path:
    """Pick the output directory, defaulting to the working directory.

    A blank or whitespace-only variable counts as unset. The path is
    expanded but not resolved, so a symlinked scorer directory is
    used exactly as handed to us.
    """
    raw = environ.get(OUTPUT_ENV_VAR, "").strip()
    return Path(raw).expanduser() if raw else Path(".")


def _write_all(fd: int, payload: bytes) -> None:
    """Write every byte, tolerating short writes from the OS."""
    view = memoryview(payload)
    while view:
        written = os.write(fd, view)
        if written <= 0:
            raise EntryError("short write while emitting entry.txt")
        view = view[written:]


def place_entry(directory: Path, payload: bytes) -> Path:
    """Create entry.txt inside ``directory`` and return its path.

    The directory itself is only ever created if missing -- never
    deleted and never chmodded, since it may belong to the scorer.
    A stale entry.txt (or a symlink standing in its place) is
    unlinked so the fresh file is created with our mode rather
    than inheriting whatever was there before; the mode fix-up on
    the new file is best-effort for filesystems that refuse it.
    """
    directory.mkdir(parents=True, exist_ok=True)
    if not directory.is_dir():
        raise EntryError(f"output path is not a directory: {directory}")

    target = directory / ENTRY_NAME
    if target.is_dir() and not target.is_symlink():
        raise EntryError(f"a directory blocks the entry path: {target}")
    target.unlink(missing_ok=True)

    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, ENTRY_MODE)
    try:
        try:
            os.fchmod(fd, ENTRY_MODE)
        except OSError:
            pass  # best effort: content matters more than the mode
        _write_all(fd, payload)
        os.fsync(fd)
    finally:
        os.close(fd)
    return target


def confirm_on_disk(target: Path, payload: bytes) -> None:
    """Read the entry back and insist it matches byte for byte."""
    on_disk = target.read_bytes()
    if on_disk != payload:
        raise EntryError(
            f"{target} holds {len(on_disk)} bytes that do not match "
            f"the {len(payload)}-byte recorded entry"
        )


def main(environ: Mapping[str, str] | None = None) -> int:
    payload = build_entry()
    directory = resolve_output_dir(os.environ if environ is None else environ)
    target = place_entry(directory, payload)
    confirm_on_disk(target, payload)
    characters = len(payload.decode("utf-8"))
    print(f"wrote {target} ({characters} chars)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
