"""Original motion study. All projection, orbital motion and artwork are procedural."""
from functools import lru_cache
from math import sin, cos, pi
from random import Random
from PIL import Image, ImageDraw, ImageOps

TAU = 2*pi
INK = "#101623"
PAPER = "#fff3d8"
FIRE = "#ff4a2c"
POOL = Random(241)
SWARM = [(POOL.gauss(0, 1), POOL.gauss(0, 1), POOL.random(), POOL.random()) for _ in range(245)]
OPEN = {"arena": (0, 1.55), "gather": (1.55, 2.22), "launch": (2.22, 4.44),
        "approach": (4.44, 6.67), "contact": (6.67, 8.89), "reverse": (8.89, 11.56),
        "miss": (11.56, 12.53), "alone": (12.53, 12.8)}


@lru_cache(maxsize=4)
def gradient(size, top, bottom):
    return ImageOps.colorize(Image.linear_gradient("L"), top, bottom).resize(size)


def circle(pen, x, y, r, color, line=None, width=1):
    pen.ellipse((x-r, y-r, x+r, y+r), fill=color, outline=line, width=max(1, int(width)))


def ring(pen, x, y, r, color, width=1):
    circle(pen, x, y, r, None, color, width)


def disk(pen, x, y, r, angle, accent, pale=PAPER, dark=INK):
    def point(a, k):
        return x+r*k*cos(a), y+r*k*sin(a)
    circle(pen, x, y, r, dark, pale, r*.012)
    ring(pen, x, y, r*.94, accent, r*.02)
    for i in range(60):
        a = TAU*i/60+angle*.23
        pen.line((point(a, .83 if i%5 == 0 else .88), point(a, .90)), pale, max(1, round(r*.009)))
    for i in range(10):
        a = TAU*i/10+angle
        pen.polygon([point(a, .79), point(a+.54, .79), point(a+1.36, .33),
                     point(a+.86, .35)], fill=accent if i%3 else pale)
    circle(pen, x, y, r*.37, dark, pale, r*.015)
    circle(pen, x, y, r*.255, accent)
    circle(pen, x, y, r*.144, dark)
    circle(pen, x-r*.067, y-r*.067, r*.04, pale)


def runway(size, t):
    w, h = size
    d = min(size)
    p = gradient(size, "#7ba9c3", "#ffefcc").copy()
    pen = ImageDraw.Draw(p)
    speed = min(1, t/6.67)
    reverse = t >= 8.89
    x = w*.5 + d*(-.16 + .07*speed if not reverse else -.08*max(0, (11.8-t)/2.91))
    y = h*.545
    sun = d*(.165-.045*speed)
    circle(pen, x, y-sun*.69, sun, "#ffefd2")
    for i, col in enumerate(("#b0c5c8", "#809cac", "#475f75")):
        mountain = [(0, y), (w, y)]
        for j in range(61):
            k = 1-j/60
            z = .037*sin(19*k+2*i+t*.12) + .027*sin(49*k-i) + .016*cos(112*k)
            mountain.append((k*w, min(y, y-d*(z+(.5-i*.13)*abs(k-x/w)+.018))))
        pen.polygon(mountain, fill=col)
    pen.rectangle((0, y, w, h), fill="#f1ddbc")
    for i in range(-20, 21):
        pen.line((x, y, w*.5+i*d*.205, h), fill="#a89889", width=max(1, int(d*.0016)))
    for j in range(22):
        z = 1+(j-t*.88)%22
        yy = y+(h-y)/z
        pen.line((0, yy, w, yy), fill="#ad9c89", width=max(1, round(d*.003/z)))
    for side in (-1, 1):
        for j in range(13, 0, -1):
            z = 1/(j+1-(t*.55)%1)
            xx, yy = x+side*d*.75*z, y+d*.41*z
            thickness = d*.04*z
            pen.polygon([(xx, yy), (xx+thickness, yy), (xx+thickness, yy-d*.26*z),
                         (xx, yy-d*.29*z)], fill=INK)
            pen.line((xx, yy-d*.29*z, xx+thickness, yy-d*.26*z), PAPER, max(1, int(d*.007*z)))
    r = d*(.033+.031*speed + .018*max(t-10, 0))
    cy = y-d*.064+sin(t*3)*d*.005
    pen.ellipse((x-r, y+d*.024, x+r, y+d*.034), fill="#766c65")
    ring(pen, x, cy, r*1.34, PAPER, d*.002)
    disk(pen, x, cy, r, t*.44, FIRE)
    if t < 1.55 or t > 12.53:
        return p
    darts = []
    for i, (a, b, lag, hue) in enumerate(SWARM):
        if reverse:
            if i < 9:
                z = (t-11.16-.39*lag)/.92
                if not 0 <= z < 1:
                    continue
                side = 1 if i%3 else -1
                scale = (1-z)**2
                dx = side*(r/d+.012+.115*lag+.62*scale)
                dy = .05*b+.18*a*scale
                length = .08+.40*(1-z)
                tx, ty = side*d*length, d*length*.34*a
            else:
                z = (t-8.89)/2.67*1.38-.38*lag
                if not 0 < z < 1:
                    continue
                scale = (1-z)**2
                side = 1 if a > -.65 else -1
                dx = side*(.055+.045*abs(a))+(a*.28+.52)*scale
                dy = b*(.032+.36*scale)-.018
                length = .35+scale
                tx, ty = dx*d*length, dy*d*length
                if dx*dx+dy*dy < (r/d*1.12)**2:
                    continue
            xx, yy = x+d*dx, cy+d*dy
        else:
            age = (t-2.22)/5.78
            z = max(0, age*1.45-lag*.48)
            if z >= 1.16 or t < 2.22 and lag > (t-1.55)/.67:
                continue
            scale = z**2
            spread = .025+.29*scale
            xx = x+d*(.64*scale+a*spread)
            yy = cy+d*(-.16-.145*sin(z*pi)+.27*scale+b*spread*.80)
            tx = -d*(.012+.24*scale)*(.8+a*.34)
            ty = -d*(.006+.22*scale)*(-.38*cos(z*pi)+.45*z+b*.36)
        darts.append((scale, xx, yy, tx, ty, hue))
    for s, xx, yy, tx, ty, hue in sorted(darts):
        col = "#a52e22" if hue > .42 else INK
        thick = max(1, int(d*(.002+.008*s)))
        pen.line((xx, yy, xx+tx, yy+ty), col, thick)
        pen.line((xx+tx*.72, yy+ty*.72, xx+tx, yy+ty), FIRE, thick)
        if s > .23:
            pen.line((xx, yy, xx+tx*.24, yy+ty*.24), PAPER, max(1, thick//2))
    if 6.67 <= t < 7.28:
        for a, b, lag, _ in SWARM[:90]:
            f = (t-6.67)*2.2+lag*.2
            pen.line((w*.68+a*d*f, h*.52+b*d*f, w*.68+a*d*(f+.07), h*.52+b*d*(f+.07)),
                     PAPER, max(1, round(d*.004)))
    return p


def eclipse(size, name, u):
    w, h = size
    d = min(size)
    angle = .22*u
    top, bottom, accent = "#0a0f26", "#2a5b87", "#7bdcef"
    x, y, r = w*.5, h*.49, d*.29
    if name in ("witness", "echo"):
        x, y, r = w*.53, h*.448, d*(.17+.023*u)
        top, bottom, accent = "#070d1f", "#576684", FIRE
    elif name in ("detail", "eyes", "spiral"):
        r = d*(.73+.23*u)
        accent = FIRE
        angle = (2.2 if name == "spiral" else .45)*u
    elif name in ("portrait", "amber"):
        x, y = w*.64, h*.62
        r = d*(.39+.034*u)
        top, bottom, accent = "#290f1b", "#ff8150", "#fa6736"
    elif name in ("orbit", "punch"):
        r = d*((.14 if name == "orbit" else .32)+.05*u)
    elif name in ("split", "return"):
        r = d*(.38+.06*u)
        top, bottom, accent = "#291851", "#b59bfc", "#a393ff"
    elif name == "horizon":
        r = d*(.07+.05*u)
        top, bottom, accent = "#1a1120", "#ff6632", FIRE
    elif name == "hero":
        top, bottom, accent = "#1b0935", "#ff3376", "#ff468b"
        r = d*(.23-.045*u)
    elif name == "outline":
        top, bottom, accent = "#ffb477", PAPER, "#ad4227"
        r = d*(.45-.055*u)
        x, y = w*.45, h*.61
    image = gradient(size, top, bottom).copy()
    pen = ImageDraw.Draw(image)
    for i, (a, b, lag, hue) in enumerate(SWARM[:155]):
        xx = w*lag
        yy = h*((hue+u*.034*(1+abs(a)))%1)
        pen.line((xx, yy, xx-d*.001, yy+d*(.003+abs(b)*.011)), bottom if i%3 else PAPER)
    if name in ("split", "return", "hero", "horizon"):
        if name != "hero":
            pen.rectangle((w*.5, 0, w, h), fill=INK)
        if name == "horizon":
            pen.rectangle((0, h*.69, w, h), fill="#240f1a")
        for i in range(37):
            a = TAU*i/37+u*.15
            length = d*(.45+.17*sin(a*7))
            pen.line((x, y, x+cos(a)*length, y+sin(a)*length), accent, max(1, int(d*.003)))
        pen.line((0, y, w, y), PAPER, max(1, round(d*.005)))
    for i in (1.18, 1.25, 1.65, 2.32):
        ring(pen, x, y, r*i, accent, d*.0016)
    if name in ("orbit", "punch", "hero", "horizon"):
        for j in range(12):
            a = TAU*j/12 + u*.68
            circle(pen, x+cos(a)*r*1.65, y+sin(a)*r*1.65, d*(.009+.003*sin(a)), PAPER)
    if name == "outline":
        disk(pen, x, y, r, angle, accent, INK, PAPER)
    else:
        disk(pen, x, y, r, angle, accent)
    if name in ("witness", "echo"):
        x2, y2, r2 = w*.5-d*(.59+.037*u), h*.8, d*.49
        disk(pen, x2, y2, r2, -.32, "#23364e", "#69768a", "#060b18")
        ring(pen, x2, y2, r2*1.018, accent, d*.005)
    return image


def draw_demo(size, name, u):
    factor = 2 if max(size) <= 640 else 1
    full = tuple(v*factor for v in size)
    if name in OPEN:
        a, b = OPEN[name]
        image = runway(full, a+u*(b-a))
    else:
        image = eclipse(full, name, u)
    return image.resize(size, Image.Resampling.LANCZOS) if factor > 1 else image
