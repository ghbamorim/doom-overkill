# doom-mods

## Fortaleza Antiga (FORTE01)

Mapa para Doom 2 / GZDoom. O Doomguy é pacifista e desarmado e precisa cruzar uma fortaleza cheia de imps. Só quando fica encurralado entra no **modo fúria**: fica imortal, com berserk, SSG, minigun e lança-foguetes. Com o Brutal Doom v21 também ganha chutes, fatalities e agarrar inimigos.

### Código (versionado)

- `fortaleza_src/gerar_mapa.py`: gera o mapa (UDMF) e empacota `fortaleza.pk3`.
- `fortaleza_src/ZSCRIPT.zs`: regras do modo pacifista e do modo fúria, diretor de hordas e músicas.
- `fortaleza_src/MAPINFO.txt`: definição do mapa e do episódio.
- `Jogar Fortaleza (*.bat)`: atalhos para iniciar o jogo.

### Arquivos necessários (não versionados)

Coloque estes arquivos na raiz da pasta:

- GZDoom 4.12: `gzdoom.exe`, `gzdoom.pk3`, `zmusic.dll`, `openal32.dll`, `libsndfile-1.dll`, `lights.pk3`, `brightmaps.pk3`, `game_support.pk3`, `game_widescreen_gfx.pk3`, `soundfonts/` e `fm_banks/`.
- `DOOM2.WAD` para jogar, e `DOOM.WAD`, de onde o gerador tira a música E1M5.
- `brutalv21.pk3` (Brutal Doom v21).
- `fury-music.mp3`, a música do modo fúria.

### Gerar e jogar

```powershell
cd fortaleza_src
python gerar_mapa.py
```

Depois abra `Jogar Fortaleza (Brutal Doom).bat`.

Para testar a fúria, digite `netevent furia_teste` no console.
