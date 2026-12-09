"""
Gera o mapa FORTE01 (formato UDMF) da "Fortaleza Antiga" e empacota tudo em fortaleza.pk3.

Uso:  python gerar_mapa.py
O mapa é desenhado numa grade de células de 32 unidades; cada célula pertence a um setor.
As paredes (linedefs) são criadas automaticamente nas fronteiras entre setores diferentes.
"""
import os
import struct
import zipfile
from collections import defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
S = 32  # tamanho da célula em unidades do Doom

# --------------------------------------------------------------------------
# Setores (propriedades). Chaves iguais em lugares diferentes = mesmo setor.
# --------------------------------------------------------------------------
SKY = "F_SKY1"
SETORES = {
    # nome:      floor, ceil, chão,      teto,      parede,     luz
    "start":    (0,   320, "RROCK19", SKY,       "STONE6",   192),
    "moat":     (-24, 320, "FWATER1", SKY,       "STONE7",   176),
    "bridge":   (0,   320, "FLOOR7_2", SKY,      "STONE7",   192),
    "gate":     (0,   136, "MFLR8_1", "CEIL5_2", "STONE6",   144),
    "court":    (0,   320, "RROCK16", SKY,       "STONE7",   176),
    "alcove":   (0,   128, "MFLR8_1", "CEIL5_2", "GSTONE1",  112),
    "hallent":  (0,   144, "MFLR8_1", "CEIL5_2", "GSTONE1",  144),
    "hall":     (0,   288, "FLOOR7_2", "CEIL5_2", "MARBLE1", 160),
    "niche":    (0,   144, "DEM1_5",  "CEIL5_2", "MARBLE2",  112),
    "dais":     (16,  288, "DEM1_5",  "CEIL5_2", "MARBLE1",  176),
    "cata":     (16,  144, "MFLR8_3", "CEIL5_2", "GSTONE2",  104),
    "deadend":  (16,  128, "MFLR8_3", "CEIL5_2", "GSTVINE1",  88),
    "crypt":    (16,  192, "DEM1_5",  "CEIL5_2", "MARBLE3",  128),
    "ramp":     (144, 400, "RROCK09", SKY,       "STONE7",   200),
    "tower":    (144, 288, "MFLR8_1", "CEIL5_2", "STONE6",   144),
    "keep":     (144, 320, "FLOOR7_2", "CEIL5_2", "BIGBRIK2", 144),
    "exitsw":   (144, 216, "DEM1_5",  "CEIL5_2", "BIGBRIK2", 160),
}
# Degraus da escada (catacumbas -> muralha)
for i in range(1, 9):
    f = 16 + 16 * i
    SETORES[f"step{i}"] = (f, f + 128, "FLAT5_1", "CEIL5_2", "STONE6", 128)
RISER = {f"step{i}": "STEP1" for i in range(1, 9)}

# --------------------------------------------------------------------------
# Grade
# --------------------------------------------------------------------------
grid = {}


def rect(x0, y0, x1, y1, key):
    """Preenche células [x0,x1) x [y0,y1) com o setor key (None = vazio/parede)."""
    for x in range(x0, x1):
        for y in range(y0, y1):
            if key is None:
                grid.pop((x, y), None)
            else:
                grid[(x, y)] = key


# A. Pátio de chegada, fosso e ponte
rect(0, 40, 14, 60, "start")
rect(14, 28, 30, 72, "moat")
rect(14, 46, 30, 54, "bridge")
# B. Portão da fortaleza
rect(30, 46, 34, 54, "gate")
# C. Pátio interno com ruínas
rect(34, 18, 74, 82, "court")
for (px, py) in [(42, 28), (42, 70), (50, 38), (50, 60), (58, 28), (58, 70), (66, 40), (66, 58)]:
    rect(px, py, px + 2, py + 2, None)  # colunas em ruínas
for ax in (38, 50, 62):
    rect(ax, 82, ax + 4, 86, "alcove")  # alcovas norte
    rect(ax, 14, ax + 4, 18, "alcove")  # alcovas sul
# D. Entrada do grande salão (gargalo)
rect(74, 47, 82, 53, "hallent")
# E. Grande salão
rect(82, 30, 120, 70, "hall")
for cx in (88, 96, 104, 112):
    for cy in (38, 60):
        rect(cx, cy, cx + 2, cy + 2, None)  # colunas
for nx in (88, 96, 104, 112):
    rect(nx, 70, nx + 4, 73, "niche")
    rect(nx, 27, nx + 4, 30, "niche")
rect(114, 42, 120, 58, "dais")
# F. Catacumbas (anel em volta da cripta + becos sem saída)
rect(120, 47, 136, 53, "cata")      # entrada
rect(132, 24, 136, 76, "cata")      # corredor oeste do anel
rect(132, 24, 156, 28, "cata")      # sul
rect(132, 72, 156, 76, "cata")      # norte
rect(152, 24, 156, 76, "cata")      # leste
rect(136, 48, 140, 52, "cata")      # ligação com a cripta
rect(148, 48, 152, 52, "cata")
rect(140, 44, 148, 56, "crypt")
rect(124, 64, 132, 68, "deadend")   # becos sem saída
rect(124, 32, 132, 36, "deadend")
rect(140, 76, 144, 82, "deadend")
rect(144, 18, 148, 24, "deadend")
rect(156, 48, 160, 52, "cata")      # saída leste
# G. Escadaria até a muralha (estreita)
for i in range(1, 9):
    rect(160 + 2 * (i - 1), 48, 160 + 2 * i, 52, f"step{i}")
# H. Caminho da muralha com duas torres
rect(176, 47, 224, 53, "ramp")
rect(186, 38, 194, 62, "tower")
rect(206, 38, 214, 62, "tower")
# I. Torre de menagem (saída)
rect(224, 38, 244, 62, "keep")
rect(244, 48, 245, 52, "exitsw")

# --------------------------------------------------------------------------
# Coisas (things)
# --------------------------------------------------------------------------
IMP, DEMON, KNIGHT, SPECTRE = 3001, 3002, 69, 58
HORDA = 30100          # ponto de surgimento de hordas (definido em ZSCRIPT/MAPINFO)
TORCH_RED, TORCH_SHORT, CANDELABRA, BARREL_FIRE = 46, 57, 35, 70

things = []


def thing(cx, cy, t, ang=0):
    things.append((cx * S + S / 2 if isinstance(cx, int) else cx * S,
                   cy * S + S / 2 if isinstance(cy, int) else cy * S, t, ang))


thing(4, 50, 1, 0)  # jogador

# Monstros iniciais: (célula x, célula y, tipo)
mons = []
# fosso: imps que cercam a ponte
mons += [(16, 32, IMP), (20, 36, IMP), (26, 33, IMP), (17, 66, IMP), (23, 64, IMP), (28, 68, IMP),
         (24, 40, IMP), (20, 60, IMP)]
# pátio
mons += [(40, 24, IMP), (46, 34, IMP), (54, 26, IMP), (62, 34, IMP), (70, 24, IMP), (40, 76, IMP),
         (46, 66, IMP), (54, 74, IMP), (62, 66, IMP), (70, 76, IMP), (56, 50, IMP), (64, 50, IMP),
         (48, 50, DEMON), (60, 44, DEMON), (60, 56, DEMON), (70, 50, DEMON)]
# salão
for x in (86, 92, 100, 108, 116):
    mons += [(x, 34, IMP), (x, 66, IMP)]
mons += [(92, 50, IMP), (100, 46, IMP), (100, 54, IMP), (108, 50, IMP), (116, 50, IMP),
         (90, 44, DEMON), (98, 56, DEMON), (106, 44, DEMON), (110, 56, DEMON), (117, 46, DEMON)]
# catacumbas
mons += [(134, 30, IMP), (134, 40, IMP), (134, 62, IMP), (134, 70, IMP), (140, 26, IMP),
         (148, 26, IMP), (140, 74, IMP), (148, 74, IMP), (154, 34, IMP), (154, 66, IMP),
         (142, 50, IMP), (146, 50, IMP), (134, 50, DEMON), (154, 50, DEMON), (144, 46, DEMON),
         (144, 54, DEMON)]
# muralha e torres
mons += [(180, 50, IMP), (184, 48, IMP), (190, 41, IMP), (190, 59, IMP), (188, 44, IMP), (192, 56, IMP),
         (198, 50, IMP), (202, 49, IMP), (210, 41, IMP), (210, 59, IMP), (208, 45, IMP), (212, 55, IMP),
         (218, 50, IMP), (190, 50, DEMON), (210, 50, DEMON)]
# torre de menagem
mons += [(228, 42, IMP), (228, 58, IMP), (234, 40, IMP), (234, 60, IMP), (240, 42, IMP), (240, 58, IMP),
         (232, 50, IMP), (236, 46, IMP), (236, 54, IMP), (238, 50, IMP),
         (230, 46, KNIGHT), (230, 54, KNIGHT), (241, 50, KNIGHT), (226, 50, DEMON)]
for (x, y, t) in mons:
    thing(x, y, t, 180)

# Pontos de horda (o "diretor" do ZScript escolhe entre eles conforme a posição do jogador)
hordas = [
    (16, 30), (28, 30), (16, 70), (28, 70),                         # cantos do fosso
    (40, 84), (52, 84), (64, 84), (40, 15), (52, 15), (64, 15),     # alcovas do pátio
    (36, 20), (72, 20), (36, 80), (72, 80),                         # cantos do pátio
    (90, 71), (98, 71), (106, 71), (114, 71),                       # nichos do salão
    (90, 28), (98, 28), (106, 28), (114, 28),
    (84, 32), (84, 68),
    (126, 66), (126, 34), (142, 80), (146, 20),                     # becos das catacumbas
    (142, 46), (146, 54), (134, 26), (154, 74),
    (190, 40), (190, 60), (210, 40), (210, 60),                     # torres
    (226, 40), (226, 60), (242, 40), (242, 60),                     # menagem
]
for (x, y) in hordas:
    thing(x, y, HORDA, 0)
for (x, y, t) in mons:
    assert (x, y) in grid, f"monstro fora do mapa em {(x, y)}"
for (x, y) in hordas:
    assert (x, y) in grid, f"ponto de horda fora do mapa em {(x, y)}"

# Decoração
for (x, y) in [(2, 41), (2, 58), (12, 41), (12, 58)]:
    thing(x, y, TORCH_RED)
for (x, y) in [(35, 19), (72, 19), (35, 80), (72, 80), (44, 50), (68, 50)]:
    thing(x, y, BARREL_FIRE)
for cx in (88, 96, 104, 112):
    thing(cx + 2, 40, TORCH_SHORT)
    thing(cx + 2, 59, TORCH_SHORT)
for (x, y) in [(118, 43), (118, 56), (142, 45), (146, 45), (142, 55), (146, 55), (243, 39), (243, 60),
               (225, 39), (225, 60)]:
    thing(x, y, CANDELABRA if x < 200 else TORCH_RED)

# --------------------------------------------------------------------------
# Geração das linhas a partir da grade
# --------------------------------------------------------------------------
# Cada aresta unitária: (ponto inicial, ponto final, setor da frente, setor de trás)
# A frente fica à direita do sentido v1->v2.
edges = []
xs = [c[0] for c in grid]
ys = [c[1] for c in grid]
for x in range(min(xs), max(xs) + 2):
    for y in range(min(ys), max(ys) + 2):
        here = grid.get((x, y))
        west = grid.get((x - 1, y))
        south = grid.get((x, y - 1))
        # aresta vertical em x, entre (x-1,y) e (x,y)
        if here != west:
            if here is not None and west is not None:
                a, b = sorted([here, west])
                if a == here:   # frente = leste -> sentido norte
                    edges.append(((x, y), (x, y + 1), here, west))
                else:           # frente = oeste -> sentido sul
                    edges.append(((x, y + 1), (x, y), west, here))
            elif here is not None:
                edges.append(((x, y), (x, y + 1), here, None))
            else:
                edges.append(((x, y + 1), (x, y), west, None))
        # aresta horizontal em y, entre (x,y-1) e (x,y)
        if here != south:
            if here is not None and south is not None:
                a, b = sorted([here, south])
                if a == south:  # frente = sul -> sentido leste
                    edges.append(((x, y), (x + 1, y), south, here))
                else:           # frente = norte -> sentido oeste
                    edges.append(((x + 1, y), (x, y), here, south))
            elif south is not None:
                edges.append(((x, y), (x + 1, y), south, None))
            else:
                edges.append(((x + 1, y), (x, y), here, None))

# Junta arestas colineares consecutivas (só passando por vértices de grau 2)
grau = defaultdict(int)
for (p, q, f, b) in edges:
    grau[p] += 1
    grau[q] += 1
start_at = {}
for e in edges:
    start_at.setdefault((e[0], e[2], e[3]), []).append(e)
usado = set()
linhas = []
inicio_de = {}
for e in edges:
    inicio_de[(e[0], e[2], e[3])] = e
fim_em = {}
for e in edges:
    fim_em[(e[1], e[2], e[3])] = e


def direcao(e):
    return (e[1][0] - e[0][0], e[1][1] - e[0][1])


for e in edges:
    if id(e) in usado:
        continue
    # anda para trás até o começo da sequência
    cur = e
    while True:
        prev = fim_em.get((cur[0], cur[2], cur[3]))
        if prev is None or id(prev) in usado or direcao(prev) != direcao(cur) or grau[cur[0]] != 2:
            break
        cur = prev
    p0 = cur[0]
    f, b = cur[2], cur[3]
    d = direcao(cur)
    usado.add(id(cur))
    p1 = cur[1]
    while True:
        nxt = inicio_de.get((p1, f, b))
        if nxt is None or id(nxt) in usado or direcao(nxt) != d or grau[p1] != 2:
            break
        usado.add(id(nxt))
        p1 = nxt[1]
    linhas.append((p0, p1, f, b))

# --------------------------------------------------------------------------
# Validação de texturas contra o DOOM2.WAD
# --------------------------------------------------------------------------


def ler_nomes_doom2():
    caminho = os.path.join(RAIZ, "DOOM2.WAD")
    with open(caminho, "rb") as fh:
        d = fh.read()
    _, n, o = struct.unpack("<4sii", d[:12])
    lumps = [struct.unpack("<ii8s", d[o + 16 * i:o + 16 * i + 16]) for i in range(n)]
    nomes = [l[2].rstrip(b"\0").decode() for l in lumps]
    tx = lumps[nomes.index("TEXTURE1")]
    blob = d[tx[0]:tx[0] + tx[1]]
    cnt = struct.unpack("<i", blob[:4])[0]
    offs = struct.unpack("<%di" % cnt, blob[4:4 + 4 * cnt])
    texs = {blob[x:x + 8].rstrip(b"\0").decode() for x in offs}
    fs, fe = nomes.index("F_START"), nomes.index("F_END")
    return texs, set(nomes[fs:fe])


texs, flats = ler_nomes_doom2()
for k, (fl, ce, ff, cf, wt, li) in SETORES.items():
    assert ff in flats and cf in flats, (k, ff, cf)
    assert wt in texs, (k, wt)
for t in set(RISER.values()) | {"SW1GSTON"}:
    assert t in texs, t

# --------------------------------------------------------------------------
# Escrita do TEXTMAP
# --------------------------------------------------------------------------
chaves = sorted(set(grid.values()))
idx_setor = {k: i for i, k in enumerate(chaves)}
vert_idx = {}
vertices = []


def V(p):
    if p not in vert_idx:
        vert_idx[p] = len(vertices)
        vertices.append(p)
    return vert_idx[p]


out = ['namespace = "zdoom";', ""]
sidedefs = []
linedefs = []
xmax_exit = max(x for (x, y), k in grid.items() if k == "exitsw") + 1


def side(setor, vizinho):
    fl, ce, ff, cf, wt, li = SETORES[setor]
    s = {"sector": idx_setor[setor]}
    if vizinho is None:
        s["texturemiddle"] = wt
    else:
        s["texturetop"] = wt
        s["texturebottom"] = RISER.get(vizinho, wt)
    return s


n_saida = 0
for (p0, p1, f, b) in linhas:
    ld = {"v1": V(p0), "v2": V(p1)}
    ld["sidefront"] = len(sidedefs)
    sidedefs.append(side(f, b))
    if b is None:
        ld["blocking"] = True
        # interruptor de saída na parede leste do nicho final
        if f == "exitsw" and p0[0] == p1[0] == xmax_exit:
            sidedefs[-1]["texturemiddle"] = "SW1GSTON"
            ld["special"] = 243       # Exit_Normal
            ld["playeruse"] = True
            n_saida += 1
    else:
        ld["sideback"] = len(sidedefs)
        sidedefs.append(side(b, f))
        ld["twosided"] = True
        ld["dontpegtop"] = True
        if b in RISER or f in RISER:
            ld["dontpegbottom"] = False
    linedefs.append(ld)
assert n_saida >= 1, "interruptor de saída não foi criado"


def bloco(nome, campos):
    linhas_b = [f"{nome}", "{"]
    for k, v in campos.items():
        if isinstance(v, bool):
            v = "true" if v else "false"
        elif isinstance(v, str):
            v = f'"{v}"'
        elif isinstance(v, float):
            v = f"{v:.3f}"
        linhas_b.append(f"{k} = {v};")
    linhas_b.append("}")
    return "\n".join(linhas_b)


for (x, y, t, ang) in things:
    out.append(bloco("thing", {
        "x": float(x), "y": float(y), "angle": int(ang), "type": t,
        "skill1": True, "skill2": True, "skill3": True, "skill4": True, "skill5": True,
        "single": True, "coop": True, "dm": True,
        "class1": True, "class2": True, "class3": True, "class4": True,
    }))
for (vx, vy) in vertices:
    out.append(bloco("vertex", {"x": float(vx * S), "y": float(vy * S)}))
for ld in linedefs:
    out.append(bloco("linedef", ld))
for sd in sidedefs:
    out.append(bloco("sidedef", sd))
for k in chaves:
    fl, ce, ff, cf, wt, li = SETORES[k]
    out.append(bloco("sector", {
        "heightfloor": fl, "heightceiling": ce, "texturefloor": ff,
        "textureceiling": cf, "lightlevel": li,
    }))
textmap = "\n".join(out) + "\n"


def wad(lumps):
    """Monta um PWAD simples."""
    dados = b""
    dir_ = b""
    pos = 12
    for nome, conteudo in lumps:
        dir_ += struct.pack("<ii8s", pos, len(conteudo), nome.encode())
        dados += conteudo
        pos += len(conteudo)
    return struct.pack("<4sii", b"PWAD", len(lumps), 12 + len(dados)) + dados + dir_


mapa_wad = wad([("FORTE01", b""), ("TEXTMAP", textmap.encode()), ("ENDMAP", b"")])

# --------------------------------------------------------------------------
# Músicas: normais (MUS, aleatórias) + música da fúria (mp3)
# --------------------------------------------------------------------------


def ler_lump(wad_path, nome):
    with open(wad_path, "rb") as fh:
        d = fh.read()
    _, n, o = struct.unpack("<4sii", d[:12])
    for i in range(n):
        pos, tam, nm = struct.unpack("<ii8s", d[o + 16 * i:o + 16 * i + 16])
        if nm.rstrip(bytes([0])).decode() == nome:
            return d[pos:pos + tam]
    raise KeyError(f"{nome} não encontrado em {wad_path}")


def duracao_mus(b):
    """Duração de uma música MUS em tics de 1/140 s."""
    assert b[:4] == b"MUS" + bytes([0x1A])
    tam, ini = struct.unpack("<HH", b[4:8])
    i, fim, t = ini, ini + tam, 0
    while i < fim:
        ev = b[i]
        i += 1
        tipo = (ev >> 4) & 7
        if tipo == 0 or tipo in (2, 3):
            i += 1
        elif tipo == 1:
            nota = b[i]
            i += 1
            if nota & 0x80:
                i += 1
        elif tipo == 4:
            i += 2
        elif tipo == 6:
            break
        if ev & 0x80:
            d = 0
            while True:
                x = b[i]
                i += 1
                d = d * 128 + (x & 0x7F)
                if not x & 0x80:
                    break
            t += d
    return t


# Nenhuma música protegida por direitos autorais fica no repositório nem no
# fortaleza.pk3. D_IN_CIT e D_DEAD já estão no DOOM2.WAD (a IWAD carregada).
# D_E1M5 é extraída do DOOM.WAD do próprio usuário, e a música da fúria vem do
# fury-music.mp3 dele. As duas vão para fortaleza_music.pk3, pacote local e
# opcional que nunca é versionado.
MUSICAS = [  # (lump, wad de origem, extrair para o pk3 local?, duração padrão em tics)
    ("D_IN_CIT", "DOOM2.WAD", False, 9835),  # Map 09 - Into Sandy's City
    ("D_DEAD", "DOOM2.WAD", False, 9275),    # Map 10/16 - The Demon's Dead
    ("D_E1M5", "DOOM.WAD", True, 5775),      # E1M5 - Suspense (vem do Doom 1)
]
musicas_locais = {}
duracoes = []
for nome, wadn, extrair, padrao in MUSICAS:
    caminho_wad = os.path.join(RAIZ, wadn)
    try:
        dados = ler_lump(caminho_wad, nome)
    except (OSError, KeyError):
        print(f"Aviso: {nome} não encontrado em {wadn}; usando duração padrão.")
        duracoes.append(padrao)
        continue
    duracoes.append(int(duracao_mus(dados) / 140 * 35) + 35)  # em tics de jogo, +1 s de folga
    if extrair:
        musicas_locais[f"music/{nome}.mus"] = dados
fury = os.path.join(RAIZ, "fury-music.mp3")
if os.path.exists(fury):
    with open(fury, "rb") as fh:
        musicas_locais["music/D_FURIA.mp3"] = fh.read()
else:
    print("Aviso: fury-music.mp3 não encontrado; o modo fúria ficará sem música própria.")

musicas_zs = "\n".join([
    "// Gerado por gerar_mapa.py - não editar à mão",
    "class MusicasFortaleza",
    "{",
    "\tstatic const String NOMES[] = {" + ", ".join(f'"{m[0]}"' for m in MUSICAS) + "};",
    "\tstatic const int TICS[] = {" + ", ".join(str(d) for d in duracoes) + "};",
    "}",
    "",
])
with open(os.path.join(AQUI, "musicas.zs"), "w", encoding="utf-8") as fh:
    fh.write(musicas_zs)
print("Durações (s):", [round(d / 35) for d in duracoes])

# Pacote do mod: só mapa e scripts, pode ser distribuído.
pk3 = os.path.join(RAIZ, "fortaleza.pk3")
with zipfile.ZipFile(pk3, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("maps/FORTE01.wad", mapa_wad)
    for nome in ("ZSCRIPT.zs", "musicas.zs", "MAPINFO.txt", "LANGUAGE.txt"):
        caminho = os.path.join(AQUI, nome)
        if os.path.exists(caminho):
            z.write(caminho, nome)

# Pacote local de músicas: só para uso próprio, nunca distribuir.
pk3_musica = os.path.join(RAIZ, "fortaleza_music.pk3")
if musicas_locais:
    with zipfile.ZipFile(pk3_musica, "w", zipfile.ZIP_DEFLATED) as z:
        for caminho_pk3, dados in musicas_locais.items():
            z.writestr(caminho_pk3, dados)
    print(f"Gerado (local, não distribuir): {pk3_musica}")
elif os.path.exists(pk3_musica):
    os.remove(pk3_musica)

print(f"Setores: {len(chaves)}  Linhas: {len(linedefs)}  Vértices: {len(vertices)}  Coisas: {len(things)}")
print(f"Gerado: {pk3}")
