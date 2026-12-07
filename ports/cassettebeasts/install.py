#!/usr/bin/env python3
"""Встановлення профілю Mali для наявного порту Cassette Beasts."""

import argparse
import re
import shutil
import stat
import tempfile
from pathlib import Path


LAUNCH = (
    'pm_platform_helper "$godot_dir/$BINARY"\n'
    '"$godot_dir/$BINARY" --video-driver GLES3 --resolution "${DISPLAY_WIDTH}x${DISPLAY_HEIGHT}" '
    '--main-pack "$GAMEDIR/gamedata/CassetteBeasts.pck"\n'
)


def launcher_with_profile(old: str, block: str) -> str:
    if block in old:
        return old
    if "mali-g2p0" in old:
        prefix, marker, tail = old.partition("render_env=()\n")
        previous, end, suffix = tail.partition('\n$ESUDO umount "$godot_dir"\n')
        if marker and end:
            # Рання збірка мала ті самі команди з пошкодженим кодуванням повідомлення.
            messages = r"(?m)^ *#.*\n|^ *echo '.*v1: Mali g2p0 \(RG353V\)'\n"
            if re.sub(messages, "", marker + previous) == re.sub(messages, "", block):
                return prefix + block + end + suffix
    elif old.count(LAUNCH) == 1:
        return old.replace(LAUNCH, block)
    raise ValueError("Структура launcher відрізняється від перевіреної.")


def install(launcher: Path) -> Path | None:
    old = launcher.read_text(encoding="utf-8")
    block = Path(__file__).with_name("mali-launch.bash").read_text(encoding="utf-8")
    updated = launcher_with_profile(old, block)
    if updated == old:
        return None

    port = launcher.parent / "cassettebeasts"
    if not port.is_dir():
        raise ValueError("Поруч із launcher має бути каталог cassettebeasts.")

    backup_root = port / "addon-backups"
    backup_root.mkdir(exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix="mali-g2p0-", dir=backup_root)) / launcher.name
    shutil.copy2(launcher, backup)
    with tempfile.NamedTemporaryFile(dir=launcher.parent, delete=False) as temp:
        pending = Path(temp.name)
    try:
        pending.write_bytes(updated.encode("utf-8"))
        pending.chmod(stat.S_IMODE(launcher.stat().st_mode))
        pending.replace(launcher)
    finally:
        pending.unlink(missing_ok=True)
    return backup


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("launcher", type=Path, help="Шлях до Cassette Beasts.sh")
    args = parser.parse_args()
    try:
        backup = install(args.launcher)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    if backup:
        print(f"Профіль Mali g2p0 встановлено. Резервна копія: {backup}")
    else:
        print("Профіль Mali g2p0 уже встановлено.")


if __name__ == "__main__":
    main()
