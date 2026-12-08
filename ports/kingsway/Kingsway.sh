#!/bin/bash
# PORTMASTER: kingsway.zip, Kingsway.sh

set -o pipefail
game_dir=$(cd -- "$(dirname -- "$0")/kingsway" && pwd -P) || exit 1
cd "$game_dir" || exit 1
exec > >(tee "$game_dir/log.txt") 2>&1

native_runner="$game_dir/gmrunner.aarch64"
if [ ! -x "$native_runner" ]; then
    native_runner="$game_dir/../gmrunner.aarch64"
fi
if [ -x "$native_runner" ] && [ ! -s ./gamedata/game.droid ] && [ ! -s ./gamedata/data.win ]; then
    printf '%s\n' 'Kingsway needs data.win or game.droid in the gamedata directory.'
    exit 1
fi

if [ ! -x "$native_runner" ] && { [ ! -x ./gmloader ] || [ ! -s ./runner.apk ] || [ ! -s ./gamedata/game.droid ]; }; then
    printf '%s\n' 'Kingsway needs gmloader, runner.apk and gamedata/game.droid. See README.md.'
    exit 1
fi

if [ ! -x "$native_runner" ]; then
    export PORT_32BIT=Y
fi
for controlfolder in /opt/system/Tools/PortMaster /opt/tools/PortMaster \
                     "$game_dir/../PortMaster" "${XDG_DATA_HOME:-$HOME/.local/share}/PortMaster" \
                     /roms/ports/PortMaster; do
    [ ! -f "$controlfolder/control.txt" ] || break
done
if [ -x "$native_runner" ]; then
    mkdir -p "$game_dir/saves-gmrunner" || exit 1
    export SDL_VIDEODRIVER="${SDL_VIDEODRIVER:-KMSDRM}"
    export SDL_VIDEO_GL_DRIVER="${SDL_VIDEO_GL_DRIVER:-/usr/lib/libGLESv2.so.2}"
    export SDL_VIDEO_EGL_DRIVER="${SDL_VIDEO_EGL_DRIVER:-/usr/lib/libEGL.so.1}"
    export SDL_OPENGL_ES_DRIVER=1
    export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/var/run/0-runtime-dir}"
    case "${SDL_AUDIODRIVER:-}" in
        ""|pulseaudio)
            if [ -z "$PULSE_SERVER" ] && [ -S /run/pulse/native ]; then
                export PULSE_SERVER=unix:/run/pulse/native
            fi
            if command -v pactl >/dev/null && timeout -k 1 3 pactl info >/dev/null 2>&1; then
                export SDL_AUDIODRIVER=pulseaudio
            else
                export SDL_AUDIODRIVER=dummy
                printf '%s\n' "PulseAudio unavailable. Starting without sound."
            fi
            ;;
    esac
    if [ -r "$controlfolder/gamecontrollerdb.txt" ]; then
        export SDL_GAMECONTROLLERCONFIG_FILE="$controlfolder/gamecontrollerdb.txt"
    fi
    mapper="$controlfolder/gptokeyb2"
    if [ ! -x "$mapper" ]; then
        mapper="$controlfolder/gptokeyb"
    fi
    mapper_pid=
    trap 'if [ -n "$mapper_pid" ]; then kill "$mapper_pid" 2>/dev/null || :; wait "$mapper_pid" 2>/dev/null || :; fi' EXIT
    if [ -x "$mapper" ]; then
        LD_LIBRARY_PATH="$controlfolder${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
            "$mapper" -1 "$(basename -- "$native_runner")" -c "$game_dir/controls.gptk" &
        mapper_pid=$!
    fi
    "$native_runner" "$game_dir/gamedata" --gles --save-dir "$game_dir/saves-gmrunner" "$@"
    exit $?
fi

if [ ! -f "$controlfolder/control.txt" ]; then
    printf '%s\n' 'PortMaster control.txt was not found.'
    exit 1
fi

source "$controlfolder/control.txt"
if [ -f "$controlfolder/mod_$CFW_NAME.txt" ]; then
    source "$controlfolder/mod_$CFW_NAME.txt"
fi
get_controls

export LD_LIBRARY_PATH="$game_dir/libs:$game_dir:/usr/lib32"
export GMLOADER_SAVEDIR="$game_dir/gamedata/"
export GMLOADER_PLATFORM=os_windows
export SDL_GAMECONTROLLERCONFIG="$sdl_controllerconfig"

mapper_pid=
cleanup() {
    if [ -n "$mapper_pid" ]; then
        kill "$mapper_pid" 2>/dev/null || :
        wait "$mapper_pid" 2>/dev/null || :
    fi
}
trap cleanup EXIT
mapper=${GPTOKEYB2:-$GPTOKEYB}
if [ -n "$mapper" ]; then
    $mapper gmloader -c "$game_dir/controls.gptk" &
    mapper_pid=$!
fi
./gmloader runner.apk
status=$?
printf 'Kingsway exit status: %s\n' "$status"
exit "$status"
