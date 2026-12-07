"""Entry point for the make.fun sandbox (Python 3.13, standard library only).

Copies the pre-rendered judge sheet (keyframes.jpg — 8 stills of the
60-second video, made from video.mp4 with the brief's exact ffmpeg
commands) to /output/entry.png and prints that path.
"""

import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "keyframes.jpg")

out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
os.makedirs(out_dir, exist_ok=True)
out = os.path.join(out_dir, "entry.png")
shutil.copyfile(SRC, out)
print(out)
