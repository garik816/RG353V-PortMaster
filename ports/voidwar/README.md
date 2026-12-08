# Void War на RG353V

Лаунчер 0.2.1 для Void War з байткодом GameMaker 17. Підтримує ARM64 gmRunner і попередній пакет для GMLoaderNext.

## Встановлення з gmRunner

1. Скопіюйте `Void War.sh` і папку `voidwar/` в один каталог.
2. Застосуйте [патч до gmRunner 0.3.1](patches/gmrunner-0.3.1-fonts-and-instance-handles.patch) у [вихідному коді gmRunner](https://github.com/KliffDesaix/gmrunner/tree/4094404046e5824584c8ba171024bc9d268697d8) командою `git apply /шлях/до/gmrunner-0.3.1-fonts-and-instance-handles.patch`. Зберіть для ARM64 із SDL2 і `-DGMR_TARGET=handheld`. Скопіюйте виконуваний файл як `voidwar/gmrunner.aarch64`. Лаунчер також приймає `gmrunner.aarch64` поруч зі скриптом.
3. Скопіюйте файли власної гри до `voidwar/gamedata/`. Тестовий лаунчер у `03-for-tests/launchers` також знаходить `03-for-tests/Void War/data.win`.

Збереження gmRunner лежать у `voidwar/saves-gmrunner/`, журнал запуску — у `voidwar/log.txt`. Розкладка вказівника для gptokeyb задається у `voidwar/controls.gptk`. За недоступності PulseAudio лаунчер може запустити гру без звуку.

У 640×480 лаунчер зберігає пропорції зображення гри. Вбудована опція Clean Font у налаштуваннях змінює основний текст на шрифт без зарубок.

## Пакет GMLoaderNext

Для попереднього способу запуску зберіть локальний пакет зі своєї копії гри й окремо отриманої [обгортки GameMaker 2024.13.0.238](https://github.com/Fraxinus88/GMloader-ports/tree/main/gmloader%20wrappers%20%28APK%29/2024).

```bash
python3 prepare.py "/шлях/до/Void War/data.win" "/шлях/до/wrapper.apk"
```

Для цього способу `gmloadernext.squashfs` має лежати в `PortMaster/libs/`. Збереження створюються у `voidwar/saves/`.

## Стан перевірки

На RG353V із зупиненою EmulationStation збірка з патчем відобразила вікно оновлень, пункти головного меню й панель налаштувань. Гра має внутрішній розмір 1280×720, а gmRunner виводить її на екран 640×480. Опцію Clean Font увімкнули в окремому тестовому профілі. Підготовка ресурсів і сцен тривала кілька хвилин. gptokeyb2 відкрив `retrogame_joypad`, а гра працювала без звуку через недоступний PulseAudio.

GMLoaderNext із раннером 2024.14.4 аварійно завершився під час читання `AGRP`. Раннер 2024.13.0.238 прочитав цю секцію і зупинився на відсутній функції Steamworks `steam_user_request_encrypted_app_ticket`.
