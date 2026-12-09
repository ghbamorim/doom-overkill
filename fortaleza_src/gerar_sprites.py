"""
Gera os sprites do zumbi (prefixo ZFRT) só por código: nenhuma arte copiada.

Cada quadro é desenhado como "materiais" (pele, camisa, calça...) numa grade de
pixels; depois recebe contorno, luz vinda da esquerda e um pouco de ruído.
Só a vista de frente é desenhada (rotação 0 = a mesma imagem para todos os ângulos).

Quadros:
    A-D andando   E-F arranhão   G mordida   H dor   I-M morte

Troque SEMENTE para sortear outro zumbi (roupa, rasgos, feridas, cabelo, braço caído).

Uso direto:  python gerar_sprites.py [previa.png]   -> grava uma prévia ampliada.
"""
import math
import random
import struct
import sys
import zlib

SEMENTE = 1993
PREFIXO = "ZFRT"
W, H = 48, 64
ORIGEM = (W // 2, 62)   # offsets do sprite: centro horizontal e linha do chão


# --------------------------------------------------------------------------
# PNG mínimo (RGBA) com o bloco grAb que o GZDoom usa como offset do sprite
# --------------------------------------------------------------------------
def _chunk(tipo, dados):
    c = tipo + dados
    return struct.pack(">I", len(dados)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)


def png(w, h, pixels, grab=None):
    """pixels: lista de linhas, cada linha uma lista de (r, g, b, a)."""
    bruto = b"".join(b"\x00" + bytes(v for p in linha for v in p) for linha in pixels)
    partes = [b"\x89PNG\r\n\x1a\n", _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))]
    if grab:
        partes.append(_chunk(b"grAb", struct.pack(">ii", *grab)))
    partes += [_chunk(b"IDAT", zlib.compress(bruto, 9)), _chunk(b"IEND", b"")]
    return b"".join(partes)


# --------------------------------------------------------------------------
# Desenho em grade de materiais
# --------------------------------------------------------------------------
class Quadro:
    def __init__(self):
        self.m = [[None] * W for _ in range(H)]

    def put(self, x, y, mat):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H:
            self.m[y][x] = mat

    def get(self, x, y):
        if 0 <= x < W and 0 <= y < H:
            return self.m[y][x]
        return None

    def elipse(self, cx, cy, rx, ry, mat, so_vazio=False):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                    if not so_vazio or self.get(x, y) is None:
                        self.put(x, y, mat)

    def capsula(self, a, b, r, mat):
        (ax, ay), (bx, by) = a, b
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy or 1e-9
        for y in range(int(min(ay, by) - r) - 1, int(max(ay, by) + r) + 2):
            for x in range(int(min(ax, bx) - r) - 1, int(max(ax, bx) + r) + 2):
                t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / l2))
                px, py = ax + t * dx, ay + t * dy
                if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                    self.put(x, y, mat)

    def poligono(self, pts, mat):
        ys = [p[1] for p in pts]
        xs = [p[0] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            for x in range(int(min(xs)), int(max(xs)) + 1):
                dentro = False
                j = len(pts) - 1
                for i in range(len(pts)):
                    xi, yi = pts[i]
                    xj, yj = pts[j]
                    if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                        dentro = not dentro
                    j = i
                if dentro:
                    self.put(x, y, mat)


# --------------------------------------------------------------------------
# O zumbi
# --------------------------------------------------------------------------
def sortear(semente):
    rng = random.Random(semente)
    pal = {
        "pele":   rng.choice([(112, 138, 92), (98, 124, 104), (126, 140, 86), (104, 122, 118)]),
        "camisa": rng.choice([(66, 78, 128), (164, 150, 124), (134, 46, 40), (92, 60, 110), (150, 120, 60)]),
        "calca":  rng.choice([(48, 56, 82), (78, 64, 46), (62, 62, 62), (88, 76, 58)]),
        "cabelo": rng.choice([(44, 36, 30), (92, 82, 70), (30, 30, 34), (110, 60, 30)]),
        "ferida": (112, 30, 28), "sapato": (40, 32, 26), "sangue": (150, 12, 10),
        "olho": (240, 228, 90), "boca": (34, 8, 8), "dente": (210, 200, 160),
        "unha": (58, 48, 28), "poca": (96, 6, 6),
    }
    tr = {
        "rasgos": [(rng.uniform(-6, 6), rng.uniform(-5, 7), rng.uniform(1.4, 2.8))
                   for _ in range(rng.randint(2, 4))],
        "manchas": [(rng.uniform(-8, 8), rng.uniform(-6, 9)) for _ in range(rng.randint(6, 14))],
        "manga_rasgada": rng.choice(["e", "d", None]),
        "braco_caido": rng.choice(["e", "d", None, None]),
        "ferida_cabeca": (rng.uniform(-3, 3), rng.uniform(-5, -2)),
        "cabelo": [(rng.uniform(-5, 5), rng.uniform(-7, -4)) for _ in range(rng.randint(6, 18))],
        "olho_grande": rng.choice(["e", "d"]),
        "calca_rasgada": rng.choice(["e", "d"]),
    }
    return pal, tr


# Pose de pé padrão (andando, braços esticados para a frente)
def pose_base():
    return {
        "dx": 0, "bob": 0,
        "pe_e": (19, 61), "joelho_e": (19, 48), "pe_d": (29, 61), "joelho_d": (29, 48),
        "cotovelo_e": (13, 24), "mao_e": (16, 27), "cotovelo_d": (35, 24), "mao_d": (32, 27),
        "cabeca": (0, 0), "escala_cabeca": 1.0, "boca_aberta": False, "jorro": False,
    }


def P(**mud):
    p = pose_base()
    p.update(mud)
    return p


def desenhar_zumbi(q, p, tr, ignorar_caido=False):
    dx, bob = p["dx"], p["bob"]
    quad_e, quad_d = (20 + dx / 2, 35 + bob), (28 + dx / 2, 35 + bob)
    omb_e, omb_d = (15 + dx, 18 + bob), (33 + dx, 18 + bob)
    pesc = (24 + dx, 15 + bob)

    # pernas
    for lado, quad in (("e", quad_e), ("d", quad_d)):
        joelho, pe = p["joelho_" + lado], p["pe_" + lado]
        q.capsula(quad, joelho, 3.2, "calca")
        q.capsula(joelho, (pe[0], pe[1] - 2), 3.0, "calca")
        if tr["calca_rasgada"] == lado:
            q.elipse(joelho[0] + 0.5, joelho[1] + 4, 1.6, 2.2, "pele")
        q.elipse(pe[0] + (1 if lado == "d" else -1) * 0.5, pe[1] - 1, 3.6, 2.0, "sapato")

    # tronco (camisa) e cintura
    tronco = [(omb_e[0] - 1, omb_e[1] - 1), (omb_d[0] + 1, omb_d[1] - 1),
              (30 + dx / 2, 36 + bob), (18 + dx / 2, 36 + bob)]
    q.poligono(tronco, "camisa")
    q.poligono([(18 + dx / 2, 33 + bob), (30 + dx / 2, 33 + bob), (30.5 + dx / 2, 37 + bob),
                (17.5 + dx / 2, 37 + bob)], "calca")
    cx, cy = 24 + dx * 0.75, 26 + bob
    for ox, oy, r in tr["rasgos"]:
        q.elipse(cx + ox, cy + oy, r, r * 1.2, "pele")
        q.put(cx + ox, cy + oy, "ferida")
    for ox, oy in tr["manchas"]:
        if q.get(int(cx + ox), int(cy + oy)) in ("camisa", "pele"):
            q.put(cx + ox, cy + oy, "sangue")
            q.put(cx + ox, cy + oy + 1, "sangue")

    # pescoço
    q.capsula(pesc, (pesc[0], pesc[1] + 3), 2.6, "pele")

    # braços
    for lado, omb in (("e", omb_e), ("d", omb_d)):
        cot, mao = p["cotovelo_" + lado], p["mao_" + lado]
        if tr["braco_caido"] == lado and not ignorar_caido:
            s = -1 if lado == "e" else 1
            cot, mao = (omb[0] + 2 * s, omb[1] + 9), (omb[0] + 2 * s, omb[1] + 17)
        cot = (cot[0] + dx, cot[1] + bob)
        mao = (mao[0] + dx, mao[1] + bob)
        manga = "pele" if tr["manga_rasgada"] == lado else "camisa"
        q.capsula(omb, cot, 2.8, manga)
        q.capsula(cot, mao, 2.3, "pele")
        q.elipse(mao[0], mao[1], 2.6, 2.4, "pele")
        # garras: três pontas na direção do antebraço
        vx, vy = mao[0] - cot[0], mao[1] - cot[1]
        n = math.hypot(vx, vy) or 1
        vx, vy = vx / n, vy / n
        for k in (-1, 0, 1):
            q.put(mao[0] + vx * 3.3 - vy * k * 1.6, mao[1] + vy * 3.3 + vx * k * 1.6, "unha")

    # cabeça
    s = p["escala_cabeca"]
    hx, hy = 24 + dx + p["cabeca"][0], 9 + bob + p["cabeca"][1]
    q.elipse(hx, hy, 5.6 * s, 6.6 * s, "pele")
    for ox, oy in tr["cabelo"]:
        q.put(hx + ox * s, hy + oy * s, "cabelo")
    fx, fy = tr["ferida_cabeca"]
    q.elipse(hx + fx * s, hy + fy * s, 1.6, 1.2, "ferida")
    # olhos: órbitas escuras com brilho amarelo
    for lado, ox in (("e", -2.4), ("d", 2.2)):
        ex, ey = hx + ox * s, hy - 1 * s
        q.put(ex, ey, "boca")
        q.put(ex + 1, ey, "boca")
        q.put(ex, ey, "olho")
        if tr["olho_grande"] == lado:
            q.put(ex + 1, ey, "olho")
            q.put(ex, ey + 1, "olho")
    # boca
    my = hy + 3.4 * s
    if p["boca_aberta"]:
        q.elipse(hx, my + 0.6 * s, 2.6 * s, 2.2 * s, "boca")
        for k in range(-2, 3):
            if k % 2 == 0:
                q.put(hx + k * s, my - 1 * s, "dente")
                q.put(hx + k * s + 0.5, my + 2.2 * s, "dente")
    else:
        for k in range(-2, 3):
            q.put(hx + k, my, "dente" if k % 2 else "boca")

    # jorro de sangue (dor / morte)
    if p["jorro"]:
        for i in range(10):
            q.put(cx - 4 + (i * 7) % 9, cy - 12 - (i * 5) % 7, "sangue")


def transformar(q, ang, esmaga, pivo=(24, 61), desl=(0, 0)):
    """Gira (graus) e achata o quadro em torno do pivô (os pés): o corpo caindo."""
    novo = Quadro()
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    for y in range(H):
        for x in range(W):
            rx, ry = x - pivo[0] - desl[0], (y - pivo[1] - desl[1]) / esmaga
            sx = pivo[0] + rx * ca + ry * sa
            sy = pivo[1] - rx * sa + ry * ca
            m = q.get(int(round(sx)), int(round(sy)))
            if m:
                novo.m[y][x] = m
    return novo


def centralizar(q):
    """Recoloca o desenho no centro horizontal (o giro empurra o corpo para o lado)."""
    xs = [x for y in range(H) for x in range(W) if q.m[y][x]]
    if not xs:
        return q
    d = W // 2 - (min(xs) + max(xs)) // 2
    novo = Quadro()
    for y in range(H):
        for x in range(W):
            if q.m[y][x]:
                novo.put(x + d, y, q.m[y][x])
    return novo


def poca(q, rx, ry, cy=60):
    q.elipse(24, cy, rx, ry, "poca", so_vazio=True)
    for i in range(int(rx)):
        q.put(24 - rx + i * 2.1, cy - ry + (i * 3) % 3, "sangue")


# --------------------------------------------------------------------------
# Cor final: contorno, luz da esquerda, ruído
# --------------------------------------------------------------------------
def colorir(q, pal):
    linhas = []
    for y in range(H):
        linha = []
        for x in range(W):
            mat = q.m[y][x]
            if mat is None:
                linha.append((0, 0, 0, 0))
                continue
            r, g, b = pal[mat]
            viz = [q.get(x - 1, y), q.get(x + 1, y), q.get(x, y - 1), q.get(x, y + 1)]
            if mat == "olho":
                f = 1.0
            elif None in viz:
                f = 0.40                                   # contorno
            elif viz[1] != mat or viz[3] != mat:
                f = 0.78                                   # borda na sombra
            elif viz[0] != mat or viz[2] != mat:
                f = 1.15                                   # borda iluminada
            else:
                f = 1.0
            if mat != "olho":
                h = (x * 73856093 ^ y * 19349663 ^ len(mat) * 83492791) & 0xFF
                f *= 0.92 + 0.16 * h / 255.0
                f *= 1.06 - 0.14 * y / H
            linha.append((min(255, int(r * f)), min(255, int(g * f)), min(255, int(b * f)), 255))
        linhas.append(linha)
    return linhas


# --------------------------------------------------------------------------
# Quadros
# --------------------------------------------------------------------------
def quadros(semente=SEMENTE):
    pal, tr = sortear(semente)
    poses = {
        # andando: a perna que vem para a frente desce um pouco na tela
        "A": P(dx=-1, pe_d=(29, 58), joelho_d=(30, 46), mao_e=(15, 28), mao_d=(32, 26)),
        "B": P(bob=-1),
        "C": P(dx=1, pe_e=(19, 58), joelho_e=(18, 46), mao_e=(16, 26), mao_d=(33, 28)),
        "D": P(bob=-1, cabeca=(1, 0)),
        # arranhão: levanta o braço direito e passa as garras na frente do corpo
        "E": P(dx=1, cotovelo_d=(39, 12), mao_d=(37, 4), boca_aberta=True),
        "F": P(dx=-2, cotovelo_d=(33, 26), mao_d=(19, 30), cabeca=(-1, 1), boca_aberta=True),
        # mordida: cabeça avança (maior), mãos agarrando dos lados
        "G": P(bob=2, cabeca=(0, 3), escala_cabeca=1.25, boca_aberta=True,
               cotovelo_e=(10, 22), mao_e=(13, 20), cotovelo_d=(38, 22), mao_d=(35, 20)),
        # dor
        "H": P(dx=2, cabeca=(2, -1), boca_aberta=True, jorro=True,
               cotovelo_e=(9, 20), mao_e=(7, 15), cotovelo_d=(40, 22), mao_d=(43, 18)),
        "I": P(cabeca=(0, -1), boca_aberta=True, jorro=True,
               cotovelo_e=(10, 12), mao_e=(9, 5), cotovelo_d=(38, 12), mao_d=(39, 5)),
    }
    caindo = P(bob=4, joelho_e=(16, 50), joelho_d=(32, 50), cabeca=(1, 1),
               cotovelo_e=(13, 30), mao_e=(13, 38), cotovelo_d=(35, 30), mao_d=(35, 38))

    res = {}
    for letra, pose in poses.items():
        q = Quadro()
        desenhar_zumbi(q, pose, tr, ignorar_caido=letra in "EGHI")
        res[letra] = q
    # morte: o corpo desaba para trás (achatando) e o sangue se espalha
    for letra, ang, esm, (prx, pry) in (("J", 6, 0.88, (0, 0)), ("K", 12, 0.6, (7, 1.5)),
                                         ("L", 16, 0.36, (12, 2.5)), ("M", 18, 0.24, (16, 3))):
        base = Quadro()
        desenhar_zumbi(base, caindo, tr)
        q = centralizar(transformar(base, ang, esm))
        if prx:
            poca(q, prx, pry)
        res[letra] = q
    return {letra: colorir(q, pal) for letra, q in res.items()}


def gerar(semente=SEMENTE):
    """Devolve {"sprites/ZFRTA0.png": bytes, ...} para pôr no pk3."""
    return {f"sprites/{PREFIXO}{letra}0.png": png(W, H, px, grab=ORIGEM)
            for letra, px in quadros(semente).items()}


def previa(caminho, semente=SEMENTE, zoom=4):
    fq = quadros(semente)
    letras = sorted(fq)
    larg, alt = W * len(letras) * zoom, H * zoom
    fundo = (72, 72, 80, 255)
    linhas = []
    for y in range(alt):
        linha = []
        for i, letra in enumerate(letras):
            for x in range(W * zoom):
                px = fq[letra][y // zoom][x // zoom]
                linha.append(px if px[3] else (fundo if y // zoom < 62 else (50, 44, 40, 255)))
        linhas.append(linha)
    with open(caminho, "wb") as fh:
        fh.write(png(larg, alt, linhas))


if __name__ == "__main__":
    destino = sys.argv[1] if len(sys.argv) > 1 else "previa_zumbi.png"
    previa(destino)
    print("Prévia:", destino)
