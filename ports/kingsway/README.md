# Kingsway на RG353V

Лаунчер 0.2.0 запускає видання GOG 2017 року (GameMaker, байткод 15) через gmRunner 0.3.1 на UnofficialOS.

## Встановлення

1. Скопіюйте `Kingsway.sh` і папку `kingsway/` в один каталог, наприклад `/roms/ports`.
2. Скопіюйте `gmrunner.aarch64` у `kingsway/` або поруч із `Kingsway.sh` і зробіть його виконуваним. Перевірена збірка використовує ціль handheld, SDL2 і [вихідний код gmRunner](https://github.com/KliffDesaix/gmrunner/tree/4094404046e5824584c8ba171024bc9d268697d8).
3. Скопіюйте власні `data.win` і папку `Music` у `kingsway/gamedata/`. Лаунчер також приймає `gamedata/game.droid` із попереднього встановлення.

gmRunner зберігає дані у `kingsway/saves-gmrunner/`. Журнал запуску лежить у `kingsway/log.txt`. PortMaster gptokeyb використовує `kingsway/controls.gptk` для руху вказівника лівим стіком, лівого кліку кнопкою A і правого кнопкою B. За недоступності PulseAudio лаунчер може запустити гру без звуку. Явно задане значення `SDL_AUDIODRIVER`, крім `pulseaudio`, використовується як є.

## Стан перевірки

На RG353V із зупиненою EmulationStation лаунчер відобразив Select Adventurer, New Adventurer і Starting Gift у 640×480. Послідовність тестових кліків створила героя, пройшла екран вибору подарунка й відкрила ігровий робочий стіл (`rm_Main`). Частина назв подарунків відображається як `undefined`, а деякі підписи на робочому столі накладаються. gptokeyb2 відкрив вбудований `retrogame_joypad`. Фізичні кнопки та звук із динаміка потребують окремої перевірки.

Окремий запуск через 32-бітний GMLoader залишається доступним без `gmrunner.aarch64`. Для нього потрібні `gmloader`, `libc++_shared.so` і `libs/` зі [зразка GMLoader](https://github.com/Fraxinus88/GMloader-ports/tree/main/Test), [обгортка ARMv7](https://github.com/Fraxinus88/GMloader-ports/tree/main/gmloader%20wrappers%20%28APK%29/2.x) як `runner.apk` і `gamedata/game.droid`. На тестовій приставці раннери 2.0.0.0 і 2.0.6 аварійно завершилися після `Run_Start`.
