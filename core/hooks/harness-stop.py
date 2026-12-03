#!/usr/bin/env python3
"""Хук Stop: передаёт idle харнессу derharness (~/dev/derharness/stop.py).

Решение владельца 03.12.2026 (decision-3, DF-66): запись хука живёт в хостах
derflow, а не отдельным слоем. Сам stop.py принадлежит derharness, поэтому
здесь тонкая обёртка: она лежит в каталоге, который раскладывает install.sh, и
потому zcode-hooks.py считает запись своей, а `--check` видит дрейф.

Stdin хука передаётся дальше как есть. Нет derharness или он упал — молчим и
выходим с 0: чужой сбой не должен ломать остановку сессии.
"""
import os, subprocess, sys

STOP = os.path.expanduser("~/dev/derharness/stop.py")


def main():
    data = sys.stdin.buffer.read()
    if not os.path.isfile(STOP):
        return 0
    try:
        subprocess.run([sys.executable, STOP], input=data, timeout=4,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
