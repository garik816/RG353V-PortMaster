#!/usr/bin/env python3
"""Встановлює виправлення запуску OpenRA на RG353V."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


VERSION_MARKER = 'OpenRA RG353V v1'
GAME_DIR = 'GAMEDIR=/$directory/ports/openra\n'
PROFILE = 'bind_directories ~/.config/openra "$CONFDIR"'
SELECTOR = 'source $controlfolder/runtimes/"love_11.5"/love.txt\n'
SELECTION = 'GAMEMOD="$(cat selected_game)"\nrm -rf "selected_game"\n'
ENGINE = './$BINARY Game.CompatibilityMode=$COMPATIBILITY_MODE Game.Mod=$GAMEMOD\n'

COMPAT_PROFILE = '''UOS_RK3566=
if [[ "$CFW_NAME" = UnofficialOS && "${DEVICE_CPU,,}" = rk3566 ]]; then
  UOS_RK3566=1
  export SDL_VIDEODRIVER=KMSDRM SDL_AUDIODRIVER=alsa
  export LD_LIBRARY_PATH="$GAMEDIR/uos-libs${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
else
  bind_directories ~/.config/openra "$CONFDIR"
fi'''

COMPAT_ENGINE = r'''if [ -n "$UOS_RK3566" ]; then
  # Профіль AmberELEC вибирає GLES без створення пробного вікна SDL.
  oal_dir=$(mktemp -d /tmp/openra-oal.XXXXXX) || exit 1
  if ! ln -s /usr/lib/libopenal.so.1 "$oal_dir/soft_oal.so"; then
    rmdir "$oal_dir"
    exit 1
  fi
  echo 'OpenRA RG353V v1 — KMSDRM, OpenGL ES, OpenAL з прошивки'
  env LD_LIBRARY_PATH="$oal_dir:$LD_LIBRARY_PATH" "./$BINARY" \
    Game.CompatibilityMode=AmberELEC "Game.Mod=$GAMEMOD" "Engine.SupportDir=$CONFDIR" \
    Graphics.GLProfile=Embedded Graphics.Mode=Fullscreen Graphics.HardwareCursors=False
  rm -f -- "$oal_dir/soft_oal.so"
  rmdir "$oal_dir"
else
  "./$BINARY" "Game.CompatibilityMode=$COMPATIBILITY_MODE" "Game.Mod=$GAMEMOD"
fi
'''


def launcher_text(original):
    if VERSION_MARKER in original:
        return original
    changes = {
        GAME_DIR: GAME_DIR + '''if [ ! -d "$GAMEDIR" ]; then
  GAMEDIR="$(cd -- "$(dirname -- "$0")" && pwd)/openra"
fi
cd "$GAMEDIR" || exit 1
''',
        PROFILE: COMPAT_PROFILE,
        SELECTOR: 'rm -f -- selected_game\nsource "$controlfolder/runtimes/love_11.5/love.txt"\n',
        SELECTION: '''[ -s selected_game ] || exit 0
GAMEMOD="$(cat selected_game)"
rm -f -- selected_game
case "$GAMEMOD" in
  cnc|d2k|hv|ra|gen) ;;
  *) echo "Невідомий мод OpenRA $GAMEMOD"; exit 1 ;;
esac
''',
        ENGINE: COMPAT_ENGINE,
    }
    for source, replacement in changes.items():
        if original.count(source) != 1:
            raise ValueError('Структура OpenRA.sh відрізняється від перевіреної.')
        original = original.replace(source, replacement, 1)
    return original


def install(launcher, library):
    port = launcher.parent / 'openra'
    if not (port / 'main.lua').is_file():
        raise ValueError('Поряд із launcher має бути встановлений порт OpenRA.')
    patched = launcher_text(launcher.read_text(encoding='utf-8'))
    if library:
        header = library.read_bytes()[:20]
        if header[:6] != b'\x7fELF\x02\x01' or header[18:20] != b'\xb7\x00':
            raise ValueError('Потрібна бібліотека libtheoradec.so.1 для AArch64.')
    with tempfile.NamedTemporaryFile(dir=launcher.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(patched.encode('utf-8'))
    try:
        temporary.chmod(0o755)
        subprocess.run(['bash', '-n', temporary], check=True)
        libs = port / 'uos-libs'
        libs.mkdir(exist_ok=True)
        original = libs / 'OpenRA.sh.original'
        if not original.exists():
            shutil.copy2(launcher, original)
        if library:
            destination = libs / 'libtheoradec.so.1'
            if library.resolve() != destination.resolve():
                shutil.copy2(library, destination)
        os.replace(temporary, launcher)
        return original
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('launcher', type=Path)
    parser.add_argument('--theoradec', type=Path, help='Шлях до libtheoradec.so.1 для AArch64')
    args = parser.parse_args()
    try:
        original = install(args.launcher, args.theoradec)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Помилка встановлення: {error}\n')
    print(f'Виправлення встановлено. Початковий launcher збережено в {original}')


if __name__ == '__main__':
    main()
