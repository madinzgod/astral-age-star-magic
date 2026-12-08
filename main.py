#!/usr/bin/env python3
"""Entry for make.fun's "Astral Age Sprint: One Minute of Star Magic" bounty.

The video (video.mp4, made by make_video.py) was rendered before entry; this
program is what the grader runs: it copies the still sheet keyframes.jpg to
/output/entry.png and prints that path.
"""

import os
import shutil


def main() -> None:
    out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet = os.path.join(os.path.dirname(os.path.abspath(__file__)), "keyframes.jpg")
    shutil.copyfile(sheet, out)
    print(out)


if __name__ == "__main__":
    main()
