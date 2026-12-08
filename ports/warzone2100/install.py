#!/usr/bin/env python3
"""Встановлює доповнення Warzone 2100 для RG353V зі збереженням початкового launcher."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


FILES = ('run-rg353v.bash', 'touch-pointer.py')
MARKER = '# Warzone 2100 RG353V'
ORIGINAL_DIR = 'GAMEDIR=/$directory/ports/warzone2100\n'
ORIGINAL_WESTON = 'if [ "$CFW_NAME" != "ROCKNIX" ]; then\n'
RESOLVE_DIR = '''if [ ! -d "$GAMEDIR" ]; then
  GAMEDIR="$(cd -- "$(dirname -- "$0")" && pwd)/warzone2100"
fi
'''
RUN = '''# Warzone 2100 RG353V 0.1.0
if [[ "$CFW_NAME" = UnofficialOS && "${DEVICE_CPU,,}" = rk3566 && "$DISPLAY_WIDTH" = 640 && "$DISPLAY_HEIGHT" = 480 ]]; then
  bash "$GAMEDIR/rg353v/run-rg353v.bash" "$GAMEDIR" "$CONFDIR" "$DEVICE_ARCH"
  game_status=$?
  pm_finish
  exit "$game_status"
fi

'''


def launcher_text(original):
    if MARKER in original:
        return original
    if original.count(ORIGINAL_DIR) != 1 or original.count(ORIGINAL_WESTON) != 1:
        raise ValueError('Структура Warzone2100.sh відрізняється від перевіреної.')
    return original.replace(ORIGINAL_DIR, ORIGINAL_DIR + RESOLVE_DIR).replace(ORIGINAL_WESTON, RUN + ORIGINAL_WESTON)


def replace_file(destination, content, mode=0o644, *, validate_shell=False):
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(content)
    try:
        temporary.chmod(mode)
        if validate_shell:
            subprocess.run(['bash', '-n', temporary], check=True)
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def install(launcher, library):
    game_dir = launcher.parent / 'warzone2100'
    if not (game_dir / 'game/bin/warzone2100').is_file():
        raise ValueError('Поряд із launcher має бути встановлений порт Warzone 2100.')
    script = launcher_text(launcher.read_text(encoding='utf-8'))
    library_bytes = library.read_bytes() if library else None
    if library_bytes is not None and (library_bytes[:6] != b'\x7fELF\x02\x01' or library_bytes[18:20] != b'\xb7\x00'):
        raise ValueError('Потрібна бібліотека libtheoradec.so.1 для AArch64.')

    addon = game_dir / 'rg353v'
    addon.mkdir(exist_ok=True)
    original = addon / 'Warzone2100.sh.original'
    if not original.exists():
        shutil.copy2(launcher, original)
    for name in FILES:
        replace_file(addon / name, Path(__file__).with_name(name).read_bytes(), validate_shell=name.endswith('.bash'))
    if library_bytes is not None:
        (addon / 'lib').mkdir(exist_ok=True)
        replace_file(addon / 'lib/libtheoradec.so.1', library_bytes)
    replace_file(launcher, script.encode('utf-8'), 0o755, validate_shell=True)
    return original


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('launcher', type=Path)
    parser.add_argument('--theoradec', type=Path, help='Шлях до libtheoradec.so.1 для AArch64')
    args = parser.parse_args()
    try:
        original = install(args.launcher, args.theoradec)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Помилка встановлення: {error}\n')
    print(f'Доповнення встановлено. Початковий launcher збережено в {original}')


if __name__ == '__main__':
    main()
