render_env=()
mali_dir=
mali_driver=/usr/lib/dolphin/libmali-g2p0.so
if [[ "$CFW_NAME" = UnofficialOS && "${DEVICE_CPU,,}" = rk3566 && -r "$mali_driver" ]]; then
  # На RK3566 штатний Mali g13p0 пошкоджує кадри у грі. Сумісна бібліотека вже є в прошивці.
  if mali_dir=$(mktemp -d /tmp/cassette-mali.XXXXXX); then
    for lib in libEGL.so libEGL.so.1 libGLESv2.so libGLESv2.so.2 libgbm.so libgbm.so.1; do
      ln -s "$mali_driver" "$mali_dir/$lib" || break
    done
    if [ -L "$mali_dir/libgbm.so.1" ]; then
      render_env=(LD_LIBRARY_PATH="$mali_dir${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" XDG_CACHE_HOME="$GAMEDIR/cache/mali-g2p0")
      echo 'Локальний профіль графіки v1: Mali g2p0 (RG353V)'
    fi
  fi
fi

pm_platform_helper "$godot_dir/$BINARY"
env "${render_env[@]}" "$godot_dir/$BINARY" --video-driver GLES3 --resolution "${DISPLAY_WIDTH}x${DISPLAY_HEIGHT}" --main-pack "$GAMEDIR/gamedata/CassetteBeasts.pck"
if [ -n "$mali_dir" ]; then
  for lib in libEGL.so libEGL.so.1 libGLESv2.so libGLESv2.so.2 libgbm.so libgbm.so.1; do rm -f "$mali_dir/$lib"; done
  rmdir "$mali_dir"
fi
