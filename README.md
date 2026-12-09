# Doom Overkill

## Fortaleza Antiga (map FORTE01)

A Doom II / GZDoom map about a pacifist Doomguy. He starts unarmed and has to cross an ancient fortress swarming with imps. He cannot shoot, punch or kick, only run.

When he gets cornered, **FURY MODE** kicks in. He becomes invulnerable, goes berserk and gets the super shotgun, minigun and rocket launcher. With Brutal Doom v21 he can also kick, grab enemies and perform fatalities.

### What is in this repository

Only source code. No game data, engine files or copyrighted music are included.

- `fortaleza_src/gerar_mapa.py`: generates the map (UDMF) and builds the packages.
- `fortaleza_src/ZSCRIPT.zs`: pacifist and fury rules, horde director and music.
- `fortaleza_src/MAPINFO.txt`: map and episode definition.
- `Jogar Fortaleza (*.bat)`: Windows launchers.

### Files you must provide

Copy these into the repository root. They are ignored by git.

| File | Purpose |
|------|---------|
| GZDoom 4.12+ (`gzdoom.exe`, `gzdoom.pk3`, its DLLs and `soundfonts/`) | Engine |
| `DOOM2.WAD` | IWAD (required) |
| `brutalv21.pk3` | Brutal Doom v21 (optional, for the Brutal Doom launcher) |
| `DOOM.WAD` | Optional. The build extracts the E1M5 music from it. |
| `fury-music.mp3` | Optional. Any MP3 of your choice, played in a loop during fury mode. |

### Music

The level picks at random between three tracks:

- **Into Sandy's City** (MAP09)
- **The Demon's Dead** (MAP10/16)
- **Suspense** (E1M5)

The first two are read directly from your `DOOM2.WAD`. **Suspense** is extracted at build time from your own `DOOM.WAD`.

For the fury mode soundtrack, place an MP3 file named exactly **`fury-music.mp3`** in the repository root before building. It plays from the start, in a loop, each time fury mode begins.

The extracted tracks and the MP3 are packed into `fortaleza_music.pk3`. This local package is for your own use only: do not commit or redistribute it. If `DOOM.WAD` or the MP3 is missing, the mod still works. It skips the missing track, and fury mode keeps the normal music playing.

### Build and play

```powershell
cd fortaleza_src
python gerar_mapa.py
```

This creates:

- `fortaleza.pk3`: the map and scripts.
- `fortaleza_music.pk3`: your local music.

Then run `Jogar Fortaleza (Brutal Doom).bat` or `Jogar Fortaleza (Doom 2 normal).bat`. Both load `fortaleza_music.pk3` when it exists.

To trigger fury mode right away while testing, open the console and type `netevent furia_teste`.
