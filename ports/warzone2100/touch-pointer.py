#!/usr/bin/env python3
"""Передає дотики RG353V як переміщення й лівий клік миші."""

import argparse
import fcntl
import os
from pathlib import Path
import signal
import struct
import sys
import time


EVENT = struct.Struct('@llHHi')
ABS_INFO = struct.Struct('@6i')
DEVICE = struct.Struct('@80sHHHHI256i')
EV_SYN, EV_KEY, EV_REL, EV_ABS = 0, 1, 2, 3
SYN_REPORT, SYN_DROPPED = 0, 3
X, Y = 0, 1
BTN_LEFT, BTN_TOUCH = 272, 330
UI_SET_EVBIT = 0x40045564
UI_SET_KEYBIT = 0x40045565
UI_SET_RELBIT = 0x40045566
UI_DEV_CREATE, UI_DEV_DESTROY = 0x5501, 0x5502


def touchscreen():
    for name in sorted(Path('/sys/class/input').glob('event*/device/name')):
        if name.read_text().strip() == 'Hynitron cst3xx Touchscreen':
            return Path('/dev/input') / name.parent.parent.name
    raise OSError('Сенсор Hynitron не знайдено')


def axis_info(device, axis):
    request = 0x80000000 | (ABS_INFO.size << 16) | (ord('E') << 8) | (0x40 + axis)
    raw = fcntl.ioctl(device, request, bytes(ABS_INFO.size))
    _, minimum, maximum, *_ = ABS_INFO.unpack(raw)
    if maximum <= minimum:
        raise OSError(f'Некоректний діапазон осі {axis}')
    return minimum, maximum


def pixels(value, limits, size):
    minimum, maximum = limits
    return max(0, min(size - 1, round((value - minimum) * (size - 1) / (maximum - minimum))))


def emit(device, *events):
    report = (*events, (EV_SYN, SYN_REPORT, 0))
    os.write(device, b''.join(EVENT.pack(0, 0, *event) for event in report))


def forward(source, pointer, width, height, x_limits, y_limits):
    raw_x, raw_y = x_limits[0], y_limits[0]
    contact = pressed = syncing = False
    previous_x = previous_y = 0
    try:
        while data := os.read(source, EVENT.size * 64):
            for _, _, kind, code, value in EVENT.iter_unpack(data):
                if kind == EV_SYN and code == SYN_DROPPED:
                    if pressed:
                        emit(pointer, (EV_KEY, BTN_LEFT, 0))
                    contact = pressed = False
                    syncing = True
                elif kind == EV_SYN and code == SYN_REPORT:
                    if syncing:
                        syncing = False
                        continue
                    x = pixels(raw_x, x_limits, width)
                    y = pixels(raw_y, y_limits, height)
                    if contact and not pressed:
                        # Курсор міг зміститися під час керування геймпадом.
                        emit(pointer, (EV_REL, X, -4 * width), (EV_REL, Y, -4 * height))
                        emit(pointer, (EV_REL, X, x), (EV_REL, Y, y))
                        emit(pointer, (EV_KEY, BTN_LEFT, 1))
                    elif contact and (x, y) != (previous_x, previous_y):
                        emit(pointer, (EV_REL, X, x - previous_x), (EV_REL, Y, y - previous_y))
                    elif pressed and not contact:
                        emit(pointer, (EV_KEY, BTN_LEFT, 0))
                    pressed = contact
                    previous_x, previous_y = x, y
                elif not syncing and kind == EV_ABS:
                    if code == X:
                        raw_x = value
                    elif code == Y:
                        raw_y = value
                elif not syncing and kind == EV_KEY and code == BTN_TOUCH:
                    contact = bool(value)
    finally:
        if pressed:
            emit(pointer, (EV_KEY, BTN_LEFT, 0))


def stop(_signum, _frame):
    raise SystemExit(0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('width', type=int)
    parser.add_argument('height', type=int)
    parser.add_argument('ready', type=Path)
    parser.add_argument('--device', type=Path)
    args = parser.parse_args()
    if min(args.width, args.height) < 1:
        parser.error('Розміри екрана мають бути додатними')
    signal.signal(signal.SIGTERM, stop)
    with (args.device or touchscreen()).open('rb', buffering=0) as source, open('/dev/uinput', 'wb', buffering=0) as pointer:
        x_limits, y_limits = axis_info(source, X), axis_info(source, Y)
        for kind in (EV_KEY, EV_REL):
            fcntl.ioctl(pointer, UI_SET_EVBIT, kind)
        for axis in (X, Y):
            fcntl.ioctl(pointer, UI_SET_RELBIT, axis)
        fcntl.ioctl(pointer, UI_SET_KEYBIT, BTN_LEFT)
        pointer.write(DEVICE.pack(b'Warzone RG353V touch pointer', 3, 0x0200, 0x0353, 1, 0, *([0] * 256)))
        fcntl.ioctl(pointer, UI_DEV_CREATE)
        try:
            time.sleep(0.25)
            print(f'Сенсор Warzone 2100 активний {source.name}, {x_limits} × {y_limits}', flush=True)
            args.ready.touch()
            forward(source.fileno(), pointer.fileno(), args.width, args.height, x_limits, y_limits)
        finally:
            fcntl.ioctl(pointer, UI_DEV_DESTROY)


if __name__ == '__main__':
    try:
        main()
    except OSError as error:
        print(f'Сенсор Warzone 2100: {error}', file=sys.stderr)
        sys.exit(1)
