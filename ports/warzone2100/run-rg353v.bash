#!/bin/bash
# Warzone 2100 RG353V 0.1.0
set -u

game_dir=$1
config_dir=$2
arch=$3
shift 3

runtime=$(mktemp -d /tmp/warzone2100.XXXXXX) || exit 1
touch_pid=
cleanup() {
  if [[ -n "$touch_pid" ]]; then
    kill "$touch_pid" 2>/dev/null || :
    wait "$touch_pid" 2>/dev/null || :
  fi
  rm -rf -- "$runtime"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Використовуємо EGL із прошивки, решта бібліотек лишається з порту.
mkdir -p "$runtime/lib" || exit 1
shopt -s nullglob
for lib in "$game_dir/libs_extra.$arch/"*.so*; do
  name=${lib##*/}
  case "$name" in libEGL.so*|libGL.so*) continue ;; esac
  ln -s -- "$lib" "$runtime/lib/$name" || exit 1
done
export LD_LIBRARY_PATH="$game_dir/libs.$arch:$game_dir/rg353v/lib:$runtime/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export SDL_VIDEODRIVER=KMSDRM SDL_AUDIODRIVER=alsa SDL_MOUSE_TOUCH_EVENTS=0

if [[ "${WARZONE_TOUCH:-1}" = 1 ]] && command -v python3 >/dev/null; then
  device=()
  if [[ -n "${WARZONE_TOUCH_DEVICE:-}" ]]; then
    device=(--device "$WARZONE_TOUCH_DEVICE")
  fi
  python3 "$game_dir/rg353v/touch-pointer.py" 640 480 "$runtime/touch-ready" "${device[@]}" &
  touch_pid=$!
  for ((attempt = 0; attempt < 30; attempt++)); do
    [[ -e "$runtime/touch-ready" ]] && break
    kill -0 "$touch_pid" 2>/dev/null || break
    sleep 0.1
  done
  if [[ -e "$runtime/touch-ready" ]]; then
    export SDL_TOUCH_MOUSE_EVENTS=0
  else
    echo 'Сенсорний помічник не запустився. Геймпад доступний.'
  fi
else
  export SDL_TOUCH_MOUSE_EVENTS=0
fi

cd "$game_dir/game/bin" || exit 1
./warzone2100 "--configdir=$config_dir" --gfxbackend=opengles --fullscreen --resolution=640x480 "$@"
