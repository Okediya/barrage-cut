"""Transitions use incoming footage on the first frame of the incoming shot."""
from functools import lru_cache
import math
from PIL import Image, ImageChops, ImageDraw, ImageOps


def ease(t):
    t = max(0, min(1, t))
    return t*t*(3-2*t)


@lru_cache(maxsize=3)
def glow(size):
    return ImageOps.colorize(Image.radial_gradient("L"), "#ffffff", "#b1acc1").resize(size)


def flash(image, amount):
    return Image.blend(image, glow(image.size), min(1, max(0, amount)))


def tile(canvas, source, x, y, w, h):
    w, h = max(1, int(w)), max(1, int(h))
    window = ImageOps.fit(source, (w, h), method=Image.Resampling.BILINEAR)
    canvas.paste(window, (int(x-w/2), int(y-h/2)))


def transition(old, new, cut, u, center, soft):
    w, h = new.size
    d = min(w, h)
    cx, cy = (round(a*b) for a, b in zip(center, (w, h)))
    if u >= 1 or cut == "hard":
        return new
    if cut in ("flare", "dissolve"):
        if soft or cut == "dissolve":
            return Image.blend(old, new, ease(u))
        return flash(new, 1-ease(u))
    if cut in ("tiles", "rise"):
        v = ease(u/.51)
        canvas = old.copy()
        if cut == "tiles":
            for i, (dx, dy) in enumerate(((-.15, .13), (.14, -.11), (0, 0))):
                if u*10 >= i:
                    tile(canvas, new, cx+d*dx, cy+d*dy, d*(.25+.40*v), d*(.21+.26*v))
        else:
            tile(canvas, new, cx, h*(1.27-.77*v), w*(.6+.31*v), h*.78)
        if soft:
            return Image.blend(canvas, new, ease((u-.30)/.60))
        if u < .44:
            return flash(canvas, ease((u-.29)/.15))
        return flash(new, 1-ease((u-.44)/.56))
    if cut == "column":
        width = max(2, round(w*(.10+.90*ease(u))))
        x = round(center[0]*(w-width))
        canvas = old.copy()
        canvas.paste(new.crop((x, 0, x+width, h)), (x, 0))
        return canvas
    if cut == "square":
        canvas = old.copy()
        v = ease(u)
        side = d*(.27+.73*v)
        tile(canvas, new, cx+(w/2-cx)*v, cy+(h/2-cy)*v, side+(w-d)*v, side+(h-d)*v)
        return canvas
    mask = Image.new("L", (w, h))
    pen = ImageDraw.Draw(mask)
    r = math.hypot(max(cx, w-cx), max(cy, h-cy))
    if cut == "spokes":
        for start in range(0, 360, 45):
            angle = start+90*u
            pen.pieslice((cx-r, cy-r, cx+r, cy+r), angle, angle+45*ease(u), fill=255)
        return Image.composite(new, old, mask)
    if cut == "portal":
        v = ease(u)
        radius = d*.042 + r*v
        z = 1+v*1.8
        magnified = old.resize((w, h), Image.Resampling.BILINEAR,
                               box=(cx-cx/z, cy-cy/z, cx+(w-cx)/z, cy+(h-cy)/z))
        pen.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), fill=255)
        return Image.composite(new, magnified, mask)
    if cut == "iris":
        radius = r*(1-ease(u))
        pen.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), fill=255)
        return Image.composite(old if soft else flash(old, ease(u*2.8)), new, mask)
    raise ValueError(f"Unknown transition {cut}")


@lru_cache(maxsize=3)
def vignette(size):
    mask = Image.radial_gradient("L").point(lambda x: round(255-48*(x/255)**3))
    return mask.resize(size).convert("RGB")


def finish(frame, index, rate, soft):
    w, h = frame.size
    image = ImageChops.multiply(frame, vignette(frame.size))
    n = int(index*30/rate)
    if not soft and n % 37 in (4, 5, 22):
        for k in range(3):
            y = int((n*71+k*17)%997/997*h)
            bar = image.crop((0, y, w, min(h, y+max(1, h//(190+k*85)))))
            image.paste(ImageChops.offset(bar, int(w*(.04 if k == 1 else -.018)), 0), (0, y))
    return image
