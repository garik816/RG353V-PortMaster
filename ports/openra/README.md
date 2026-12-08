# OpenRA на RG353V

Версія виправлення 0.1.0. На UnofficialOS рушій запускається через KMSDRM і профіль OpenGL ES, використовує OpenAL із прошивки та читає наявні дані з `openra/conf`. Меню вибору модів запускається через LÖVE. Якщо у прошивці відсутня `libtheoradec.so.1`, передайте її версію для AArch64. На UnofficialOS 20260624 перевірено бібліотеку з пакета Debian Bookworm `libtheora0` версії `1.1.1+dfsg.1-16.1+deb12u1`.

```bash
python3 install.py /roms/ports/OpenRA.sh --theoradec /шлях/до/libtheoradec.so.1
```

Для відкату поверніть `openra/uos-libs/OpenRA.sh.original` до каталогу з launcher і перейменуйте на `OpenRA.sh`.

На RG353V із вимкненою EmulationStation перевірено весь шлях запуску через меню модів до Tiberian Dawn. Власник підтвердив роботу гри. Решта модів потребують окремої перевірки.
