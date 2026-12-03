"""Stack proof renders into one before/after image (headless Blender).

    blender -b --factory-startup --python composite.py -- \
        before_eye.png after_eye.png before_top.png after_top.png out.png

Images come in BEFORE/AFTER pairs, one pair per row, top row first; any
number of rows. BEFORE is on the left. Also writes <out>_web.jpg, 1600 px
wide (LC_JPEG_QUALITY sets its quality, default 88). Uses Blender's bundled
numpy so no image library is needed.
"""

import os

import sys

import bpy
import numpy as np

GAP = 16


def load(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    return px.reshape(h, w, 4)  # row 0 is the bottom of the picture


def main(argv):
    *images, out = argv
    if len(images) < 2 or len(images) % 2:
        raise SystemExit("composite.py needs BEFORE/AFTER pairs and an output path")
    bg = np.array([0.07, 0.07, 0.08, 1.0], dtype=np.float32)

    def hcat(a, b):
        gap = np.tile(bg, (a.shape[0], GAP, 1))
        return np.concatenate([a, gap, b], axis=1)

    rows = [hcat(load(images[i]), load(images[i + 1])) for i in range(0, len(images), 2)]
    width = max(r.shape[1] for r in rows)
    rows = [np.concatenate([r, np.tile(bg, (r.shape[0], width - r.shape[1], 1))], axis=1)
            for r in rows]
    gap = np.tile(bg, (GAP, width, 1))
    parts = []
    for r in reversed(rows):  # bottom-up storage: the bottom row goes first
        parts += [r, gap]
    full = np.concatenate(parts[:-1], axis=0)
    h, w = full.shape[:2]
    img = bpy.data.images.new("composite", w, h, alpha=False, float_buffer=False)
    img.pixels.foreach_set(full.ravel())
    img.filepath_raw = out
    img.file_format = "PNG"
    img.save()
    print("composite %dx%d -> %s" % (w, h, out))
    # smaller JPEG for the README and social posts
    web = out.rsplit(".", 1)[0] + "_web.jpg"
    img.scale(1600, int(round(h * 1600.0 / w)))
    img.filepath_raw = web
    img.file_format = "JPEG"
    bpy.context.scene.render.image_settings.quality = int(os.environ.get("LC_JPEG_QUALITY", "88"))
    img.save()
    print("web copy -> %s" % web)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
