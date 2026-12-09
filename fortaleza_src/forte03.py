"""
FORTE03 - Teste do Zumbi: arena pequena para testar o monstro novo.

Todo imp deste mapa (os colocados aqui e os das hordas) vira ZumbiFortaleza, que
não atira: só arranha e morde. As regras de sempre continuam (pacifista, fúria).

Mapa (células de 32 unidades; x para leste, y para norte):

          fim (saída)
             │
    ┌──── arena ────┐      (céu aberto, quatro pilares)
    └───────┬───────┘
         corredor
             │
          início
"""
from mapa_grade import Mapa, SKY

IMP = 3001                       # vira zumbi neste mapa
HORDA = 30100
TORCH_RED, CANDELABRA, BARREL_FIRE = 46, 35, 70


def criar():
    m = Mapa("FORTE03")
    m.setores = {
        # nome:       floor, ceil, chão,       teto,      parede,     luz
        "inicio":    (0, 160, "MFLR8_3",  "CEIL5_2", "GSTONE2",  160),
        "corredor":  (0, 128, "MFLR8_3",  "CEIL5_2", "GSTONE2",  128),
        "arena":     (0, 256, "RROCK16",  SKY,       "GSTVINE1", 176),
        "passagem":  (0, 128, "DEM1_5",   "CEIL5_2", "MARBLE1",  128),
        "fim":       (0, 192, "FLOOR7_2", "CEIL5_2", "BIGBRIK2", 208),
    }

    m.rect(6, 0, 14, 6, "inicio")
    m.rect(9, 6, 11, 10, "corredor")
    m.rect(0, 10, 20, 32, "arena")
    for x, y in ((4, 16), (14, 16), (4, 25), (14, 25)):
        m.rect(x, y, x + 2, y + 2, None)      # pilares
    m.rect(9, 32, 11, 35, "passagem")
    m.rect(7, 35, 13, 39, "fim")

    m.thing(10, 2, 1, 90)                     # jogador, olhando para o norte

    zumbis = [(3, 12), (8, 13), (12, 13), (17, 12), (2, 20), (7, 20), (12, 21), (18, 20),
              (9, 18), (10, 24), (2, 29), (7, 28), (13, 29), (17, 28), (10, 30), (16, 23)]
    for x, y in zumbis:
        m.thing(x, y, IMP, 270)

    # pontos de horda (arg0 = progresso 0..100)
    for x, y, prog in ((1, 11, 30), (19, 11, 30), (1, 31, 70), (19, 31, 70), (10, 21, 50)):
        m.thing(x, y, HORDA, 0, args=(prog,))

    for x, y in ((6, 5), (13, 5), (1, 10), (19, 10), (1, 31), (19, 31)):
        m.thing(x, y, TORCH_RED)
    for x, y in ((8, 38), (12, 38)):
        m.thing(x, y, CANDELABRA)
    for x, y in ((5, 15), (15, 15), (5, 27), (15, 27)):
        m.thing(x, y, BARREL_FIRE)

    def especial(p0, p1, f, b):
        if {f, b} == {"passagem", "fim"}:
            return {"special": 243, "playercross": True}    # Exit_Normal ao cruzar
        return None

    m.especial_linha = especial
    return m
