"""Stack the four proof renders into one before/after image (headless Blender).

    blender -b --factory-startup --python composite.py -- \
        before_eye.png after_eye.png before_top.png after_top.png out.png

Layout: BEFORE on the left, AFTER on the right; eye view on top, plan below.
Uses Blender's bundled numpy so no image library is needed.
"""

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
    be, ae, bt, at, out = argv
    eb, ea, tb, ta = load(be), load(ae), load(bt), load(at)
    bg = np.array([0.07, 0.07, 0.08, 1.0], dtype=np.float32)

    def hcat(a, b):
        gap = np.tile(bg, (a.shape[0], GAP, 1))
        return np.concatenate([a, gap, b], axis=1)

    top_row = hcat(eb, ea)
    bottom_row = hcat(tb, ta)
    width = max(top_row.shape[1], bottom_row.shape[1])
    gap = np.tile(bg, (GAP, width, 1))
    # bottom-up storage: the bottom row goes first
    full = np.concatenate([bottom_row, gap, top_row], axis=0)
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
    bpy.context.scene.render.image_settings.quality = 88
    img.save()
    print("web copy -> %s" % web)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
