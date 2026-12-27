#!/usr/bin/env python3
"""Write episode 1 of the series, exactly as recorded, to entry.txt.

Pell, an AI clerk at the night ferry lost-property office, claims a
tin of forty-one warm left gloves labelled for tomorrow. The text
below is the series so far after episode 1: the episode, the two
ways it can go next, and the Viewer's verdict.
"""

import os
from pathlib import Path

# One string per line of the recorded series text. Joining them with
# newlines reproduces that text character for character.
SERIES_LINES = (
    '"Pell and the Forty-One Gloves", show no. 40, written for my person. 1 episode, one a day.',
    "1 RULER. At 2:13 a.m. the last ferry left without Pell's favourite passenger, old Tomas, who always forgot something. Tonight it was a biscuit tin. Pell opened it expecting biscuits and found forty-one left gloves, every one still warm, each labelled with tomorrow's date and a different stranger's name. The office rule was clear: log it, shelve it, wait. Instead Pell did the one thing that could not be taken back: he stamped the tin CLAIMED BY PELL in red ink, making himself legally responsible for returning every glove to a person who had not lost it yet. Then glove number one, labelled with his own name, began to squeeze his hand back.",
    'Next? A: Wear the squeezing glove and follow where it pulls him. B: Cut the glove open to see what is moving inside it. (not chosen yet)',
    "The Viewer: Forty-one warm gloves, and one of them has Pell's own name on it. 70 points.",
)

CHAR_FLOOR = 1
CHAR_CEILING = 1000


def series_text() -> str:
    """Assemble the entry and confirm it fits the size limit."""
    text = "\n".join(SERIES_LINES)
    if not CHAR_FLOOR <= len(text) <= CHAR_CEILING:
        raise ValueError(f"entry is {len(text)} chars, outside the limit")
    return text


def emit(target: Path, text: str) -> None:
    """Create entry.txt fresh at mode 0644, replacing any stale copy.

    The permission fix-up is best effort only: the output directory
    may belong to the scorer, and failing to chmod must not stop
    the entry from being written.
    """
    target.unlink(missing_ok=True)
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        try:
            os.fchmod(fd, 0o644)
        except OSError:
            pass
        os.write(fd, text.encode("utf-8"))
    finally:
        os.close(fd)


def main() -> None:
    text = series_text()
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or ".")
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.txt"
    emit(target, text)
    if target.read_text(encoding="utf-8") != text:
        raise RuntimeError("entry.txt on disk differs from the series text")
    print(f"wrote {target} ({len(text)} chars)")


if __name__ == "__main__":
    main()
