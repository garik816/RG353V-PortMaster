#!/usr/bin/env python3
"""Встановлення сенсорного керування FTLHELM 1.0.2 для FTL."""

import argparse
import hashlib
import re
import shutil
import stat
import tempfile
import zipfile
from io import BytesIO
from pathlib import Path


ARCHIVE_SHA256 = "45cd506b0e15003820a10bb54b48934c15fc8742325c05ee458902c6c753cd35"
CONFIG = re.compile(r"^\[config\]\n(.*?)(?=^\[|\Z)", re.MULTILINE | re.DOTALL)
SETTING = re.compile(r"(?m)^([a-z0-9_]+)[ \t]*=[ \t]*(.*)$")
SDL_TOUCH = "export SDL_TOUCH_MOUSE_EVENTS=0\n"
KMSDRM = '''# На RK3566 з UnofficialOS прямий KMSDRM працює з EGL Mali.
if [[ "$CFW_NAME" = "UnofficialOS" && "${DEVICE_CPU,,}" = "rk3566" ]]; then
  export SDL_VIDEODRIVER=KMSDRM
  export SDL_AUDIODRIVER=alsa
fi
'''


def upgrade_layout(old: str, defaults: str) -> str:
    config = CONFIG.search(old)
    if config is None:
        raise ValueError("У ftlhelm.ini відсутня секція [config].")
    settings = dict(SETTING.findall(config[1]))
    def integer(key: str, default: str) -> int:
        return int(settings.get(key, default).partition("#")[0])

    layout_version = integer("layout_version", "0")
    if layout_version > 7:
        raise ValueError("Цю версію ftlhelm.ini створено новішим FTLHELM.")

    if layout_version < 7:
        settings.update(
            layout_version="7",
            autopause=str(integer("autopause_wheel", "1") | (integer("autopause_aim", "0") << 1)),
            swap_buttons=str(integer("swap_ab", "0") | (integer("swap_xy", "0") << 1)),
            rumble=settings.get("rumble_strength", "0.4") if integer("rumble", "1") else "0",
        )
        default_config = CONFIG.search(defaults)
        if default_config is None:
            raise ValueError("В архіві FTLHELM відсутня стандартна конфігурація.")
        body = default_config[1]
    else:
        body = config[1]

    settings["touch"] = "1"
    body = SETTING.sub(lambda match: f"{match[1]} = {settings.get(match[1], match[2])}", body)
    if "touch" not in dict(SETTING.findall(body)):
        body = body.rstrip("\n") + "\ntouch = 1\n\n"
    result = old[: config.start(1)] + body + old[config.end(1) :]
    settings_wheel = "[wheel:settings]\nkind = settings\n"
    wheel = result.partition(settings_wheel)[2].partition("[")[0]
    if wheel and "set touch" not in wheel and not re.search(r"(?m)^up_right\s*=", wheel):
        result = result.replace(settings_wheel, settings_wheel + 'up_right = set touch "Touch"\n', 1)
    return result


def install(launcher: Path, archive: Path) -> Path | None:
    data = archive.read_bytes()
    if hashlib.sha256(data).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("Контрольна сума архіву FTLHELM 1.0.2 не збігається.")
    with zipfile.ZipFile(BytesIO(data)) as source:
        binary = source.read("ftl/ftlhelm.so")
        defaults = source.read("ftl/ftlhelm.ini").decode("utf-8")

    port = launcher.parent / "ftl"
    layer = port / "ftlhelm.so"
    layout = port / "ftlhelm.ini"
    script = launcher.read_text(encoding="utf-8")
    if 'BOX64_LD_PRELOAD=ftlhelm.so' not in script or script.count(SDL_TOUCH) != 1:
        raise ValueError("Структура launcher FTL відрізняється від перевіреної.")
    if "export SDL_VIDEODRIVER=KMSDRM" not in script:
        script = script.replace(SDL_TOUCH, SDL_TOUCH + "\n" + KMSDRM)
    upgraded = upgrade_layout(layout.read_text(encoding="utf-8"), defaults)
    replacements = {
        launcher: script.encode("utf-8"),
        layer: binary,
        layout: upgraded.encode("utf-8"),
    }
    changes = {path: content for path, content in replacements.items() if path.read_bytes() != content}
    if not changes:
        return None

    backup_root = port / "addon-backups"
    backup_root.mkdir(exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix="ftl-touch-", dir=backup_root))
    committed = []
    pending = {}
    try:
        for path, content in changes.items():
            shutil.copy2(path, backup / path.name)
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
                pending[path] = Path(file.name)
                file.write(content)
            pending[path].chmod(stat.S_IMODE(path.stat().st_mode))
        for path, staged in pending.items():
            staged.replace(path)
            committed.append(path)
    except OSError:
        for path in reversed(committed):
            shutil.copy2(backup / path.name, path)
        raise
    finally:
        for staged in pending.values():
            staged.unlink(missing_ok=True)
    return backup


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("launcher", type=Path, help="Шлях до FTL.sh")
    parser.add_argument("archive", type=Path, help="Офіційний ftlhelm-portmaster.zip для версії 1.0.2")
    args = parser.parse_args()
    try:
        backup = install(args.launcher, args.archive)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
        parser.exit(1, f"{error}\n")
    if backup:
        print(f"Сенсорне керування встановлено. Резервна копія: {backup}")
    else:
        print("Сенсорне керування вже налаштовано.")


if __name__ == "__main__":
    main()
