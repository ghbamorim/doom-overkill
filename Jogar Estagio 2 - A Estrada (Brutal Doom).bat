@echo off
cd /d "%~dp0"
set MUSIC=
if exist fortaleza_music.pk3 set MUSIC=fortaleza_music.pk3
start "" gzdoom.exe -iwad DOOM2.WAD -file brutalv21.pk3 fortaleza.pk3 %MUSIC% +map FORTE02
