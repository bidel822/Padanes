"""Tavole texture dei personaggi vivi (giocatori e sopravvissuti di Villa Angeli), dipinte da codice.

  python tools/tavole_personaggi.py [chiavi...]

Stesso schema delle tavole zombi (testa fronte/profilo/retro, busto fronte/retro, pantaloni
fronte/retro, braccia, scarpa) e stesso formato di regioni.json, cosi' tools/atlas.py le proietta
sui modelli a parti rigide di tools/umanoidi.py. Le proporzioni seguono le misure dei modelli:
  variante 'casco'  -> corpo dei giocatori (kind='mask'): casco + maschera antigas, tuta;
  variante 'viso'   -> corpo con testa scoperta (come gli zombi): zone sicure e NPC.
Uscite in art/texture_personaggi/:
  tavole/<chiave>.png   tavola con didascalie, da guardare
  pronte/<chiave>.png   texture 1024 px col vuoto riempito (quella che va sul modello)
  regioni.json          riquadri e ruoli
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tavole import pad  # noqa: E402

DST = os.path.normpath(os.path.join(HERE, '..', 'art', 'texture_personaggi'))
K = 2                      # si dipinge a 2048 e si riduce a 1024
W = 1024 * K
BG = (138, 138, 140)
FONT = 'C:/Windows/Fonts/arialbd.ttf'

# riquadri (in pixel della tavola 1024) e ruoli: stesso ordine per tutte le tavole
BOXES = [
    [150, 90, 350, 320],    # 0 testa fronte
    [400, 90, 660, 320],    # 1 testa profilo
    [710, 90, 910, 320],    # 2 testa retro
    [60, 380, 490, 650],    # 3 busto fronte
    [534, 380, 964, 650],   # 4 busto retro
    [80, 700, 260, 1000],   # 5 pantaloni fronte
    [300, 700, 480, 1000],  # 6 pantaloni retro
    [540, 700, 612, 1000],  # 7 braccio destro
    [632, 700, 704, 1000],  # 8 braccio sinistro
    [744, 760, 974, 870],   # 9 scarpa
]
ROLES = {'head_f': 0, 'head_p': 1, 'head_b': 2, 'torso_f': 3, 'torso_b': 4, 'pants_f': 5, 'pants_b': 6,
         'arms': [7, 8], 'shoe': 9}
LABELS = ['TESTA - FRONTE', 'TESTA - PROFILO', 'TESTA - RETRO', 'BUSTO - FRONTE', 'BUSTO - RETRO',
          'PANTALONI - FRONTE', 'PANTALONI - RETRO', 'BRACCIO D', 'BRACCIO S', 'SCARPE']

# ingombri dei gruppi nei modelli (metri, relativi al perno: testa, schiena, bacino)
HEAD = {'casco': dict(z=(-0.12, 0.16), y=0.125, x=(-0.16, 0.18)),
        'viso': dict(z=(-0.13, 0.125), y=0.095, x=(-0.09, 0.11))}
TORSO = dict(z=(-0.04, 0.5), y=0.2)
PANTS = {'casco': (-0.87, 0.0), 'viso': (-0.87, 0.06)}
RNG = np.random.default_rng(7)


def hexc(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def dark(c, f=0.6):
    return tuple(int(x * f) for x in c)


def light(c, f=0.35):
    return mix(c, (255, 255, 255), f)


# ------------------------------------------------------------------ proiezioni (come atlas._fit)
class Reg:
    """Da coordinate del modello (orizzontale h, verticale z, metri) a pixel della tavola grande."""

    def __init__(self, box, zlo, zhi, hlo, hhi, sign=1):
        x0, y0, x1, y1 = box
        s = (y1 - y0) / (zhi - zlo)
        if (hhi - hlo) * s > (x1 - x0):
            s = (x1 - x0) / (hhi - hlo)
        self.s, self.cx, self.c, self.y1, self.lo, self.sign = s, (x0 + x1) / 2, (hlo + hhi) / 2, y1, zlo, sign
        self.box = box

    def P(self, h, z):
        return ((self.cx + (h - self.c) * self.s * self.sign) * K, (self.y1 - (z - self.lo) * self.s) * K)

    def L(self, m):
        return m * self.s * K

    def ell(self, h, z, rh, rz):
        x, y = self.P(h, z)
        return [x - self.L(rh), y - self.L(rz), x + self.L(rh), y + self.L(rz)]

    def poly(self, pts):
        return [self.P(h, z) for h, z in pts]


class Fill:
    """Riquadri senza proporzioni (braccia e scarpa): u, v in 0..1, v=0 in basso."""

    def __init__(self, box):
        self.box = box

    def P(self, u, v):
        x0, y0, x1, y1 = self.box
        return ((x0 + u * (x1 - x0)) * K, (y1 - v * (y1 - y0)) * K)

    def L(self, f):
        return f * (self.box[2] - self.box[0]) * K

    def rect(self, u0, v0, u1, v1):
        a, b = self.P(u0, v1), self.P(u1, v0)
        return [a[0], a[1], b[0], b[1]]

    def poly(self, pts):
        return [self.P(u, v) for u, v in pts]


# ------------------------------------------------------------------ tela
FINE = ndi.gaussian_filter(RNG.normal(0, 1, (W, W)), 0.8)
FINE /= FINE.std()
BLOT = ndi.gaussian_filter(RNG.normal(0, 1, (W, W)), 22)
BLOT /= BLOT.std()
WEAVE = (np.sin(np.arange(W) * 2.1)[None, :] * np.sin(np.arange(W) * 2.1)[:, None])


class Canvas:
    def __init__(self):
        self.img = np.zeros((W, W, 3), np.float32)
        self.img[:] = np.array(BG, np.float32) / 255
        self.lab = np.zeros((W, W), np.int32)
        self.fg = np.zeros((W, W), bool)
        self.n = 0
        self.lines = np.zeros((W, W), bool)

    # forme -> maschere
    @staticmethod
    def _m(draw_fn):
        im = Image.new('L', (W, W), 0)
        draw_fn(ImageDraw.Draw(im))
        return np.asarray(im) > 127

    def m_poly(self, pts):
        return self._m(lambda d: d.polygon([tuple(p) for p in pts], fill=255))

    @staticmethod
    def _bb(bb):
        x0, y0, x1, y1 = bb
        return [min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)]

    def m_ell(self, bb):
        bb = self._bb(bb)
        return self._m(lambda d: d.ellipse(bb, fill=255))

    def m_rect(self, bb, r=0):
        bb = self._bb(bb)
        return self._m(lambda d: d.rounded_rectangle(bb, radius=r, fill=255))

    def m_line(self, pts, w):
        return self._m(lambda d: d.line([tuple(p) for p in pts], fill=255, width=max(1, int(w)), joint='curve'))

    def m_text(self, xy, text, size, anchor='mm'):
        f = ImageFont.truetype(FONT, int(size))
        return self._m(lambda d: d.text(xy, text, fill=255, font=f, anchor=anchor))

    # pittura
    def put(self, m, col, noise=0.05, edge=0.35, er=10, grain=0.0, blot=0.03, outline=True, fg=True, shade=0.12,
            weave=0.0, clip=None):
        if clip is not None:
            m = m & clip
        if not m.any():
            return m
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sub = m[y0:y1, x0:x1]
        c = np.array(col, np.float32) / 255
        f = np.ones(sub.shape, np.float32)
        if edge:
            d = ndi.distance_transform_edt(np.pad(sub, 1))[1:-1, 1:-1]
            f *= 1 - edge * np.exp(-d / (er * K))
        if shade:
            vv = (np.arange(y1 - y0)[:, None] / max(1, y1 - y0 - 1)) - 0.5
            uu = (np.arange(x1 - x0)[None, :] / max(1, x1 - x0 - 1)) - 0.5
            f *= 1 - shade * vv - shade * 0.5 * uu
        f *= 1 + noise * FINE[y0:y1, x0:x1] + blot * BLOT[y0:y1, x0:x1] + weave * WEAVE[y0:y1, x0:x1]
        px = np.clip(c[None, None, :] * f[..., None], 0, 1)
        if grain:
            px = np.clip(px * (1 - grain * np.clip(BLOT[y0:y1, x0:x1, None] - 0.8, 0, 2)), 0, 1)
        reg = self.img[y0:y1, x0:x1]
        reg[sub] = px[sub]
        if outline:
            self.n += 1
            self.lab[y0:y1, x0:x1][sub] = self.n
        if fg:
            self.fg |= m
        return m

    def tint(self, m, col, a=0.5):
        """Velatura (sporco, macchie, ombre) senza cambiare i contorni."""
        c = np.array(col, np.float32) / 255
        self.img[m] = self.img[m] * (1 - a) + c * a

    def line(self, pts, col, w=2, a=1.0):
        m = self.m_line(pts, w * K)
        self.tint(m, col, a)
        return m

    def stitch(self, pts, col, w=1.2, dash=6):
        """Cucitura tratteggiata."""
        segs = []
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            L = math.hypot(bx - ax, by - ay)
            n = max(1, int(L / (dash * K)))
            for i in range(0, n, 2):
                t0, t1 = i / n, min(1, (i + 1) / n)
                segs.append([(ax + (bx - ax) * t0, ay + (by - ay) * t0), (ax + (bx - ax) * t1, ay + (by - ay) * t1)])
        for s in segs:
            self.line(s, col, w, 0.8)

    def text(self, xy, text, size, col, outline_col=None, a=1.0):
        m = self.m_text(xy, text, size)
        if outline_col is not None:
            self.tint(ndi.binary_dilation(m, iterations=K * 2) & ~m, outline_col, a)
        self.tint(m, col, a)
        return m

    def finish_outlines(self, strength=0.72):
        L = self.lab
        e = np.zeros_like(L, bool)
        e[:-1] |= (L[:-1] != L[1:]) & (L[:-1] > 0)
        e[1:] |= (L[:-1] != L[1:]) & (L[1:] > 0)
        e[:, :-1] |= (L[:, :-1] != L[:, 1:]) & (L[:, :-1] > 0)
        e[:, 1:] |= (L[:, :-1] != L[:, 1:]) & (L[:, 1:] > 0)
        e = ndi.binary_dilation(e, iterations=1) & self.fg
        self.img[e] *= (1 - strength)


# ------------------------------------------------------------------ pezzi comuni
def grime(cv, clip, amt=0.2, col=(60, 50, 35), thr=1.4):
    m = clip & (BLOT > thr)
    cv.tint(m, col, amt)
    m2 = clip & (BLOT < -1.6)
    cv.tint(m2, (230, 220, 200), amt * 0.25)


def emblem(cv, cx, cy, r, base, accent):
    """Toppa tonda del rifugio: pioppo della Bassa su campo, bordo cucito."""
    cv.put(cv.m_ell([cx - r, cy - r, cx + r, cy + r]), accent, edge=0.2, er=4)
    r2 = r * 0.8
    disk = cv.m_ell([cx - r2, cy - r2, cx + r2, cy + r2])
    cv.put(disk, dark(base, 0.55), edge=0.15, er=4, outline=False)
    # orizzonte e pioppo
    cv.tint(disk & cv.m_rect([cx - r2, cy + r2 * 0.25, cx + r2, cy + r2]), mix(accent, (40, 90, 40), 0.6), 0.9)
    cv.tint(cv.m_ell([cx - r2 * 0.18, cy - r2 * 0.75, cx + r2 * 0.18, cy + r2 * 0.3]), accent, 1.0)
    cv.line([(cx, cy + r2 * 0.25), (cx, cy + r2 * 0.55)], dark(accent, 0.5), 2.5)
    cv.stitch([(cx - r * 0.95, cy), (cx, cy - r * 0.95), (cx + r * 0.95, cy), (cx, cy + r * 0.95), (cx - r * 0.95, cy)], dark(accent, 0.5), 1, 3)


# ------------------------------------------------------------------ teste
def head_casco(cv, D):
    """Casco rigido + maschera antigas a pieno viso (modello: Cappuccio + Maschera)."""
    hb = HEAD['casco']
    shell, acc, rub = D['shell'], D['accent'], D['rubber']
    for i, side in enumerate(('f', 'p', 'b')):
        box = BOXES[i]
        if side == 'p':
            R = Reg(box, *hb['z'], *hb['x'])
        else:
            R = Reg(box, *hb['z'], -hb['y'], hb['y'], sign=1 if side == 'f' else -1)
        full = cv.m_rect([box[0] * K, box[1] * K, box[2] * K, box[3] * K])
        if side == 'f':
            # calotta dietro, poi maschera
            helm = cv.put(cv.m_ell(R.ell(0, 0.02, 0.128, 0.142)), shell, edge=0.45, er=18, blot=0.05)
            cv.put(cv.m_rect([R.P(-0.04, 0.165)[0], R.P(0, 0.165)[1], R.P(0.04, 0)[0], R.P(0, 0.1)[1]]), acc, clip=helm, edge=0.2)
            # visiera/bordo
            cv.put(cv.m_poly(R.poly([(-0.125, 0.11), (0.125, 0.11), (0.115, 0.085), (-0.115, 0.085)])), dark(shell, 0.55), edge=0.2, er=4)
            # lampada frontale
            cv.put(cv.m_rect(R.ell(0, 0.135, 0.03, 0.017), r=6 * K), (70, 70, 74), edge=0.3, er=3)
            cv.put(cv.m_ell(R.ell(0, 0.135, 0.019, 0.011)), (255, 244, 190), edge=0.1, er=2, noise=0.01)
            # maschera di gomma
            mask = cv.put(cv.m_poly(R.poly([(-0.1, 0.09), (0.1, 0.09), (0.106, 0.03), (0.09, -0.05), (0.06, -0.105),
                                            (-0.06, -0.105), (-0.09, -0.05), (-0.106, 0.03)])), rub, edge=0.5, er=12, noise=0.07)
            for sy in (-0.048, 0.048):
                cv.put(cv.m_ell(R.ell(sy, 0.025, 0.045, 0.045)), (110, 112, 104), edge=0.4, er=4)
                g = cv.put(cv.m_ell(R.ell(sy, 0.025, 0.034, 0.034)), D['lens_dark'], edge=0.3, er=6, noise=0.02)
                cv.tint(g & cv.m_ell(R.ell(sy - 0.012, 0.04, 0.012, 0.009)), (255, 255, 255), 0.6)
            cv.put(cv.m_ell(R.ell(0, -0.07, 0.048, 0.044)), (78, 84, 70), edge=0.45, er=8)
            for k in range(5):
                a = k * math.pi / 2.5
                cv.put(cv.m_ell(R.ell(0.024 * math.cos(a), -0.07 + 0.022 * math.sin(a), 0.006, 0.006)), (30, 30, 30), outline=False, edge=0)
            cv.put(cv.m_ell(R.ell(0, -0.07, 0.012, 0.012)), (30, 30, 30), outline=False, edge=0)
            # cinghie laterali
            for sy in (-1, 1):
                cv.put(cv.m_poly(R.poly([(sy * 0.098, 0.06), (sy * 0.127, 0.07), (sy * 0.127, 0.035), (sy * 0.1, 0.02)])), (40, 38, 36), edge=0.2)
            grime(cv, helm & ~mask, 0.25)
        elif side == 'p':
            helm = cv.put(cv.m_ell(R.ell(-0.03, 0.02, 0.132, 0.142)), shell, edge=0.45, er=18)
            cv.put(cv.m_poly(R.poly([(-0.16, 0.06), (-0.03, 0.165), (0.0, 0.165), (-0.15, 0.03)])), acc, clip=helm, edge=0.15)
            cv.put(cv.m_poly(R.poly([(0.1, 0.11), (0.13, 0.11), (0.12, 0.085), (0.09, 0.085)])), dark(shell, 0.55), edge=0.2)
            # cuffia/orecchio
            cv.put(cv.m_ell(R.ell(-0.035, 0.0, 0.05, 0.055)), dark(shell, 0.7), edge=0.45, er=8)
            cv.put(cv.m_ell(R.ell(-0.035, 0.0, 0.028, 0.03)), (60, 60, 64), edge=0.3, er=4)
            # maschera di lato
            mask = cv.put(cv.m_poly(R.poly([(0.03, 0.1), (0.14, 0.1), (0.185, 0.06), (0.18, -0.02), (0.14, -0.1),
                                            (0.06, -0.112), (0.02, -0.06)])), rub, edge=0.5, er=10, noise=0.07)
            cv.put(cv.m_poly(R.poly([(0.125, 0.065), (0.18, 0.06), (0.18, -0.01), (0.125, -0.005)])), (110, 112, 104), edge=0.3)
            cv.put(cv.m_poly(R.poly([(0.135, -0.04), (0.2, -0.085), (0.175, -0.13), (0.11, -0.09)])), (78, 84, 70), edge=0.4, er=6)
            cv.put(cv.m_poly(R.poly([(-0.035, 0.03), (0.035, 0.06), (0.035, 0.035), (-0.035, 0.0)])), (40, 38, 36), edge=0.2)
            grime(cv, helm & ~mask, 0.25)
        else:
            helm = cv.put(cv.m_ell(R.ell(0, 0.02, 0.128, 0.142)), shell, edge=0.45, er=18)
            cv.put(cv.m_rect([R.P(-0.04, 0)[0], R.P(0, 0.165)[1], R.P(0.04, 0)[0], R.P(0, -0.05)[1]]), acc, clip=helm, edge=0.2)
            # cinghie della maschera che si incrociano dietro
            for sy in (-1, 1):
                cv.put(cv.m_poly(R.poly([(sy * 0.125, 0.06), (sy * 0.02, -0.02), (sy * 0.02, -0.05), (sy * 0.125, 0.03)])), (40, 38, 36), edge=0.2)
            cv.put(cv.m_rect(R.ell(0, -0.035, 0.03, 0.02), r=3 * K), (150, 150, 140), edge=0.3)
            cv.text(R.P(0, 0.09), D['num'], R.L(0.05), (240, 236, 220), dark(shell, 0.4))
            # collo della tuta sotto
            cv.put(cv.m_rect([R.P(-0.07, 0)[0], R.P(0, -0.09)[1], R.P(0.07, 0)[0], R.P(0, -0.125)[1]]), D['suit'], edge=0.3)
            grime(cv, helm, 0.25)


def hair_color(D):
    return D.get('hair', (70, 45, 30))


def head_viso(cv, D):
    """Testa scoperta (modello: Testa + Mascella + Collo, come gli zombi)."""
    hb = HEAD['viso']
    skin = D['skin']
    hair = hair_color(D)
    hs = D.get('hair_style', 'corti')
    for i, side in enumerate(('f', 'p', 'b')):
        box = BOXES[i]
        if side == 'p':
            R = Reg(box, *hb['z'], *hb['x'])
        else:
            R = Reg(box, *hb['z'], -hb['y'], hb['y'], sign=1 if side == 'f' else -1)
        sk = dict(edge=0.35, er=14, noise=0.025, blot=0.03)
        if D.get('hat') == 'velo':
            veil = D.get('veil', (28, 28, 38))
            vp = dict(edge=0.35, er=12, noise=0.05)
            if side == 'f':
                cv.put(cv.m_poly(R.poly([(-0.112, -0.135), (-0.114, 0.06), (-0.07, 0.135), (0.07, 0.135), (0.114, 0.06), (0.112, -0.135)])), veil, **vp)
            elif side == 'p':
                cv.put(cv.m_poly(R.poly([(-0.13, -0.135), (-0.12, 0.08), (-0.05, 0.14), (0.05, 0.135), (0.0, -0.135)])), veil, **vp)
        if side == 'p':
            neck = cv.put(cv.m_rect([R.P(-0.05, 0)[0], R.P(0, -0.02)[1], R.P(0.045, 0)[0], R.P(0, -0.135)[1]]), dark(skin, 0.85), **sk)
            if D.get('collar'):
                cv.put(cv.m_poly(R.poly([(-0.06, -0.09), (0.05, -0.1), (0.055, -0.135), (-0.06, -0.135)])), D['collar'], edge=0.3)
            headm = cv.put(cv.m_ell(R.ell(0.01, 0.01, 0.1, 0.115)) | cv.m_ell(R.ell(0.045, -0.07, 0.068, 0.05)), skin, **sk)
            cv.put(cv.m_poly(R.poly([(0.1, 0.005), (0.122, -0.03), (0.104, -0.04)])), skin, edge=0.15, er=3, outline=False)  # naso
            cv.line([R.P(0.1, 0.005), R.P(0.122, -0.03), R.P(0.104, -0.04)], dark(skin, 0.6), 1.6)
            # occhio, sopracciglio, bocca, orecchio
            cv.put(cv.m_ell(R.ell(0.088, 0.025, 0.012, 0.012)), (245, 245, 240), edge=0.1, er=2)
            cv.put(cv.m_ell(R.ell(0.094, 0.025, 0.006, 0.009)), D.get('eyes', (70, 50, 35)), edge=0, outline=False)
            cv.line([R.P(0.07, 0.05), R.P(0.105, 0.048)], D.get('brow', dark(hair, 0.8)), 3)
            cv.line([R.P(0.08, -0.068), R.P(0.103, -0.062)], dark(D.get('lips', mix(skin, (160, 60, 60), 0.4)), 0.8), 2.2)
            ear = cv.put(cv.m_ell(R.ell(-0.005, 0.0, 0.022, 0.032)), dark(skin, 0.9), edge=0.4, er=4)
            cv.line([R.P(-0.003, 0.018), R.P(-0.012, 0.0), R.P(-0.003, -0.018)], dark(skin, 0.6), 1.5)
            cv.tint(cv.m_ell(R.ell(0.06, -0.025, 0.025, 0.018)), (220, 110, 100), D.get('blush', 0.18))
        else:
            neck = cv.put(cv.m_rect([R.P(-0.048, 0)[0], R.P(0, -0.02)[1], R.P(0.048, 0)[0], R.P(0, -0.135)[1]]), dark(skin, 0.85), **sk)
            if D.get('collar'):
                cv.put(cv.m_poly(R.poly([(-0.095, -0.135), (-0.05, -0.095), (0, -0.115), (0.05, -0.095), (0.095, -0.135)])), D['collar'], edge=0.3)
            for sy in (-1, 1):
                cv.put(cv.m_ell(R.ell(sy * 0.094, 0.0, 0.018, 0.03)), dark(skin, 0.9), edge=0.4, er=4)
            headm = cv.put(cv.m_ell(R.ell(0, 0.01, 0.095, 0.115)) | cv.m_ell(R.ell(0, -0.07, 0.07, 0.05)), skin, **sk)
            if side == 'f':
                for sy in (-0.036, 0.036):
                    cv.put(cv.m_ell(R.ell(sy, 0.025, 0.017, 0.011)), (245, 245, 240), edge=0.1, er=2)
                    cv.put(cv.m_ell(R.ell(sy, 0.025, 0.0085, 0.0095)), D.get('eyes', (70, 50, 35)), edge=0.05, er=2, outline=False)
                    cv.put(cv.m_ell(R.ell(sy, 0.025, 0.004, 0.004)), (15, 12, 10), edge=0, outline=False)
                    cv.tint(cv.m_ell(R.ell(sy + 0.004, 0.029, 0.0025, 0.0025)), (255, 255, 255), 0.9)
                    cv.line([R.P(sy - 0.017 * (1 if sy < 0 else -1) * -1, 0.012 + 0.03), R.P(sy + 0.02 * (1 if sy > 0 else -1), 0.046)],
                            D.get('brow', dark(hair, 0.8)), 3)
                    cv.tint(cv.m_ell(R.ell(sy * 1.35, -0.025, 0.02, 0.014)), (220, 110, 100), D.get('blush', 0.18))
                cv.line([R.P(0, 0.012), R.P(0.006, -0.03), R.P(-0.006, -0.036)], dark(skin, 0.7), 2)
                lips = D.get('lips', mix(skin, (160, 60, 60), 0.35))
                cv.put(cv.m_ell(R.ell(0, -0.064, 0.024, 0.008)), lips, edge=0.25, er=2, outline=False)
                cv.line([R.P(-0.024, -0.064), R.P(0.024, -0.064)], dark(lips, 0.55), 1.6)
                if D.get('glasses'):
                    for sy in (-0.036, 0.036):
                        cv.line([R.P(sy - 0.024, 0.04), R.P(sy + 0.024, 0.04), R.P(sy + 0.024, 0.01), R.P(sy - 0.024, 0.01), R.P(sy - 0.024, 0.04)], D['glasses'], 2.2)
                    cv.line([R.P(-0.012, 0.03), R.P(0.012, 0.03)], D['glasses'], 2.2)
        # capelli e barba (sopra la pelle)
        hair_paint(cv, R, side, hs, hair, D, headm)
        if D.get('moustache'):
            col = D['moustache']
            if side == 'f':
                cv.put(cv.m_poly(R.poly([(-0.04, -0.05), (0, -0.042), (0.04, -0.05), (0.045, -0.062), (0, -0.054), (-0.045, -0.062)])), col, edge=0.2, er=3)
            elif side == 'p':
                cv.put(cv.m_poly(R.poly([(0.08, -0.044), (0.115, -0.046), (0.11, -0.058), (0.08, -0.058)])), col, edge=0.2, er=3)
        if D.get('beard'):
            col = D['beard']
            if side == 'f':
                b = cv.m_ell(R.ell(0, -0.07, 0.074, 0.055)) & ~cv.m_ell(R.ell(0, -0.058, 0.03, 0.014))
                b &= ~cv.m_rect([0, 0, W, R.P(0, -0.035)[1]])
                cv.tint(b, col, 0.75)
            elif side == 'p':
                b = cv.m_ell(R.ell(0.04, -0.07, 0.07, 0.052)) & ~cv.m_rect([0, 0, W, R.P(0, -0.04)[1]])
                cv.tint(b, col, 0.75)
        if D.get('hat'):
            hat_paint(cv, R, side, D['hat'], D)


def hair_paint(cv, R, side, hs, hair, D, headm):
    hp = dict(edge=0.3, er=10, noise=0.06, weave=0.0)
    hl = light(hair, 0.18)
    if hs == 'calvo':
        return
    if hs != 'lati':
        # calotta: la cima della testa si proietta dal profilo (normali verso l'alto)
        if side == 'p':
            cv.put(cv.m_ell(R.ell(0.01, 0.01, 0.104, 0.12)) & cv.m_rect([0, 0, R.P(0.075, 0)[0], R.P(0, 0.06)[1]]), hair, **hp)
        elif side == 'f':
            cv.put(cv.m_ell(R.ell(0, 0.01, 0.099, 0.12)) & cv.m_rect([0, 0, W, R.P(0, 0.1)[1]]), hair, **hp)
    if side == 'f':
        if hs == 'corti':
            cv.put(cv.m_poly(R.poly([(-0.1, 0.02), (-0.09, 0.09), (-0.04, 0.13), (0.03, 0.132), (0.09, 0.1), (0.1, 0.02),
                                     (0.085, 0.06), (0.05, 0.075), (0.02, 0.06), (-0.02, 0.078), (-0.06, 0.066), (-0.085, 0.055)])), hair, **hp)
        elif hs == 'caschetto':
            cv.put(cv.m_poly(R.poly([(-0.105, -0.06), (-0.11, 0.06), (-0.06, 0.13), (0.06, 0.13), (0.11, 0.06), (0.105, -0.06),
                                     (0.08, -0.06), (0.085, 0.04), (0.04, 0.075), (-0.03, 0.065), (-0.085, 0.04), (-0.08, -0.06)])), hair, **hp)
        elif hs == 'crocchia':  # capelli raccolti, crocchia in alto
            cv.put(cv.m_ell(R.ell(0, 0.135, 0.045, 0.03)), hair, **hp)
            cv.put(cv.m_poly(R.poly([(-0.098, 0.0), (-0.09, 0.08), (-0.04, 0.125), (0.04, 0.125), (0.09, 0.08), (0.098, 0.0),
                                     (0.08, 0.05), (0.0, 0.085), (-0.08, 0.05)])), hair, **hp)
        elif hs == 'ricci':
            for k in range(26):
                a = math.pi * (k / 25)
                r = 0.105 + 0.012 * math.sin(k * 2.3)
                cv.put(cv.m_ell(R.ell(-math.cos(a) * r, 0.03 + math.sin(a) * r * 1.05, 0.03, 0.03)), mix(hair, hl, (k % 3) / 3), **hp)
            for sy in (-1, 1):
                for k in range(4):
                    cv.put(cv.m_ell(R.ell(sy * (0.1 + 0.006 * k), 0.0 - 0.03 * k, 0.026, 0.026)), hair, **hp)
        elif hs == 'lati':  # calvo sopra, capelli ai lati
            for sy in (-1, 1):
                cv.put(cv.m_ell(R.ell(sy * 0.088, 0.02, 0.022, 0.05)), hair, **hp)
        elif hs == 'coda':
            cv.put(cv.m_poly(R.poly([(-0.1, 0.0), (-0.095, 0.085), (-0.04, 0.13), (0.04, 0.13), (0.095, 0.085), (0.1, 0.0),
                                     (0.08, 0.055), (0.03, 0.08), (0.0, 0.06), (-0.05, 0.08), (-0.085, 0.05)])), hair, **hp)
    elif side == 'p':
        if hs in ('corti', 'coda'):
            cv.put(cv.m_poly(R.poly([(-0.09, -0.02), (-0.1, 0.05), (-0.06, 0.115), (0.01, 0.135), (0.07, 0.115), (0.1, 0.065),
                                     (0.06, 0.08), (0.02, 0.06), (0.01, 0.02), (-0.03, 0.03), (-0.05, -0.04)])), hair, **hp)
            if hs == 'coda':
                cv.put(cv.m_poly(R.poly([(-0.09, 0.07), (-0.13, 0.04), (-0.15, -0.05), (-0.12, -0.08), (-0.1, 0.0), (-0.08, 0.03)])), hair, **hp)
                cv.put(cv.m_ell(R.ell(-0.095, 0.06, 0.012, 0.016)), D.get('accent', (200, 60, 120)), edge=0.2)
        elif hs == 'caschetto':
            cv.put(cv.m_poly(R.poly([(-0.1, -0.07), (-0.11, 0.05), (-0.06, 0.12), (0.02, 0.135), (0.08, 0.11), (0.105, 0.06),
                                     (0.06, 0.075), (0.02, 0.05), (0.0, -0.07)])), hair, **hp)
        elif hs == 'crocchia':
            cv.put(cv.m_ell(R.ell(-0.06, 0.11, 0.04, 0.035)), hair, **hp)
            cv.put(cv.m_poly(R.poly([(-0.09, -0.02), (-0.1, 0.05), (-0.06, 0.115), (0.01, 0.13), (0.07, 0.115), (0.1, 0.065),
                                     (0.05, 0.075), (0.01, 0.04), (-0.04, -0.03)])), hair, **hp)
        elif hs == 'ricci':
            for k in range(30):
                a = math.pi * (0.1 + 1.3 * k / 29)
                cv.put(cv.m_ell(R.ell(-0.01 - math.cos(a) * 0.1, 0.02 + math.sin(a) * 0.115, 0.032, 0.032)), mix(hair, hl, (k % 3) / 3), **hp)
        elif hs == 'lati':
            cv.put(cv.m_poly(R.poly([(-0.09, -0.04), (-0.1, 0.04), (-0.07, 0.06), (-0.03, 0.03), (-0.02, -0.03)])), hair, **hp)
    else:
        if hs == 'lati':
            cv.put(cv.m_poly(R.poly([(-0.095, -0.06), (-0.1, 0.03), (0.1, 0.03), (0.095, -0.06), (0.05, -0.085), (-0.05, -0.085)])), hair, **hp)
        elif hs == 'ricci':
            for k in range(40):
                a = 2 * math.pi * k / 40
                rr = 0.06 + 0.045 * ((k * 7) % 5) / 5
                cv.put(cv.m_ell(R.ell(math.cos(a) * rr, 0.03 + math.sin(a) * rr, 0.033, 0.033)), mix(hair, hl, (k % 3) / 3), **hp)
        else:
            low = {'corti': -0.06, 'coda': -0.05, 'caschetto': -0.075, 'crocchia': -0.05}[hs]
            m = cv.put(cv.m_ell(R.ell(0, 0.02, 0.1, 0.12)) & ~cv.m_rect([0, R.P(0, low)[1], W, W]), hair, **hp)
            for k in range(-4, 5):
                cv.line([R.P(k * 0.02, 0.12), R.P(k * 0.024, low + 0.01)], dark(hair, 0.75), 1.4, 0.6)
            if hs == 'crocchia':
                cv.put(cv.m_ell(R.ell(0, 0.1, 0.045, 0.04)), hair, **hp)
                cv.line([R.P(-0.03, 0.1), R.P(0.03, 0.115)], (190, 170, 120), 2)
            if hs == 'coda':
                cv.put(cv.m_poly(R.poly([(-0.022, 0.05), (0.022, 0.05), (0.016, -0.1), (-0.016, -0.1)])), hair, **hp)
                cv.put(cv.m_rect(R.ell(0, 0.05, 0.026, 0.01)), D.get('accent', (200, 60, 120)), edge=0.2)


def hat_paint(cv, R, side, hat, D):
    col = D.get('hat_col', (90, 90, 90))
    hp = dict(edge=0.35, er=10, noise=0.06)
    if hat == 'coppola':
        if side == 'f':
            cv.put(cv.m_poly(R.poly([(-0.105, 0.06), (-0.1, 0.11), (-0.04, 0.14), (0.05, 0.14), (0.1, 0.11), (0.105, 0.06)])), col, weave=0.12, **hp)
            cv.put(cv.m_poly(R.poly([(-0.09, 0.07), (0.09, 0.07), (0.075, 0.045), (-0.075, 0.045)])), dark(col, 0.7), **hp)
        elif side == 'p':
            cv.put(cv.m_poly(R.poly([(-0.1, 0.05), (-0.08, 0.12), (0.0, 0.145), (0.08, 0.125), (0.1, 0.075), (0.15, 0.055), (0.1, 0.045)])), col, weave=0.12, **hp)
        else:
            cv.put(cv.m_poly(R.poly([(-0.105, 0.05), (-0.1, 0.11), (-0.04, 0.14), (0.04, 0.14), (0.1, 0.11), (0.105, 0.05)])), col, weave=0.12, **hp)
    elif hat == 'berretto':  # berretto con visiera (cacciatore)
        if side == 'f':
            cv.put(cv.m_ell(R.ell(0, 0.075, 0.102, 0.065)) & ~cv.m_rect([0, R.P(0, 0.06)[1], W, W]), col, **hp)
            cv.put(cv.m_poly(R.poly([(-0.09, 0.07), (0.09, 0.07), (0.075, 0.04), (-0.075, 0.04)])), dark(col, 0.65), **hp)
        elif side == 'p':
            cv.put(cv.m_ell(R.ell(0.0, 0.075, 0.104, 0.065)) & ~cv.m_rect([0, R.P(0, 0.06)[1], W, W]), col, **hp)
            cv.put(cv.m_poly(R.poly([(0.08, 0.075), (0.16, 0.06), (0.15, 0.048), (0.08, 0.058)])), dark(col, 0.65), **hp)
        else:
            cv.put(cv.m_ell(R.ell(0, 0.075, 0.102, 0.065)) & ~cv.m_rect([0, R.P(0, 0.05)[1], W, W]), col, **hp)
            cv.put(cv.m_rect(R.ell(0, 0.055, 0.03, 0.008)), dark(col, 0.6), edge=0.2)
    elif hat == 'bustina':  # cappello bianco da casaro
        if side in ('f', 'b'):
            cv.put(cv.m_poly(R.poly([(-0.1, 0.06), (-0.1, 0.1), (-0.05, 0.16), (0.05, 0.16), (0.1, 0.1), (0.1, 0.06)])), col, **hp)
            cv.line([R.P(-0.1, 0.075), R.P(0.1, 0.075)], dark(col, 0.75), 2)
        else:
            cv.put(cv.m_poly(R.poly([(-0.1, 0.05), (-0.09, 0.15), (0.09, 0.15), (0.105, 0.06)])), col, **hp)
            cv.line([R.P(-0.1, 0.065), R.P(0.105, 0.075)], dark(col, 0.75), 2)
    elif hat == 'velo':  # suora: velo nero sopra, fascia e soggolo bianchi attorno al viso
        veil = D.get('veil', (28, 28, 38))
        white = (238, 238, 232)
        vp = dict(edge=0.3, er=10, noise=0.05)
        above = lambda z: cv.m_rect([0, 0, W, R.P(0, z)[1]])  # noqa: E731
        below = lambda z: cv.m_rect([0, R.P(0, z)[1], W, W])  # noqa: E731
        if side == 'f':
            outer = cv.m_ell(R.ell(0, 0.005, 0.104, 0.128))
            face = cv.m_ell(R.ell(0, -0.012, 0.074, 0.098))
            cv.put(outer & above(0.098), veil, **vp)
            cv.put(outer & below(0.098) & above(0.066), white, edge=0.25, er=5)
            cv.put(outer & ~face & below(0.066), white, edge=0.25, er=5)
            cv.put(cv.m_rect([R.P(-0.095, 0)[0], R.P(0, -0.095)[1], R.P(0.095, 0)[0], R.P(0, -0.135)[1]]), white, edge=0.25, er=5)
        elif side == 'p':
            outer = cv.m_ell(R.ell(0.01, 0.01, 0.108, 0.125))
            back = cv.m_rect([0, 0, R.P(-0.005, 0)[0], W])
            cv.put(outer & (above(0.098) | back), veil, **vp)
            band = outer & ~back & below(0.098)
            face = cv.m_ell(R.ell(0.075, -0.015, 0.06, 0.095)) & above(-0.095)
            cv.put(band & ~face, white, edge=0.25, er=5)
            cv.put(cv.m_rect([R.P(-0.005, 0)[0], R.P(0, -0.09)[1], R.P(0.07, 0)[0], R.P(0, -0.135)[1]]), white, edge=0.25, er=5)
        else:
            cv.put(cv.m_poly(R.poly([(-0.115, -0.135), (-0.112, 0.06), (-0.07, 0.135), (0.07, 0.135), (0.112, 0.06), (0.115, -0.135)])), veil, **hp)
            for k in (-0.05, 0.0, 0.05):
                cv.line([R.P(k, 0.1), R.P(k * 1.3, -0.13)], dark(veil, 0.6), 1.6, 0.8)
    elif hat == 'fascia':  # fascia per capelli (giocatore 2)
        acc = D['accent']
        if side in ('f', 'b'):
            cv.put(cv.m_poly(R.poly([(-0.1, 0.07), (0.1, 0.07), (0.1, 0.09), (-0.1, 0.09)])) & cv.m_ell(R.ell(0, 0.01, 0.106, 0.125)), acc, edge=0.2, er=3)
        else:
            cv.put(cv.m_poly(R.poly([(-0.095, 0.06), (0.07, 0.1), (0.075, 0.115), (-0.09, 0.08)])), acc, edge=0.2, er=3)


# ------------------------------------------------------------------ busto
def torso_shape(R, extra=0.012):
    """Sagoma del busto (anelli del loft 'Busto') + deltoidi e braccia (metri relativi alla schiena)."""
    rings = [(-0.04, 0.165), (0.1, 0.155), (0.28, 0.19), (0.42, 0.2), (0.5, 0.09)]
    right = [(ry + extra, z) for z, ry in rings]
    left = [(-ry - extra, z) for z, ry in reversed(rings)]
    return R.poly(right + left)


def sleeve_shapes(R):
    out = []
    for sy in (-1, 1):
        out.append(('delt', R.ell(sy * 0.2, 0.42, 0.075, 0.075)))
        out.append(('arm', R.poly([(sy * 0.14, 0.42), (sy * 0.265, 0.42), (sy * 0.255, 0.1), (sy * 0.145, 0.1)])))
    return out


def torso(cv, D, side):
    box = BOXES[3 if side == 'f' else 4]
    R = Reg(box, *TORSO['z'], -TORSO['y'], TORSO['y'], sign=1 if side == 'f' else -1)
    st = D['torso_style']
    base = D['suit']
    acc = D.get('accent', base)
    sleeve = D.get('sleeve', base)
    fab = dict(edge=0.4, er=22, noise=0.05, blot=0.035, weave=D.get('weave', 0.04))
    # maniche (dietro al busto)
    for kind, sh in sleeve_shapes(R):
        if kind == 'delt':
            cv.put(cv.m_ell(sh), sleeve, **fab)
        else:
            cv.put(cv.m_poly(sh), sleeve, **fab)
    body = cv.put(cv.m_poly(torso_shape(R)), base, **fab)
    sl_all = np.zeros_like(body)
    for kind, sh in sleeve_shapes(R):
        sl_all |= cv.m_ell(sh) if kind == 'delt' else cv.m_poly(sh)
    sl_all &= ~body
    if st == 'tuta':
        # fascia sulle spalle (sprone), zip, tasche, toppa
        yoke = cv.m_poly(R.poly([(-0.22, 0.5), (0.22, 0.5), (0.22, 0.4), (0.06, 0.36), (-0.06, 0.36), (-0.22, 0.4)]))
        cv.put(yoke & (body | sl_all), acc, edge=0.3, er=14, noise=0.05, blot=0.05)
        cv.stitch([R.P(-0.22, 0.4), R.P(-0.06, 0.36), R.P(0.06, 0.36), R.P(0.22, 0.4)], dark(acc, 0.55))
        for sy in (-1, 1):
            cv.put(cv.m_poly(R.poly([(sy * 0.145, 0.3), (sy * 0.265, 0.3), (sy * 0.263, 0.26), (sy * 0.147, 0.26)])), acc, edge=0.25, er=6)
        if side == 'f':
            cv.put(cv.m_poly(R.poly([(-0.07, 0.5), (0.0, 0.43), (0.07, 0.5), (0.05, 0.52), (0.0, 0.47), (-0.05, 0.52)])), dark(base, 0.75), edge=0.3)
            cv.put(cv.m_rect([R.P(-0.012, 0)[0], R.P(0, 0.45)[1], R.P(0.012, 0)[0], R.P(0, -0.04)[1]]), dark(base, 0.62), edge=0.2, er=3)
            z = 0.44
            while z > -0.03:
                cv.tint(cv.m_rect([R.P(-0.008, 0)[0], R.P(0, z)[1], R.P(0.008, 0)[0], R.P(0, z - 0.006)[1]]), (190, 190, 180), 0.8)
                z -= 0.014
            cv.put(cv.m_rect([R.P(-0.01, 0)[0], R.P(0, 0.43)[1], R.P(0.01, 0)[0], R.P(0, 0.39)[1]], r=2 * K), (200, 200, 190), edge=0.3)
            for sy in (-1, 1):
                pk = cv.put(cv.m_rect([R.P(sy * 0.05, 0)[0] if sy > 0 else R.P(sy * 0.15, 0)[0], R.P(0, 0.31)[1],
                                       R.P(sy * 0.15, 0)[0] if sy > 0 else R.P(sy * 0.05, 0)[0], R.P(0, 0.2)[1]], r=3 * K), base, edge=0.25, er=6)
                cv.put(cv.m_rect([R.P(sy * 0.046, 0)[0] if sy > 0 else R.P(sy * 0.154, 0)[0], R.P(0, 0.325)[1],
                                  R.P(sy * 0.154, 0)[0] if sy > 0 else R.P(sy * 0.046, 0)[0], R.P(0, 0.29)[1]], r=2 * K), acc, edge=0.25, er=4)
                cv.put(cv.m_ell(R.ell(sy * 0.1, 0.305, 0.008, 0.008)), (200, 200, 190), edge=0.3, outline=False)
            # toppa col numero e toppa del rifugio sul braccio
            emblem(cv, *R.P(-0.205, 0.37), R.L(0.04), base, acc)
            cv.put(cv.m_rect([R.P(0.06, 0)[0], R.P(0, 0.4)[1], R.P(0.15, 0)[0], R.P(0, 0.345)[1]], r=2 * K), (232, 226, 205), edge=0.2, er=3)
            cv.text(R.P(0.105, 0.373), D['num'], R.L(0.045), dark(acc, 0.5))
            # cintura alla vita
            cv.put(cv.m_rect([R.P(-0.2, 0)[0], R.P(0, 0.03)[1], R.P(0.2, 0)[0], R.P(0, -0.035)[1]]), (52, 44, 36), edge=0.25, er=4)
            cv.put(cv.m_rect([R.P(-0.025, 0)[0], R.P(0, 0.025)[1], R.P(0.025, 0)[0], R.P(0, -0.03)[1]], r=2 * K), (170, 165, 150), edge=0.3)
        else:
            cv.text(R.P(0.0, 0.2), D['num'], R.L(0.17), acc, dark(base, 0.4))
            cv.text(R.P(0.0, 0.08), 'VILLA ANGELI', R.L(0.04), light(acc, 0.2), dark(base, 0.4))
            cv.put(cv.m_rect([R.P(-0.2, 0)[0], R.P(0, 0.03)[1], R.P(0.2, 0)[0], R.P(0, -0.035)[1]]), (52, 44, 36), edge=0.25, er=4)
        grime(cv, body | sl_all, 0.3)
        cv.stitch([R.P(-0.16, 0.0), R.P(-0.17, 0.25)], dark(base, 0.5))
        cv.stitch([R.P(0.16, 0.0), R.P(0.17, 0.25)], dark(base, 0.5))
    else:
        torso_custom(cv, D, side, R, body, sl_all)


def torso_custom(cv, D, side, R, body, sl_all):
    st = D['torso_style']
    base = D['suit']
    f = side == 'f'
    fab = dict(edge=0.35, er=16, noise=0.05, blot=0.05)
    if st == 'nonna':
        shawl = D['shawl']
        if f:
            ap = cv.put(cv.m_poly(R.poly([(-0.1, 0.3), (0.1, 0.3), (0.15, -0.04), (-0.15, -0.04)])), (236, 232, 220), **fab)
            for k in range(70):
                x, z = RNG.uniform(-0.14, 0.14), RNG.uniform(-0.03, 0.29)
                c = [(220, 80, 110), (90, 140, 200), (240, 200, 60)][k % 3]
                m = cv.m_ell(R.ell(x, z, 0.008, 0.008)) & ap
                cv.tint(m, c, 0.85)
            cv.put(cv.m_rect([R.P(-0.17, 0)[0], R.P(0, 0.03)[1], R.P(0.17, 0)[0], R.P(0, 0.0)[1]]), (236, 232, 220), edge=0.2)
        sh = cv.m_poly(R.poly([(-0.27, 0.46), (-0.1, 0.52), (0.1, 0.52), (0.27, 0.46), (0.25, 0.3), (0.1, 0.36 if f else 0.18),
                               (0.0, 0.3 if f else 0.12), (-0.1, 0.36 if f else 0.18), (-0.25, 0.3)]))
        sm = cv.put(sh, shawl, edge=0.35, er=12, noise=0.08, weave=0.25)
        for k in range(-12, 13):
            cv.line([R.P(k * 0.022, 0.52), R.P(k * 0.022, 0.1)], dark(shawl, 0.8), 1.2, 0.5)
        cv.tint(sm, (255, 255, 255), 0.0)
    elif st == 'tuta_officina':
        if f:
            bib = cv.put(cv.m_rect([R.P(-0.12, 0)[0], R.P(0, 0.36)[1], R.P(0.12, 0)[0], R.P(0, -0.04)[1]], r=4 * K), base, **fab)
            cv.put(cv.m_rect([R.P(-0.06, 0)[0], R.P(0, 0.32)[1], R.P(0.06, 0)[0], R.P(0, 0.22)[1]], r=3 * K), dark(base, 0.85), **fab)
            cv.put(cv.m_poly(R.poly([(0.02, 0.33), (0.05, 0.4), (0.075, 0.37), (0.06, 0.32)])), D['accent'], edge=0.3, noise=0.1)
            cv.put(cv.m_rect([R.P(-0.11, 0)[0], R.P(0, 0.12)[1], R.P(-0.03, 0)[0], R.P(0, 0.07)[1]], r=2 * K), (232, 226, 205), edge=0.2)
            cv.text(R.P(-0.07, 0.096), 'TULLIO', R.L(0.022), (40, 60, 120))
            for sy in (-0.1, 0.1):
                cv.put(cv.m_ell(R.ell(sy, 0.34, 0.012, 0.012)), (190, 185, 170), edge=0.3)
            cv.put(cv.m_rect([R.P(-0.03, 0)[0], R.P(0, 0.5)[1], R.P(0.03, 0)[0], R.P(0, 0.36)[1]]), D['shirt'], edge=0.2)
        for sy in (-1, 1):
            cv.put(cv.m_poly(R.poly([(sy * 0.1, 0.36), (sy * 0.13, 0.36), (sy * 0.17, 0.5), (sy * 0.14, 0.5)])), dark(base, 0.8), edge=0.2)
        grime(cv, body | sl_all, 0.45, (25, 25, 25), 0.9)
    elif st == 'tonaca':
        if f:
            cv.put(cv.m_poly(R.poly([(-0.09, 0.5), (0.09, 0.5), (0.1, 0.42), (0.0, 0.36), (-0.1, 0.42)])), (238, 238, 232), edge=0.25)
            cv.line([R.P(-0.03, 0.4), R.P(0.0, 0.25), R.P(0.03, 0.4)], (150, 120, 60), 1.6)
            cv.put(cv.m_rect([R.P(-0.006, 0)[0], R.P(0, 0.27)[1], R.P(0.006, 0)[0], R.P(0, 0.2)[1]]), (215, 180, 80), edge=0.2)
            cv.put(cv.m_rect([R.P(-0.025, 0)[0], R.P(0, 0.255)[1], R.P(0.025, 0)[0], R.P(0, 0.243)[1]]), (215, 180, 80), edge=0.2)
        cv.put(cv.m_rect([R.P(-0.19, 0)[0], R.P(0, 0.03)[1], R.P(0.19, 0)[0], R.P(0, 0.0)[1]]), (18, 18, 22), edge=0.2)
        for k in (-0.12, -0.06, 0.06, 0.12):
            cv.line([R.P(k, 0.36), R.P(k * 1.2, -0.04)], dark(base, 0.5), 1.4, 0.6)
    elif st == 'camice':
        if f:
            cv.put(cv.m_rect([R.P(-0.08, 0)[0], R.P(0, 0.48)[1], R.P(0.08, 0)[0], R.P(0, 0.2)[1]]), D['shirt'], edge=0.3)
            for sy in (-1, 1):
                cv.put(cv.m_poly(R.poly([(sy * 0.0, 0.18), (sy * 0.09, 0.5), (sy * 0.14, 0.48), (sy * 0.05, 0.18)])), dark(base, 0.88), edge=0.3)
            cv.line([R.P(0.0, 0.18), R.P(0.0, -0.04)], dark(base, 0.7), 2)
            for z in (0.12, 0.04):
                cv.put(cv.m_ell(R.ell(0.012, z, 0.008, 0.008)), (220, 220, 215), edge=0.3)
            pk = cv.put(cv.m_rect([R.P(-0.15, 0)[0], R.P(0, 0.33)[1], R.P(-0.06, 0)[0], R.P(0, 0.24)[1]]), base, edge=0.25, er=5)
            for k, c in enumerate([(40, 80, 200), (200, 40, 40), (30, 30, 30)]):
                cv.put(cv.m_rect([R.P(-0.135 + k * 0.025, 0)[0], R.P(0, 0.37)[1], R.P(-0.125 + k * 0.025, 0)[0], R.P(0, 0.32)[1]]), c, edge=0.2)
            cv.put(cv.m_rect([R.P(0.06, 0)[0], R.P(0, 0.34)[1], R.P(0.15, 0)[0], R.P(0, 0.3)[1]]), (232, 236, 240), edge=0.2)
            cv.text(R.P(0.105, 0.32), 'DR. DORA', R.L(0.018), (40, 70, 140))
            # stetoscopio
            cv.line([R.P(-0.06, 0.48), R.P(-0.08, 0.3), R.P(-0.03, 0.2)], (40, 40, 45), 3)
            cv.line([R.P(0.06, 0.48), R.P(0.07, 0.35)], (40, 40, 45), 3)
            cv.put(cv.m_ell(R.ell(-0.025, 0.19, 0.02, 0.02)), (180, 180, 185), edge=0.4)
        sc = cv.put(cv.m_poly(R.poly([(-0.11, 0.5), (0.11, 0.5), (0.12, 0.44), (0.0, 0.42), (-0.12, 0.44)])), D['accent'], edge=0.3, weave=0.2)
        if f:
            cv.put(cv.m_poly(R.poly([(0.04, 0.44), (0.08, 0.44), (0.1, 0.28), (0.06, 0.27)])), D['accent'], edge=0.3, weave=0.2)
        grime(cv, body | sl_all, 0.12)
    elif st == 'maglione':
        for k in range(-14, 15):
            cv.line([R.P(k * 0.019, 0.5), R.P(k * 0.019, -0.04)], dark(base, 0.75), 2, 0.5)
        cv.tint(body & (BLOT > 1.3), dark(base, 0.8), 0.3)
        cv.put(cv.m_poly(R.poly([(-0.08, 0.5), (0.08, 0.5), (0.085, 0.45), (-0.085, 0.45)])), dark(base, 0.85), edge=0.3, weave=0.3)
        if f:
            cv.put(cv.m_poly(R.poly([(-0.035, 0.5), (0.035, 0.5), (0.0, 0.43)])), D['shirt'], edge=0.2)
        cv.put(cv.m_rect([R.P(-0.2, 0)[0], R.P(0, 0.02)[1], R.P(0.2, 0)[0], R.P(0, -0.04)[1]]), dark(base, 0.8), edge=0.25, weave=0.3)
        for sy in (-1, 1):
            cv.put(cv.m_poly(R.poly([(sy * 0.145, 0.16), (sy * 0.255, 0.16), (sy * 0.255, 0.1), (sy * 0.145, 0.1)])), dark(base, 0.8), edge=0.25, weave=0.3)
    elif st == 'casaro':
        if f:
            ap = cv.put(cv.m_poly(R.poly([(-0.11, 0.4), (0.11, 0.4), (0.16, -0.04), (-0.16, -0.04)])), (250, 250, 246), **fab)
            cv.line([R.P(-0.11, 0.4), R.P(-0.06, 0.5)], (230, 230, 225), 3)
            cv.line([R.P(0.11, 0.4), R.P(0.06, 0.5)], (230, 230, 225), 3)
            cv.tint(ap & (BLOT > 1.2), (230, 200, 120), 0.35)
            for z in (0.33, 0.25):
                for sy in (-0.07, 0.07):
                    cv.put(cv.m_ell(R.ell(sy, z, 0.008, 0.008)), (200, 200, 195), edge=0.3)
        cv.put(cv.m_poly(R.poly([(-0.1, 0.5), (0.1, 0.5), (0.1, 0.45), (0.0, 0.38 if f else 0.44), (-0.1, 0.45)])), D['accent'], edge=0.3, weave=0.2)
    elif st == 'vestito':
        for k in range(160):
            x, z = RNG.uniform(-0.2, 0.2), RNG.uniform(-0.04, 0.48)
            cv.tint(cv.m_ell(R.ell(x, z, 0.005, 0.005)) & body, light(base, 0.6), 0.9)
        if f:
            cv.put(cv.m_poly(R.poly([(-0.09, 0.5), (0.09, 0.5), (0.0, 0.36)])), D['skin'], edge=0.25, er=8)
        boa = D['accent']
        for k in range(36):
            t = k / 35
            x = -0.2 + 0.4 * t
            z = 0.48 - 0.09 * math.sin(math.pi * t)
            cv.put(cv.m_ell(R.ell(x, z, 0.03, 0.026)), mix(boa, light(boa, 0.4), (k % 3) / 3), edge=0.3, er=4, noise=0.12)
        cv.put(cv.m_rect([R.P(-0.17, 0)[0], R.P(0, 0.06)[1], R.P(0.17, 0)[0], R.P(0, 0.03)[1]]), (240, 200, 60), edge=0.2)
    elif st == 'cacciatore':
        vest = D['accent']
        v = cv.put(cv.m_poly(R.poly([(-0.17, 0.42), (-0.07, 0.47), (-0.05, 0.25), (0.05, 0.25), (0.07, 0.47), (0.17, 0.42),
                                     (0.18, -0.04), (-0.18, -0.04)] if f else
                                    [(-0.17, 0.42), (-0.06, 0.47), (0.06, 0.47), (0.17, 0.42), (0.18, -0.04), (-0.18, -0.04)])), vest, **fab)
        cv.put(cv.m_rect([R.P(-0.18, 0)[0], R.P(0, 0.2)[1], R.P(0.18, 0)[0], R.P(0, 0.17)[1]]), (230, 230, 220), edge=0.15, clip=v)
        if f:
            for sy in (-1, 1):
                for k in range(5):
                    x = sy * (0.09 + k * 0.016)
                    cv.put(cv.m_rect([R.P(x - 0.006, 0)[0], R.P(0, 0.13)[1], R.P(x + 0.006, 0)[0], R.P(0, 0.07)[1]], r=2 * K), (190, 40, 30), edge=0.2)
                    cv.put(cv.m_rect([R.P(x - 0.006, 0)[0], R.P(0, 0.085)[1], R.P(x + 0.006, 0)[0], R.P(0, 0.07)[1]]), (200, 170, 70), edge=0.1)
        else:
            cv.text(R.P(0, 0.31), 'CACCIA', R.L(0.05), (240, 240, 230), dark(vest, 0.5))
        cv.put(cv.m_rect([R.P(-0.19, 0)[0], R.P(0, 0.035)[1], R.P(0.19, 0)[0], R.P(0, -0.02)[1]]), (70, 50, 30), edge=0.25)
        grime(cv, body | sl_all, 0.3)


# ------------------------------------------------------------------ pantaloni
def below_z(cv, R, z):
    return cv.m_rect([0, R.P(0, z)[1], W, W])


def pants(cv, D, side, variant):
    box = BOXES[5 if side == 'f' else 6]
    if D.get('skirt'):
        return skirt(cv, D, side, box)
    zlo, zhi = PANTS[variant]
    R = Reg(box, zlo, zhi, -0.18, 0.18, sign=1 if side == 'f' else -1)
    base = D.get('pants', D['suit'])
    acc = D.get('accent', base)
    fab = dict(edge=0.4, er=14, noise=0.05, blot=0.035, weave=D.get('weave', 0.04))
    top = zhi + 0.02
    legs = []
    for sy in (-1, 1):
        y = sy * 0.095
        legs.append(R.poly([(y - 0.09, top), (y + 0.09, top), (y + 0.068, -0.45), (y + 0.064, -0.88), (y - 0.064, -0.88), (y - 0.068, -0.45)]))
    m = cv.m_poly(R.poly([(-0.185, top), (0.185, top), (0.16, -0.1), (0.0, -0.12), (-0.16, -0.1)]))
    for l in legs:
        m |= cv.m_poly(l)
    ps = D.get('pants_style', 'tuta')
    pm = cv.put(m, base, **fab)
    # gamba divisa: piega centrale
    cv.line([R.P(0, -0.12), R.P(0, -0.88)], dark(base, 0.45), 3, 0.7)
    if ps == 'tuta':
        for sy in (-1, 1):
            y = sy * 0.095
            # ginocchiere
            cv.put(cv.m_rect(R.ell(y, -0.45, 0.06, 0.055), r=10 * K), dark(D.get('pad', (70, 70, 72)), 1.0), edge=0.45, er=8)
            cv.line([R.P(y - 0.05, -0.43), R.P(y + 0.05, -0.43)], (35, 35, 35), 1.6)
            # tasca cargo
            pk = cv.put(cv.m_rect(R.ell(y + sy * 0.035, -0.22, 0.045, 0.06), r=3 * K), base, edge=0.3, er=6)
            cv.put(cv.m_rect(R.ell(y + sy * 0.035, -0.17, 0.048, 0.018), r=2 * K), acc, edge=0.3, er=4)
            # banda laterale
            cv.put(cv.m_poly(R.poly([(y + sy * 0.072, top), (y + sy * 0.088, top), (y + sy * 0.066, -0.66), (y + sy * 0.054, -0.66)])), acc, edge=0.2, er=3)
            # stivale (Gambale nel modello col casco) / risvolto infilato nello stivale
            cv.put(cv.m_poly(R.poly([(y - 0.072, -0.66), (y + 0.072, -0.66), (y + 0.07, -0.9), (y - 0.07, -0.9)])), D['boots'], edge=0.45, er=10, noise=0.04)
            cv.put(cv.m_rect(R.ell(y, -0.7, 0.073, 0.012)), (40, 36, 32), edge=0.2)
            cv.put(cv.m_rect(R.ell(y + sy * 0.03, -0.7, 0.012, 0.015)), (170, 165, 150), edge=0.2)
        cv.put(cv.m_rect([R.P(-0.19, 0)[0], R.P(0, top)[1], R.P(0.19, 0)[0], R.P(0, zhi - 0.03)[1]]), (52, 44, 36), edge=0.25, er=4)
        grime(cv, pm, 0.35)
        # sporco piu' forte in basso
        low = pm & cv.m_rect([0, R.P(0, -0.55)[1], W, W])
        cv.tint(low & (BLOT > 0.3), (70, 60, 45), 0.3)
    else:
        for sy in (-1, 1):
            y = sy * 0.095
            cv.line([R.P(y, -0.05), R.P(y, -0.85)], dark(base, 0.75), 1.6, 0.5)
            if D.get('boots_high'):
                cv.put(cv.m_poly(R.poly([(y - 0.07, -0.68), (y + 0.07, -0.68), (y + 0.068, -0.9), (y - 0.068, -0.9)])), D['boots'], edge=0.45, er=10)
        if ps == 'grembiule' and side == 'f':
            cv.put(cv.m_poly(R.poly([(-0.17, top), (0.17, top), (0.2, -0.45), (-0.2, -0.45)])), D.get('apron', (236, 232, 220)), edge=0.35, er=10)
        if ps == 'fiori' and side == 'f':
            ap = cv.put(cv.m_poly(R.poly([(-0.16, top), (0.16, top), (0.18, -0.5), (-0.18, -0.5)])), (236, 232, 220), edge=0.35, er=10)
            for k in range(60):
                x, z = RNG.uniform(-0.17, 0.17), RNG.uniform(-0.5, top)
                cv.tint(cv.m_ell(R.ell(x, z, 0.009, 0.009)) & ap, [(220, 80, 110), (90, 140, 200), (240, 200, 60)][k % 3], 0.85)
        if ps == 'paillettes':
            for k in range(220):
                x, z = RNG.uniform(-0.18, 0.18), RNG.uniform(-0.5, top)
                cv.tint(cv.m_ell(R.ell(x, z, 0.006, 0.006)) & pm, light(base, 0.6), 0.9)
            cv.put(cv.m_poly(R.poly([(-0.19, -0.42), (0.19, -0.42), (0.2, -0.47), (-0.2, -0.47)])), D['accent'], edge=0.25)
        if ps == 'macchie':
            grime(cv, pm, 0.45, (25, 25, 25), 0.9)
        if D.get('belt'):
            cv.put(cv.m_rect([R.P(-0.19, 0)[0], R.P(0, top)[1], R.P(0.19, 0)[0], R.P(0, zhi - 0.03)[1]]), D['belt'], edge=0.25, er=4)
        if D.get('hem') is not None:
            # gonna fino all'orlo, sotto gambe (calze o pelle) e scarpe basse
            hem = D['hem']
            lg = pm & below_z(cv, R, hem)
            cv.put(lg, D['legs'], edge=0.45, er=10, noise=0.03, blot=0.02)
            cv.put(pm & below_z(cv, R, hem + 0.03) & ~below_z(cv, R, hem), D.get('hem_col', dark(base, 0.7)), edge=0.25, er=4)
            cv.line([R.P(0, hem), R.P(0, -0.9)], (BG[0], BG[1], BG[2]), 1, 0.0)


def skirt(cv, D, side, box):
    """Gonna (oggetto 'Gonna' di umanoidi: dal fianco all'orlo, la tavola copre solo la gonna)."""
    k = D['skirt']
    zb, ryb = 0.06 - 0.9 * k, 0.23 + 0.07 * k
    R = Reg(box, zb, 0.07, -ryb, ryb, sign=1 if side == 'f' else -1)
    base = D.get('pants', D['suit'])
    m = cv.m_poly(R.poly([(-0.175, 0.075), (0.175, 0.075), (ryb + 0.01, zb - 0.01), (-ryb - 0.01, zb - 0.01)]))
    pm = cv.put(m, base, edge=0.35, er=14, noise=0.05, blot=0.035, weave=D.get('weave', 0.04))
    for t in np.linspace(-0.8, 0.8, 7):
        cv.line([R.P(t * 0.17, 0.05), R.P(t * ryb, zb)], dark(base, 0.6), 1.6, 0.6)
    ps = D.get('pants_style', 'liscio')
    if ps == 'fiori' and side == 'f':
        ap = cv.put(cv.m_poly(R.poly([(-0.14, 0.07), (0.14, 0.07), (0.17, zb + 0.08), (-0.17, zb + 0.08)])), (236, 232, 220), edge=0.35, er=10)
        for i in range(60):
            x, z = RNG.uniform(-0.17, 0.17), RNG.uniform(zb + 0.08, 0.07)
            cv.tint(cv.m_ell(R.ell(x, z, 0.009, 0.009)) & ap, [(220, 80, 110), (90, 140, 200), (240, 200, 60)][i % 3], 0.85)
    if ps == 'paillettes':
        for i in range(220):
            x, z = RNG.uniform(-ryb, ryb), RNG.uniform(zb, 0.07)
            cv.tint(cv.m_ell(R.ell(x, z, 0.006, 0.006)) & pm, light(base, 0.6), 0.9)
    cv.put(pm & ~cv.m_rect([0, 0, W, R.P(0, zb + 0.03)[1]]), D.get('hem_col', dark(base, 0.7)), edge=0.25, er=4)
    if D.get('belt'):
        cv.put(cv.m_rect([R.P(-0.18, 0)[0], R.P(0, 0.075)[1], R.P(0.18, 0)[0], R.P(0, 0.04)[1]]), D['belt'], edge=0.25, er=4)


# ------------------------------------------------------------------ braccia e scarpa
def arms(cv, D):
    for idx in (7, 8):
        F = Fill(BOXES[idx])
        sleeve = D.get('sleeve', D['suit'])
        hand = D.get('glove', D.get('skin'))
        bare = D.get('forearm_bare', False)
        cuff_top = D.get('cuff', 0.41)
        a = cv.put(cv.m_rect(F.rect(0.05, 0.25, 0.95, 1.02)), D['skin'] if bare else sleeve, edge=0.45, er=12, noise=0.05, blot=0.05, weave=D.get('weave', 0.04))
        if not bare:
            if D.get('arm_band'):
                cv.put(cv.m_rect(F.rect(0.05, 0.62, 0.95, 0.72)), D['arm_band'], edge=0.3, er=5)
            cv.put(cv.m_rect(F.rect(0.04, 0.27, 0.96, cuff_top)), D.get('cuff_col', dark(sleeve, 0.75)), edge=0.4, er=6, weave=0.15)
            grime(cv, a, 0.25)
        else:
            if D.get('rolled'):
                cv.put(cv.m_rect(F.rect(0.03, 0.82, 0.97, 1.02)), D['rolled'], edge=0.4, er=6)
            for k in range(14):
                cv.line([F.P(RNG.uniform(0.2, 0.8), RNG.uniform(0.35, 0.8)), F.P(RNG.uniform(0.2, 0.8), RNG.uniform(0.35, 0.8))], dark(D['skin'], 0.8), 0.8, 0.25)
        h = cv.put(cv.m_rect(F.rect(0.1, 0.0, 0.9, 0.3), r=10 * K), hand, edge=0.45, er=10, noise=0.03)
        for k in range(1, 4):
            cv.line([F.P(0.15 + k * 0.18, 0.0), F.P(0.15 + k * 0.18, 0.1)], dark(hand, 0.6), 1.4, 0.7)


def shoe(cv, D):
    F = Fill(BOXES[9])
    st = D.get('shoe_style', 'anfibio')
    col = D['boots']
    sole = D.get('sole', (35, 32, 30))
    if st == 'scarpa_ginnastica':
        cv.put(cv.m_poly(F.poly([(0.02, 0.18), (0.02, 0.75), (0.35, 0.9), (0.55, 0.75), (0.85, 0.6), (0.99, 0.4), (0.99, 0.18)])), col, edge=0.4, er=8)
        cv.put(cv.m_rect(F.rect(0.0, 0.0, 1.0, 0.2), r=8 * K), (245, 245, 245), edge=0.3, er=4)
        for k in range(3):
            cv.line([F.P(0.25 + k * 0.12, 0.25), F.P(0.42 + k * 0.12, 0.7)], D['accent'], 4)
        for k in range(4):
            cv.line([F.P(0.45 + k * 0.06, 0.82 - k * 0.04), F.P(0.5 + k * 0.06, 0.7 - k * 0.04)], (250, 250, 250), 2)
        return
    if st == 'tacco':
        cv.put(cv.m_poly(F.poly([(0.0, 0.2), (0.05, 0.75), (0.3, 0.8), (0.6, 0.5), (0.9, 0.42), (1.0, 0.25), (0.95, 0.12), (0.3, 0.3), (0.15, 0.3), (0.12, 0.0), (0.04, 0.0)])), col, edge=0.4, er=8)
        cv.line([F.P(0.15, 0.62), F.P(0.35, 0.72)], light(col, 0.4), 2)
        return
    cv.put(cv.m_poly(F.poly([(0.0, 0.2), (0.0, 0.98), (0.38, 0.98), (0.42, 0.7), (0.7, 0.62), (0.95, 0.5), (1.0, 0.3), (1.0, 0.2)])), col, edge=0.45, er=10, noise=0.05)
    cv.put(cv.m_rect(F.rect(0.0, 0.0, 1.0, 0.22), r=6 * K), sole, edge=0.3, er=4)
    for k in range(9):
        cv.line([F.P(0.03 + k * 0.11, 0.0), F.P(0.07 + k * 0.11, 0.08)], (20, 20, 20), 2)
    if st == 'anfibio':
        for k in range(5):
            y = 0.9 - k * 0.13
            cv.line([F.P(0.36, y), F.P(0.46, y - 0.08)], (200, 190, 160), 2.4)
            cv.put(cv.m_ell([*(np.array(F.P(0.36, y)) - 3 * K), *(np.array(F.P(0.36, y)) + 3 * K)]), (180, 180, 170), edge=0, outline=False)
        cv.put(cv.m_poly(F.poly([(0.7, 0.62), (0.95, 0.5), (1.0, 0.3), (1.0, 0.22), (0.72, 0.22)])), dark(col, 0.8), edge=0.35)
        cv.line([F.P(0.0, 0.88), F.P(0.38, 0.88)], dark(col, 0.6), 2)


# ------------------------------------------------------------------ tavola completa
def sheet(key, D):
    cv = Canvas()
    variant = D['variant']
    (head_casco if variant == 'casco' else head_viso)(cv, D)
    torso(cv, D, 'f')
    torso(cv, D, 'b')
    pants(cv, D, 'f', variant)
    pants(cv, D, 'b', variant)
    arms(cv, D)
    shoe(cv, D)
    cv.finish_outlines()
    big = Image.fromarray((np.clip(cv.img, 0, 1) * 255).astype(np.uint8))
    a = np.asarray(big.resize((1024, 1024), Image.LANCZOS))
    fg = np.asarray(Image.fromarray(cv.fg.astype(np.uint8) * 255).resize((1024, 1024), Image.BILINEAR)) > 127
    for d in ('tavole', 'pronte'):
        os.makedirs(os.path.join(DST, d), exist_ok=True)
    Image.fromarray(pad(a, fg)).save(os.path.join(DST, 'pronte', key + '.png'))
    # tavola con didascalie
    t = Image.fromarray(np.where(fg[..., None], a, np.array(BG, np.uint8)))
    dr = ImageDraw.Draw(t)
    dr.text((512, 40), D['title'].upper() + ' - TEXTURE ATLAS', fill=(20, 20, 24), font=ImageFont.truetype(FONT, 30), anchor='mm')
    f = ImageFont.truetype(FONT, 15)
    for b, lab in zip(BOXES, LABELS):
        dr.text(((b[0] + b[2]) / 2, min(1016, b[3] + 14)), lab, fill=(20, 20, 24), font=f, anchor='mm')
    t.save(os.path.join(DST, 'tavole', key + '.png'))
    return {'boxes': BOXES, 'roles': ROLES, 'variant': variant, 'model': D['model']}


# ------------------------------------------------------------------ personaggi
SKIN = {'chiara': (238, 196, 170), 'media': (214, 166, 130), 'olivastra': (196, 146, 108), 'anziana': (232, 190, 168)}


def player(n, coat, acc, lens):
    """Le tute dei giocatori: colore del giocatore + rifiniture con il colore della sciarpa di prima."""
    common = dict(suit=coat, accent=acc, num=f'0{n}', torso_style='tuta', boots=(48, 42, 38), glove=(58, 46, 38),
                  cuff_col=dark(coat, 0.7), arm_band=acc, model=f'giocatore{n}')
    casco = dict(common, variant='casco', title=f'Giocatore {n} - casco', shell=mix(coat, (235, 230, 215), 0.15),
                 rubber=(54, 56, 58), lens_dark=dark(lens, 0.35))
    face = dict(n=1, skin=SKIN['media'], hair=(92, 50, 32), hair_style='corti', eyes=(60, 110, 70)) if n == 1 else \
        dict(skin=SKIN['chiara'], hair=(40, 30, 28), hair_style='coda', eyes=(80, 60, 40))
    sicuro = dict(common, variant='viso', title=f'Giocatore {n} - zona sicura', **{k: v for k, v in face.items() if k != 'n'})
    sicuro['collar'] = dark(coat, 0.75)
    return {f'giocatore{n}_casco': casco, f'giocatore{n}_sicuro': sicuro}


CHARS = {}
CHARS.update(player(1, (176, 78, 44), (255, 204, 60), (127, 255, 216)))
CHARS.update(player(2, (40, 112, 140), (255, 110, 170), (255, 184, 74)))
NPC = {
    'npc1_ines': dict(title='Nonna Ines', skin=SKIN['anziana'], hair=(214, 210, 205), hair_style='crocchia', glasses=(90, 70, 50),
                      suit=(138, 74, 106), shawl=(255, 120, 150), torso_style='nonna', pants_style='fiori', boots=(40, 34, 34), skirt=0.62, hem_col=(110, 56, 84),
                      shoe_style='bassa', forearm_bare=False, collar=None, blush=0.25),
    'npc2_tullio': dict(title='Tullio il Meccanico', skin=SKIN['olivastra'], hair=(150, 150, 150), hair_style='corti', moustache=(110, 105, 100),
                        beard=(110, 100, 95), suit=(92, 104, 118), shirt=(200, 196, 186), accent=(255, 154, 42),
                        torso_style='tuta_officina', pants_style='macchie', boots=(92, 62, 40), forearm_bare=True, rolled=(92, 104, 118)),
    'npc3_gina': dict(title='Suor Gina', skin=SKIN['chiara'], hair=(40, 30, 28), hair_style='calvo', hat='velo', veil=(30, 30, 40),
                      suit=(34, 34, 48), torso_style='tonaca', pants_style='liscio', skirt=0.95, belt=(18, 18, 22), boots=(80, 160, 230), accent=(255, 90, 60),
                      shoe_style='scarpa_ginnastica', blush=0.22),
    'npc4_dora': dict(title='Dottoressa Dora', skin=SKIN['media'], hair=(60, 36, 26), hair_style='caschetto', glasses=(40, 40, 50),
                      suit=(240, 240, 236), shirt=(90, 150, 90), accent=(140, 255, 138), torso_style='camice',
                      pants=(60, 64, 80), pants_style='liscio', boots=(50, 46, 46), shoe_style='bassa'),
    'npc5_bruno': dict(title='Bruno del Lambrusco', skin=(236, 176, 150), hair=(225, 222, 215), hair_style='lati', moustache=(230, 228, 222),
                       hat='coppola', hat_col=(110, 100, 88), suit=(106, 42, 58), shirt=(230, 226, 210), torso_style='maglione',
                       pants=(96, 76, 56), pants_style='liscio', boots=(70, 46, 32), shoe_style='bassa', blush=0.45, weave=0.1),
    'npc6_aldo': dict(title='Aldo il Casaro', skin=SKIN['media'], hair=(50, 40, 34), hair_style='corti', hat='bustina', hat_col=(246, 246, 242),
                      beard=(60, 48, 40), suit=(244, 244, 236), accent=(255, 216, 106), torso_style='casaro',
                      pants=(236, 236, 230), pants_style='liscio', boots=(240, 240, 240), boots_high=True, shoe_style='bassa', sole=(200, 200, 200)),
    'npc7_wanda': dict(title='Wanda della Balera', skin=SKIN['chiara'], hair=(190, 70, 40), hair_style='ricci',
                       lips=(200, 30, 70), blush=0.35, suit=(176, 42, 138), accent=(255, 106, 208), torso_style='vestito',
                       pants_style='paillettes', boots=(200, 30, 60), skirt=0.45, hem_col=(255, 106, 208), belt=(240, 200, 60), shoe_style='tacco', forearm_bare=True, sleeve=(176, 42, 138)),
    'npc8_ivano': dict(title='Ivano il Cacciatore', skin=SKIN['olivastra'], hair=(70, 50, 34), hair_style='corti', beard=(80, 60, 40),
                       hat='berretto', hat_col=(232, 120, 30), suit=(90, 106, 58), accent=(232, 120, 30), torso_style='cacciatore',
                       pants=(82, 84, 50), pants_style='liscio', boots=(80, 56, 34), boots_high=True),
}
for k, v in NPC.items():
    v.setdefault('variant', 'viso')
    v.setdefault('model', k.split('_')[0])
    CHARS[k] = v

if __name__ == '__main__':
    keys = [a for a in sys.argv[1:] if not a.startswith('--')] or list(CHARS)
    reg_path = os.path.join(DST, 'regioni.json')
    reg = json.load(open(reg_path)) if os.path.exists(reg_path) else {}
    for k in keys:
        reg[k] = sheet(k, CHARS[k])
        print(k, 'ok')
    os.makedirs(DST, exist_ok=True)
    with open(reg_path, 'w') as f:
        json.dump(reg, f, indent=1)
