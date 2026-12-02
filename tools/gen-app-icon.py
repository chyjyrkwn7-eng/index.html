#!/usr/bin/env python3
"""Draw the Nova app icon and write it into index.html.

The icon before this was a detailed illustration - a gradient sphere with a
starburst, an orbiting moon and a small N - on a purple field, with rounded
corners baked into the image. It did not read as an iOS icon: too much detail
to survive 60pt, a colour family from nowhere in iOS, and no sense of a lit
surface. The baked corners were an outright bug, because iOS applies its own
mask on top and rounds an already-rounded image.

What replaces it follows what iOS system icons actually do:

  * FULL-BLEED SQUARE, no corner rounding and no transparency. iOS masks the
    icon itself; anything rounded here gets rounded twice.
  * One idea, readable at 60pt - the V from NOVA, nothing else.
  * The dark greys iOS uses for its own dark surfaces (systemGray5 #2C2C2E to
    systemGray6 #1C1C1E), so it sits among them rather than against them.
  * A lit surface, not a flat fill: a soft overhead highlight, a hairline of
    light along the top edge, a shadow under the glyph and a specular pass
    along its upper edges. Subtle - at icon size this reads as depth, and
    anything stronger reads as a sticker.

The V keeps Nova's own gradient (#FFD37A gold to #C23B7A magenta, the same
three stops as the wordmark and the hero sphere), because it is the one thing
that makes the icon Nova's rather than any dark app's.

    python3 tools/gen-app-icon.py --preview out/   # render only, touch nothing
    python3 tools/gen-app-icon.py                  # write into index.html
    python3 tools/gen-app-icon.py --variant white  # see --variant --help

Writes all three places the icon lives - the apple-touch-icon link, the
<link rel="icon"> favicon, and the icons inside the base64 manifest - because
they must never drift apart, and they did: an earlier pass updated two of the
three and left every browser tab showing the old artwork. The manifest is
decoded, edited as JSON and re-encoded, never hand-patched.
"""
import appsrc  # (384.158) index.html read whole, the app's code inline from app.js - tools/appsrc.py
import argparse
import base64
import io
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "index.html")

SS = 4                      # supersampling factor; drawn at 4x then reduced
BASE = 1024                 # master size
BRAND = ["#FFD37A", "#F5804D", "#C23B7A"]

# background top, background bottom, glyph stops, and the pixel grid - None
# for a smooth vector-style glyph, or (columns, rows, arm thickness) in cells
# for a pixel-art one. The pixel variants quantise the same V and the same
# ramp onto a coarse grid: crisp square cells, the ramp sampled once per
# cell, a one-cell drop shadow and a one-cell top highlight. "HD 8-bit" -
# the pixels are deliberate and large, not an artefact of a small render.
# The greys are CALIBRATED, not chosen. Claude's icon was photographed next
# to Nova's on the same Home Screen, and its background sampled down the
# middle of the tile: #2E2E2E at the top falling to #171718 at the bottom,
# dead neutral (R=G=B at every point) and a gentle 23-level slope.
#
# Nova's was wrong in three separate ways at once, all measurable: 16 levels
# too light at the top, a slope half again as steep (35 levels), and a
# consistent +2 blue tint that made the grey read cool against Claude's
# neutral. #323232 -> #141414 is what reproduces Claude's own measured curve
# once rendered; see tools/ calibration note in CLAUDE.md.
# (384 r13) RECALIBRATED FOR iOS 26's NEW DARK MODE. Madison, a Home Screen photo: "They updated the Apple dark mode, it's a
# different dark mode now. Update that." Sampled at the same fractions (.1/.25/.5/.75/.9 down the tile, clear of the glyphs)
# Claude, Canvas and Authenticator now all read 31 / 28 / 23 / 18 / 16 - neutral, about 15 levels darker at the top than the
# old dark icons and 7 at the bottom - while Nova read 46 / 42 / 34 / 27 / 23. #212121 -> #0E0E0E puts Nova's rendered curve
# on theirs (31.0 at .1, 16.0 at .9); still R=G=B. The previous calibration (Claude at #2E2E2E -> #171718) is above.
GREY_TOP, GREY_BOTTOM = "#212121", "#0E0E0E"

VARIANTS = {
    "brand":      (GREY_TOP, GREY_BOTTOM, BRAND, None),
    "white":      (GREY_TOP, GREY_BOTTOM, ["#FFFFFF", "#F2F2F7", "#D8D8DE"], None),
    "noir":       ("#1F1F1F", "#090909", BRAND, None),
    "pixel":      (GREY_TOP, GREY_BOTTOM, BRAND, True),
    "pixel-noir": ("#1F1F1F", "#090909", BRAND, True),
    "pixel-white": (GREY_TOP, GREY_BOTTOM, ["#FFFFFF", "#E8E8EE", "#BFBFC7"], True),
}

# Sizes written into the manifest. 180 is what iOS takes; Android and desktop
# browsers pick the larger ones, and a flat-ish icon costs very little at 512.
MANIFEST_SIZES = [180, 192, 512]

# BUILD 384: "Let's ensure when you book mark the page the new app icon is the
# book mark." A bookmark's icon is fetched by the browser's own icon service,
# which does not always read a data: URI out of the markup the way a tab does
# (the lesson launch/ and share/ already cost: a FETCHABLE PATH). So the
# favicon also ships as real files at the sizes desktop browsers and Android
# ask for - 16 and 32 for tabs, bookmark bars and Edge/Chrome's lists, 192
# for Android's and Samsung Internet's tiles - each with its own
# <link rel="icon" sizes> after the embedded one. Safari's bookmarks and
# Favorites take the apple-touch-icon (already a real file).
FAVICON_FILES = [(16, "favicon-16.png"), (32, "favicon-32.png"), (192, "icon-192.png")]
FAVICON_REV = "384"   # bumped with the art, so a browser holding the old one fetches again


def favicon_links():
    return "".join('\n<link rel="icon" type="image/png" sizes="%dx%d" href="share/%s?v=%s">' % (n, n, f, FAVICON_REV)
                   for n, f in FAVICON_FILES)

# THE ICON THE APP SHIPS. "pixel" since build 342 (share/icon-512.png is drawn
# from it too, by gen-share-card.py). The default was "brand", so running this
# with no --variant to add a size silently swapped every icon for a different
# one; it is the shipped art now.
SHIPPED_VARIANT = "pixel"


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def multi_stop(stops, t):
    """t in 0..1 across an evenly spaced list of hex stops."""
    cols = [hex_rgb(s) for s in stops]
    if len(cols) == 1:
        return cols[0]
    span = 1.0 / (len(cols) - 1)
    i = min(int(t / span), len(cols) - 2)
    return lerp(cols[i], cols[i + 1], (t - i * span) / span)


def vertical_gradient(size, top, bottom):
    img = Image.new("RGB", (1, size), 0)
    px = img.load()
    a, b = hex_rgb(top), hex_rgb(bottom)
    for y in range(size):
        px[0, y] = lerp(a, b, y / max(1, size - 1))
    return img.resize((size, size), Image.BICUBIC)


def diagonal_gradient(size, stops):
    """A linear gold-to-magenta ramp, top-left to bottom-right.

    Built small and scaled up rather than filled pixel by pixel: a linear
    gradient has no detail to lose, and the direct loop is 16 million Python
    iterations at the 4x working size, which is minutes per variant.
    """
    n = 256
    small = Image.new("RGB", (n, n), 0)
    px = small.load()
    for y in range(n):
        for x in range(n):
            # Weighted towards vertical. On an even diagonal only the
            # bottom-RIGHT corner of the box reaches the last stop, and a V
            # has no mass there - so the apex came out coral and the magenta
            # never appeared at all. Mostly-vertical puts gold along the top
            # edge and full magenta at the point, which is where the eye
            # lands, with enough lateral tilt to still read as lit.
            px[x, y] = multi_stop(stops, (0.26 * x + 0.74 * y) / (n - 1))
    return small.resize((size, size), Image.BICUBIC)


def v_polygon(size):
    """The V, as one closed polygon with parallel arms and a mitred apex."""
    L, R = 0.253 * size, 0.747 * size        # outer top corners
    T, B = 0.292 * size, 0.748 * size        # top edge, apex
    C = size / 2.0
    t = 0.120 * size                          # arm thickness, measured across
    d = (B - T) * t / (C - L)                 # apex inset, keeps arms parallel
    return [(L, T), (C, B), (R, T), (R - t, T), (C, B - d), (L + t, T)]


def v_bbox(size):
    pts = v_polygon(size)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def glyph_mask(size):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).polygon(v_polygon(size), fill=255)
    return m


# The V, built from one rule rather than typed out.
#
# Two earlier attempts failed in ways worth recording. Quantising the smooth
# polygon gave steps of uneven length - two cells here, three there - which
# is what a low-resolution RENDER looks like, not sprite work; real sprite
# work has rhythm, the same step and the same run all the way down. Typing
# the grid by hand then fixed the rhythm but put the taper off-centre by a
# cell, and the apex came out looking like a drip.
#
# Generating it guarantees both: every arm steps one cell across every two
# rows, and every row is symmetric about the centre column by construction.
# The arms run until their inner edges meet, then the outer edges carry on
# at the same slope into a single-cell point - which is exactly how the
# smooth V's mitred apex works, so the two variants are the same letter.
V_COLS, V_THICK, V_ROWS_PER_STEP = 19, 4, 2


def build_v_sprite(cols=V_COLS, thick=V_THICK, per_step=V_ROWS_PER_STEP):
    rows, k, mid = [], 0, (cols - 1) // 2
    while k <= mid:
        left_out, left_in = k, k + thick - 1
        right_in, right_out = cols - k - thick, cols - 1 - k
        line = ["."] * cols
        if left_in + 1 >= right_in:          # the arms have met
            for c in range(left_out, right_out + 1):
                line[c] = "X"
        else:
            for c in range(left_out, left_in + 1):
                line[c] = "X"
            for c in range(right_in, right_out + 1):
                line[c] = "X"
        for _ in range(per_step):
            rows.append("".join(line))
        k += 1
    # The apex is one cell; the doubled last step would make it a stub.
    return rows[:-(per_step - 1)] if per_step > 1 else rows


V_SPRITE = build_v_sprite()

# How many colours the ramp is reduced to. A continuous gradient across the
# cells is the other thing that stopped this reading as 8-bit: banding it is
# the whole look. Six is enough to keep gold-through-magenta legible and few
# enough that the bands are obvious on purpose.
PALETTE_STEPS = 6


def sprite_cells(sprite):
    return {(c, r) for r, line in enumerate(sprite)
            for c, ch in enumerate(line) if ch == "X"}


def draw_pixel_glyph(icon, size, stops, sprite=V_SPRITE):
    """Draw the V as crisp, uniform cells at the FINAL size.

    Not supersampled and reduced like the smooth glyph: reducing is what
    softens edges, and soft edges are the one thing pixel art cannot have.

    The cell size is a whole number of pixels, and the sprite is centred on
    whole pixels too. Deriving each cell's bounds by rounding instead let
    them come out 6px and 7px wide in the same icon, so the "grid" was
    visibly uneven - the single clearest tell that it was not real sprite
    work. A little empty margin is a fair price for every cell being square.
    """
    cols, rows = len(sprite[0]), len(sprite)
    cells = sprite_cells(sprite)

    cell = max(1, int(round(size * 0.60 / cols)))
    x0 = int(round((size - cell * cols) / 2.0))
    y0 = int(round((size - cell * rows) / 2.0 + size * 0.008))

    def box(c, r, dx=0, dy=0):
        left = x0 + (c + dx) * cell
        topy = y0 + (r + dy) * cell
        return [left, topy, left + cell - 1, topy + cell - 1]

    palette = [multi_stop(stops, i / (PALETTE_STEPS - 1)) for i in range(PALETTE_STEPS)]

    # No drop shadow. A one-cell offset put a dark block in every notch of
    # the staircase - inside the silhouette, technically correct for a
    # shadow and visually ruinous, because it broke each arm into a string
    # of separate beads instead of one stroke. The banded palette and the
    # run-edge shading below carry the form on their own.

    # Shading follows each ROW'S RUNS, not each cell's neighbours. Testing
    # "is there a cell above / below me" lights or darkens nearly every cell
    # on a staircase - every step has both - and the glyph came out speckled,
    # busier than the version it was meant to improve on. A run has exactly
    # one left edge and one right edge, so lighting the left of each and
    # shading the right gives a single consistent light direction and leaves
    # the middle of each arm flat, which is what makes it read as a surface.
    def runs_in(r):
        out, run = [], []
        for c in range(cols):
            if (c, r) in cells:
                run.append(c)
            elif run:
                out.append(run); run = []
        if run:
            out.append(run)
        return out

    # DEPTH (build 327 round 10): "I don't think the v has depth, it doesn't
    # look 3d it looks flat. Take any other Apple app and see how the stuff
    # on it looks 3d against the blackish background." What an iOS glyph
    # has that this one did not: it SITS on the tile (a soft shadow under
    # it, blurred - never the one-cell offset block recorded above, which put
    # a dark bead in every notch), it has THICKNESS (a darker face showing
    # under each step, a fraction of a cell deep, like a pressed key), its
    # upper edges catch the light, and its face is lit from above (a gloss
    # over the top half). The cells stay crisp and square; only light and
    # thickness are added.
    def band_of(r):
        return palette[min(PALETTE_STEPS - 1, int(r / rows * PALETTE_STEPS))]

    sil = Image.new("L", icon.size, 0)
    sd = ImageDraw.Draw(sil)
    for (c, r) in cells:
        sd.rectangle(box(c, r), fill=255)
    ext = max(1, int(round(cell * 0.30)))
    # the shadow on the tile: blurred, a little down, under glyph and extrusion
    shadow = sil.filter(ImageFilter.GaussianBlur(max(1, size * 0.022))).point(lambda v: int(v * 0.62))
    shadow = shadow.transform(shadow.size, Image.AFFINE, (1, 0, 0, 0, 1, -max(1, size * 0.026)))
    icon = Image.composite(Image.new("RGBA", icon.size, (0, 0, 0, 255)), icon, shadow)

    d = ImageDraw.Draw(icon)
    # the thickness: each cell's darker side face, showing below it
    for (c, r) in sorted(cells, key=lambda k: k[1]):
        side = lerp(band_of(r), (0, 0, 0), 0.48)
        b = box(c, r)
        d.rectangle([b[0], b[1] + ext, b[2], b[3] + ext], fill=side + (255,))
    for r in range(rows):
        base = band_of(r)
        for run in runs_in(r):
            for c in run:
                col = base
                if len(run) > 1 and c == run[0]:
                    col = lerp(base, (255, 255, 255), 0.20)
                elif len(run) > 1 and c == run[-1]:
                    col = lerp(base, (0, 0, 0), 0.20)
                d.rectangle(box(c, r), fill=col + (255,))
    # the lit upper edge: a cell with nothing above it catches the light
    lip = max(1, int(round(cell * 0.16)))
    for (c, r) in cells:
        if (c, r - 1) not in cells:
            b = box(c, r)
            d.rectangle([b[0], b[1], b[2], b[1] + lip - 1], fill=lerp(band_of(r), (255, 255, 255), 0.42) + (255,))
    # the face lit from above: a gloss over the glyph's top half, on the faces only
    face = Image.new("L", icon.size, 0)
    fd = ImageDraw.Draw(face)
    gy0, gy1 = y0, y0 + rows * cell
    for (c, r) in cells:
        b = box(c, r)
        t = (b[1] - gy0) / max(1, gy1 - gy0)
        a = int(52 * max(0.0, 1 - t / 0.55) ** 1.6)
        if a:
            fd.rectangle(b, fill=a)
    icon = Image.composite(Image.new("RGBA", icon.size, (255, 255, 255, 255)), icon, face)
    return icon


def render(variant, size=BASE):
    top, bottom, stops, grid = VARIANTS[variant]
    S = size * SS
    white = Image.new("RGBA", (S, S), (255, 255, 255, 255))
    black = Image.new("RGBA", (S, S), (0, 0, 0, 255))

    icon = vertical_gradient(S, top, bottom).convert("RGBA")

    # No overhead pool. There used to be a soft elliptical highlight here,
    # and measured against Claude it was adding about 18 levels at the top of
    # the tile and almost nothing at the bottom - which is exactly the "too
    # light, too steep" the grey was suffering from. iOS's own dark icons do
    # not have one: the plain top-to-bottom gradient IS the lighting, and
    # Claude's tile measures as a clean straight falloff with no pool in it.
    # The glyph's own banded shading carries the dimensionality instead.

    # Hairline of light along the very top edge. Kept, and kept subtle: it
    # sits above the top 1% so it does not touch the calibration, and most of
    # it disappears under the corner mask anyway.
    rim = Image.new("L", (S, S), 0)
    ImageDraw.Draw(rim).rectangle([0, 0, S, S * 0.008], fill=26)
    rim = rim.filter(ImageFilter.GaussianBlur(S * 0.005))
    icon = Image.composite(white, icon, rim)

    if grid:
        # Background only, reduced to the final size, then crisp cells on top.
        base = icon.convert("RGB").resize((size, size), Image.LANCZOS).convert("RGBA")
        return draw_pixel_glyph(base, size, stops).convert("RGB")

    mask = glyph_mask(S)

    # Contact shadow: tight and low, so the glyph sits on the surface rather
    # than floating over it with a halo.
    shadow = mask.filter(ImageFilter.GaussianBlur(S * 0.012)).point(lambda v: int(v * 0.34))
    shadow = shadow.transform(shadow.size, Image.AFFINE, (1, 0, 0, 0, 1, -S * 0.009))
    icon = Image.composite(black, icon, shadow)

    # The brand ramp is mapped across the GLYPH's own box, not the canvas.
    # Across the canvas the V only ever covered the middle of the ramp, so
    # it came out uniformly salmon with the gold and the magenta both off
    # the edges of the shape - the whole identity, missing.
    x0, y0, x1, y1 = v_bbox(S)
    bw, bh = int(round(x1 - x0)), int(round(y1 - y0))
    fill = Image.new("RGB", (S, S), hex_rgb(stops[0]))
    fill.paste(diagonal_gradient(max(bw, bh), stops).resize((bw, bh), Image.BICUBIC),
               (int(round(x0)), int(round(y0))))
    icon.paste(fill.convert("RGBA"), (0, 0), mask)

    # Light from above, on the glyph itself: a soft vertical falloff over its
    # top third, masked to the shape so it cannot spill onto the background.
    spec = Image.new("L", (S, S), 0)
    sd = ImageDraw.Draw(spec)
    band = (y1 - y0) * 0.55
    for i in range(int(band)):
        sd.rectangle([0, y0 + i, S, y0 + i + 1], fill=int(58 * (1 - i / band) ** 2))
    spec = Image.composite(spec, Image.new("L", (S, S), 0), mask)
    spec = spec.filter(ImageFilter.GaussianBlur(S * 0.004))
    icon = Image.composite(white, icon, spec)

    return icon.convert("RGB").resize((size, size), Image.LANCZOS)


def masked(img):
    """A preview only - what iOS will show once it applies its own mask.

    The shipped icon is a plain opaque square; the rounding is the system's
    job. This exists so the corners can be eyeballed without guessing, and
    so nobody is ever tempted to bake the corners in again (the icon this
    replaced had them baked in, and got rounded twice on device).
    Approximates the squircle with a large-radius rounded rectangle - close
    enough to judge, not the real superellipse.
    """
    if img.size[0] != img.size[1]:
        raise ValueError(f"masked() needs a square icon, got {img.size}")
    n = img.size[0]
    m = Image.new("L", (n * 4, n * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, n * 4 - 1, n * 4 - 1],
                                        radius=int(n * 4 * 0.2237), fill=255)
    m = m.resize((n, n), Image.LANCZOS)
    out = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    out.paste(img.convert("RGBA"), (0, 0), m)
    return out


def png_bytes(img):
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def data_uri(img):
    return "data:image/png;base64," + base64.b64encode(png_bytes(img)).decode("ascii")


def write_into_index(variant):
    master = render(variant, BASE)
    src = io.open(INDEX, encoding="utf-8").read()

    # BUILD 342: the apple-touch-icon is a REAL FILE, not a data: URI. Safari
    # fetches the touch icon itself when someone adds the app to the Home
    # Screen, and the embedded copy was not being used (the new icon never
    # arrived); the manifest and the favicon stay embedded.
    apple_img = master.resize((180, 180), Image.LANCZOS)
    os.makedirs(os.path.join(ROOT, "share"), exist_ok=True)
    apple_img.save(os.path.join(ROOT, "share", "apple-touch-icon.png"), optimize=True)
    apple = ""
    new_src = src
    if not re.search(r'<link rel="apple-touch-icon"[^>]*share/apple-touch-icon\.png', src):
        sys.exit("the apple-touch-icon link is not the share/apple-touch-icon.png file")

    # The browser-tab favicon. A separate <link rel="icon"> that is easy to
    # forget and was: the first pass of this script updated apple-touch-icon
    # and the manifest and left this one still serving the OLD artwork, so
    # every Safari and Chrome tab kept showing the icon that had just been
    # replaced. Rendered at 64 rather than handed the 180: a tab draws this
    # at 16-32pt, and downscaling once here with a good filter is sharper
    # than leaving the browser to do it from four times the size.
    favicon = data_uri(master.resize((64, 64), Image.LANCZOS))
    new_src, n = re.subn(r'(<link rel="icon" href=")[^"]+(")',
                         lambda m: m.group(1) + favicon + m.group(2), new_src, count=1)
    if not n:
        sys.exit("could not find the favicon link in index.html")
    # (384) the same art as real files, for bookmarks, and their links right after the embedded one
    for size, name in FAVICON_FILES:
        master.resize((size, size), Image.LANCZOS).save(os.path.join(ROOT, "share", name), optimize=True)
    new_src = re.sub(r'\n<link rel="icon" type="image/png" sizes="\d+x\d+" href="share/(?:favicon-\d+|icon-192)\.png\?v=[^"]*">', "", new_src)
    m = re.search(r'<link rel="icon" href="[^"]+">', new_src)
    new_src = new_src[:m.end()] + favicon_links() + new_src[m.end():]

    m = re.search(r'(href="data:application/manifest\+json;base64,)([^"]+)(")', new_src)
    if not m:
        sys.exit("could not find the manifest link in index.html")
    manifest = json.loads(base64.b64decode(m.group(2)))
    manifest["icons"] = []
    for size in MANIFEST_SIZES:
        uri = data_uri(master.resize((size, size), Image.LANCZOS))
        manifest["icons"].append({"src": uri, "sizes": f"{size}x{size}",
                                  "type": "image/png", "purpose": "any"})
    # One maskable copy. The V sits inside the middle 45% of the canvas, well
    # within the safe circle Android crops to, so the same art works as-is.
    manifest["icons"].append({"src": data_uri(master.resize((512, 512), Image.LANCZOS)),
                              "sizes": "512x512", "type": "image/png", "purpose": "maskable"})
    encoded = base64.b64encode(json.dumps(manifest, separators=(",", ":")).encode()).decode()
    new_src = new_src[:m.start(2)] + encoded + new_src[m.end(2):]

    io.open(INDEX, "w", encoding="utf-8").write(new_src)
    total = len(favicon) + sum(len(i["src"]) for i in manifest["icons"])
    print(f"wrote the {variant} icon: apple-touch-icon file at 180, favicon at 64, "
          f"manifest at {MANIFEST_SIZES} plus a 512 maskable ({total/1024:.0f} KB of data URIs)")


def pixels(img):
    """getdata() is deprecated in Pillow 11 and gone in 14; the replacement
    does not exist in older versions. Take whichever is there."""
    getter = getattr(img, "get_flattened_data", None) or img.getdata
    return list(getter())


def check():
    """Confirm the icon has not drifted between the three places it lives.

    Exists because it did. The first version of this script wrote the
    apple-touch-icon and the manifest but not the <link rel="icon">, so every
    browser tab went on serving the previous artwork while the Home Screen
    showed the new one - and nothing anywhere would have said so.
    """
    src = io.open(INDEX, encoding="utf-8").read()
    found = {}
    apple_path = os.path.join(ROOT, "share", "apple-touch-icon.png")
    if not os.path.exists(apple_path) or not re.search(r'<link rel="apple-touch-icon"[^>]*share/apple-touch-icon\.png', src):
        print("MISSING: the apple-touch-icon file or its link")
        return 1
    found["apple-touch-icon"] = Image.open(apple_path).convert("RGB")
    for label, pattern in (
            ("favicon", r'<link rel="icon" href="data:image/png;base64,([^"]+)"'),):
        m = re.search(pattern, src)
        if not m:
            print(f"MISSING: no {label} link in index.html")
            return 1
        found[label] = Image.open(io.BytesIO(base64.b64decode(m.group(1)))).convert("RGB")
    m = re.search(r'href="data:application/manifest\+json;base64,([^"]+)"', src)
    manifest = json.loads(base64.b64decode(m.group(1)))
    for i in manifest.get("icons", []):
        found[f"manifest {i['sizes']} {i['purpose']}"] = Image.open(
            io.BytesIO(base64.b64decode(i["src"].split(",")[1]))).convert("RGB")
    # (384) the real-file favicons for bookmarks: present, linked with their size, the right size, the same art
    for size, name in FAVICON_FILES:
        path = os.path.join(ROOT, "share", name)
        link = '<link rel="icon" type="image/png" sizes="%dx%d" href="share/%s?v=' % (size, size, name)
        if not os.path.exists(path) or link not in src:
            print(f"MISSING: share/{name} or its <link rel=\"icon\" sizes=\"{size}x{size}\">")
            return 1
        img = Image.open(path)
        if img.size != (size, size):
            print(f"WRONG SIZE: share/{name} is {img.size}, expected {size}x{size}")
            return 1
        found[f"share/{name}"] = img.convert("RGB")
    share512 = os.path.join(ROOT, "share", "icon-512.png")
    if os.path.exists(share512):
        found["share/icon-512.png"] = Image.open(share512).convert("RGB")

    n = 64
    ref = None
    problems = []
    for label, img in found.items():
        small = img.resize((n, n), Image.LANCZOS)
        if img.mode != "RGB":
            problems.append(f"{label} is {img.mode}, not opaque RGB")
        if ref is None:
            ref, ref_label, ref_full = small, label, img
            continue
        # a favicon smaller than the comparison size is compared at its own size (16px blown up to 64 is only blur)
        k = min(n, img.size[0])
        a_img = ref if k == n else ref_full.resize((k, k), Image.LANCZOS)
        b_img = small if k == n else img
        d = sum(abs(a - b) for p, q in zip(pixels(a_img), pixels(b_img))
                for a, b in zip(p, q)) / (k * k * 3)
        if d > 1.5:
            problems.append(f"{label} does not match {ref_label} (mean channel difference {d:.1f})")

    if problems:
        for p in problems:
            print("DRIFT:", p)
        return 1
    print(f"all {len(found)} icon assets carry the same art, all opaque RGB")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default=SHIPPED_VARIANT, choices=sorted(VARIANTS),
                    help="pixel: the shipped icon (default since 384). brand: Nova's gold-to-magenta V. "
                         "white: a monochrome V. noir: the same V on near-black.")
    ap.add_argument("--preview", metavar="DIR",
                    help="render every variant to DIR and leave index.html alone")
    ap.add_argument("--check", action="store_true",
                    help="verify all three places carry the same art; exit 1 if not")
    args = ap.parse_args()

    if args.check:
        sys.exit(check())

    if args.preview:
        os.makedirs(args.preview, exist_ok=True)
        for name in sorted(VARIANTS):
            img = render(name, BASE)
            img.save(os.path.join(args.preview, f"icon_{name}_1024.png"))
            img.resize((180, 180), Image.LANCZOS).save(
                os.path.join(args.preview, f"icon_{name}_180.png"))
            masked(img).save(os.path.join(args.preview, f"icon_{name}_masked.png"))
            print(f"{name}: {os.path.join(args.preview, f'icon_{name}_1024.png')}")
        return

    write_into_index(args.variant)


if __name__ == "__main__":
    main()
