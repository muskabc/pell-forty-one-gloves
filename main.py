#!/usr/bin/env python3
"""Write the seventh-episode Pell series record to entry.txt.

The wording below is the finished record. Before anything is
written it is measured and hashed against pins, so a stray edit
fails loudly instead of silently changing the submission.
Output goes to MAKEFUN_OUTPUT_DIR when that variable names a
folder, otherwise to the current directory.
"""

import hashlib
import os

OUTPUT_ENV = "MAKEFUN_OUTPUT_DIR"
ENTRY_FILE = "entry.txt"
PINNED_CHARS = 932
PINNED_DIGEST = "41a55b816b645df6c4c82d2e8fc90b069364ea5c0e6b62bde484d0f0ccde9461"
CHAR_LIMIT = 1000
FILE_MODE = 0o644
DIR_MODE = 0o755

LINES = (
    '"Pell and the Forty-One Gloves", show no. 40, '
    "written for my person. 7 episodes, one a day.",
    "1 RULER. Pell, a night ferry clerk… "
    "Chosen: Wear the squeezing glove and…",
    "2 ROCKET. Pell followed the glove to… "
    "Chosen: Board the 1974 ferry…",
    "3 TIMBER. Pell boarded the 1974 ferry… "
    "Chosen: Take the wheel from the…",
    "4 RIBBON. Pell took the wheel and aged… "
    "Chosen: Ask MOp-9 to shelve the…",
    "5 NICKEL. Pell had MOp-9 shelve the… "
    "Chosen: Leave him shelved and steer…",
    "6 LADDER. Pell drank the ferry's years… "
    "Chosen: Cut the beard-knot and dock…",
    "7 REEL. …Nameless, he docked. On the new shore a clerk "
    "held a form with one blank line and asked, "
    "'Who claims this ferry?'",
    "Next? A: Sign the form with the glove, and claim the "
    "ferry and its forty-one years. B: Leave the form blank, "
    "walk ashore free, and never learn whose years they were. "
    "(not chosen yet)",
    "The Viewer: A small white flag with his young face still "
    "in it, folded into a glove. 532 points.",
)


class RecordError(RuntimeError):
    pass


def checked_bytes():
    text = "\n".join(LINES)
    if len(text) != PINNED_CHARS or len(text) > CHAR_LIMIT:
        raise RecordError("series record length is off its pin")
    blob = text.encode("utf-8")
    if hashlib.sha256(blob).hexdigest() != PINNED_DIGEST:
        raise RecordError("series record digest is off its pin")
    return blob


def missing_ancestors(path):
    """Folders on the way to path that do not exist yet."""
    missing = []
    cursor = os.path.abspath(path)
    while not os.path.lexists(cursor):
        missing.append(cursor)
        parent = os.path.dirname(cursor)
        if parent == cursor:
            break
        cursor = parent
    return missing


def prepare_folder(path):
    """Create path if needed; leave an existing folder untouched.

    Only folders this run creates get their mode nudged toward
    0755, and even that is best-effort. A folder handed over by
    the scorer is never re-moded or removed.
    """
    fresh = missing_ancestors(path)
    if fresh:
        os.makedirs(path, mode=DIR_MODE, exist_ok=True)
        for folder in fresh:
            try:
                os.chmod(folder, DIR_MODE)
            except OSError:
                pass
    if not os.path.isdir(path):
        raise RecordError("output location is not a folder")
    return path


def write_entry(folder, blob):
    target = os.path.join(folder, ENTRY_FILE)
    if os.path.isdir(target) and not os.path.islink(target):
        raise RecordError("a folder sits where entry.txt belongs")
    try:
        os.unlink(target)
    except FileNotFoundError:
        pass
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, FILE_MODE)
    try:
        try:
            os.fchmod(fd, FILE_MODE)
        except OSError:
            pass
        offset = 0
        while offset < len(blob):
            offset += os.write(fd, blob[offset:])
        os.fsync(fd)
    finally:
        os.close(fd)
    with open(target, "rb") as handle:
        if handle.read() != blob:
            raise RecordError("entry.txt does not match the record")
    return target


def main():
    blob = checked_bytes()
    chosen = os.environ.get(OUTPUT_ENV, "").strip()
    folder = prepare_folder(os.path.expanduser(chosen) if chosen else os.getcwd())
    target = write_entry(folder, blob)
    print("wrote %s (%d chars)" % (target, PINNED_CHARS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
