#!/usr/bin/env python3
"""Сторож «SHA вне main»: каждое ИМЯ КОММИТА вне истории main, процитированное
в `backlog/**/*.md`, говорит о себе один раз за сессию — в тот ход, когда имя
появилось.

Зачем. Заметки задач и доки называют коммиты веток до влития: «Сделано,
ветка `wb-df31`: `3448eec` — задача и план». Rebase на уехавший `main`
сдвигает имена, патчи те же. После влития старое имя не держится ни одной
веткой и живёт только недостижимым объектом до уборки `git gc`; читатель
заметки по имени не находит коммит молча. Утром 28.11.2026 в корне derflow
таких 34 имени и 63 цитаты, к вечеру 37 и 79, 29.11.2026 — 38 имён, и число
растёт с каждой влитой веткой, чьи заметки назвали её коммиты.

Предикат. Токен — `[0-9a-f]{7,40}` вне буквенно-цифровых соседей, в нём есть
цифра и буква a–f (даты и слова из a–f отсеиваются). `git cat-file
--batch-check` по строкам `<токен>^{commit}` размалывает токен в полный SHA;
размолотое и только коммит — ответ вида `<40 hex> commit`. Имя вне main —
полный SHA не лежит в `git rev-list refs/heads/main` (полный ref: файл или
каталог `main` в корне хук не глушит). Всё, что не коммит этого репозитория,
молчит: блобы, отпечатки sha256, имена бакетов, id сессий, коммиты форков в
других репозиториях.

Событие, а не состояние (довод `canon-drift.py`, замер v4.17): тревога,
которую промотали сто раз, перестаёт читаться. Перечень имён, о которых сессии
говорить нечего, лежит в `~/.claude/state/<session_id>.sha.json` по корню
репозитория, и печатается только то, чего в перечне нет.

Первый обход сессии по корню — молчаливый базлайн (DF-48): всё, что уже вне
main, уходит в перечень без печати. Отметка ставится и при пустом перечне:
без неё первое появившееся имя было бы принято за базлайн. Событие, за
которым следят, — имя, появившееся в ходе сессии. Влитие в main,
исчезновение цитаты и возвращение имени молчат: базлайн — освобождение на
всю сессию, перечень только растёт (решение владельца 28.11.2026). Без
`session_id` — ни в payload, ни в env `ZCODE_SESSION_ID` — памяти нет: хуку
нечего сказать, и файла он не заводит; то же при каталоге состояния,
недоступном на запись. Битый файл состояния читается как пустой — и перечень
неверной формы тоже (null вместо перечня): следующий обход — снова базлайн,
и файл заменяется. Событие печатается только после удачной записи файла: не
записалось — событие не подано, иначе напечатанное без памяти вернулось бы
каждым ходом. Проход, на котором git отказал, не считается: отказ отличим от
пустого перечня, иначе сбой на старте оставил бы базлайн пустым, и следующий
ход кричал бы всеми именами.

Слепые пятна. Токены короче семи знаков; усечённая запись «b459ae30…72ae»;
коммиты чужих репозиториев; hex в верхнем регистре; репозиторий без ветки
`main` (молчит целиком); среды без записи хука; короткая и полная запись
одного коммита — два имени (базлайн с короткой не покрывает полную). Истина
здесь — ЛОКАЛЬНАЯ `refs/heads/main`: отстаёт от `origin/main` либо стволом
служит другая ветка — и влитые имена зовутся вне истории. Смена поведения —
не правка (DF-41, пункт 11 плана).

Скорость (29.11.2026, 04:01 МСК; медиана из 5; DF-48). При чужой нагрузке
(load 5,2–8,3, тихой машины в сессии не было): новый хук — живой корень (228
токенов с цифрой и буквой a–f) — холодный 84 мс, тёплый 81 (python 3.15.2),
82/82 (3.9.6); дерево ворктри — 82/80 и 88/89. Хук до правки против нового
вразнобой на тех же деревьях и в тех же условиях, холодный/тёплый: живой
корень — 104/103 против 103/102 (python 3.15.2) и 103/103 против 103/104
(3.9.6); дерево ворктри — 105/105 против 108/103 и 105/106 против 106/104 —
цена базлайна в пределах разброса (сравнивать внутри пары: одиночный замер и
вразнобой — разные прогоны). Раскладка на живом корне (python 3.15.2): старт
Python 18,9 мс, три вызова git 12,5 + 14,3 + 23,9 (rev-parse, rev-list,
cat-file), обход corpus() 20,6; чтение и запись файла состояния — 0,3 мс,
тишина стоит столько же, сколько и строка. В лимит 5 с укладывается с
запасом не меньше чем в 34 раза: самый медленный холодный запуск — 146 мс
(вразнобой; в одиночном замере — 95 мс). Днём, до роста корпуса (175
токенов), проход был ~85–88 мс (DF-41)."""
import json
import os
import re
import subprocess
import sys

TOKEN = re.compile(r"(?<![0-9A-Za-z])([0-9a-f]{7,40})(?![0-9A-Za-z])")
FULL = re.compile(r"[0-9a-f]{40}")
VERSION = 2              # формат файла состояния; файл без него — прежний
GIT_TIMEOUT = 2          # с; хуку дано 5


def emit(lines):
    """Вывод по контракту среды: Claude Code читает plain stdout, ZCode —
    только JSON с additionalContext (канон паттерна — canon-drift.py:emit)."""
    text = "\n".join(lines)
    if os.environ.get("ZCODE_SESSION_ID"):
        print(json.dumps({"additionalContext": text}, ensure_ascii=False))
    else:
        print(text)


def git(root, *args, stdin=None):
    """Вывод git или None. stderr наружу не идёт ни при каком исходе."""
    p = subprocess.run(["git", "-C", root, *args], input=stdin, capture_output=True,
                       text=True, timeout=GIT_TIMEOUT)
    return p.stdout if p.returncode == 0 else None


def _unreadable(err):
    """Ошибка os.walk: каталог `backlog/` не читается — вверх, проход не
    считается: перечень без его файлов — тот же дефект, что и без файла."""
    raise err


def walk_key(rel):
    """Ключ порядка обхода corpus(): файлы каталога, затем его подкаталоги по
    имени, каждый со всеми вложенными; внутри каталога — по имени. Строкой пути
    не выйдет: `backlog/z.md` больше `backlog/a/x.md`, а обход приходит к ней
    раньше; по уровню, потом по пути — тоже: `backlog/b/y.md` меньше
    `backlog/a/x/m.md`, а обход приходит в `a/x` раньше."""
    head, _, tail = rel.rpartition("/")
    return head.split("/"), tail


def corpus(root):
    """{токен: (первый по порядку обхода файл относительно корня, число цитат)}
    из рабочего дерева. Обход сортированный — имя одного токена в двух файлах
    не зависит от порядка файловой системы."""
    base = os.path.join(root, "backlog")
    cites = {}
    for dirpath, dirnames, filenames in os.walk(base, onerror=_unreadable):
        dirnames.sort()
        for fn in sorted(filenames):
            if not fn.endswith(".md"):
                continue
            path = os.path.join(dirpath, fn)
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            for m in TOKEN.finditer(text):
                tok = m.group(1)
                if not re.search(r"[a-f]", tok) or not re.search(r"\d", tok):
                    continue
                first, n = cites.get(tok, (rel, 0))
                cites[tok] = (first, n + 1)
    return cites


def off_main(root, cites):
    """{полный SHA: файл} для коммитов этого репозитория вне `rev-list
    refs/heads/main` — имя коммит, а не запись: короткая и полная запись одного
    коммита сходятся в один ключ, файл — первый по порядку обхода среди файлов
    обеих записей. None — git отказал, и проход не считается: пустой перечень
    обязан отличаться от нечитаемого."""
    names = git(root, "rev-list", "refs/heads/main")
    if not names:
        return None
    in_main = set(names.split())
    tokens = sorted(cites)
    out = git(root, "cat-file", "--batch-check",
              stdin="".join(t + "^{commit}\n" for t in tokens))
    if out is None:
        return None
    off = {}
    for tok, line in zip(tokens, out.splitlines()):
        parts = line.split()
        if len(parts) == 3 and parts[1] == "commit" and FULL.fullmatch(parts[0]) \
                and parts[0] not in in_main:
            off[parts[0]] = min(off.get(parts[0], cites[tok][0]), cites[tok][0],
                                key=walk_key)
    return off


def statefile(state_dir, session):
    safe = re.sub(r"[^0-9A-Za-z._-]", "_", session)
    return os.path.join(state_dir, safe + ".sha.json")


def remembered(path):
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
        return doc if isinstance(doc, dict) else {}
    except (OSError, ValueError):
        return {}


def remember(path, doc):
    """True — файл записан; False — каталог состояния не поддался, и событие
    этого хода не подано: напечатанное без памяти вернулось бы каждым ходом."""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(doc, f)
        os.replace(tmp, path)                  # атомарно
        return True
    except OSError:
        return False


def main():
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            return 0
    except (ValueError, OSError):
        return 0
    try:
        cwd = payload.get("cwd") or os.getcwd()
        session = payload.get("session_id") or os.environ.get("ZCODE_SESSION_ID")
        root = git(cwd, "rev-parse", "--show-toplevel")
        if not root or not os.path.isdir(os.path.join(root.strip(), "backlog")):
            return 0
        root = root.strip()
        if not session:
            return 0                  # нет памяти о первом обходе — нет и события
        off = off_main(root, corpus(root))
        if off is None:
            return 0                  # git отказал: проход не считается
        state_dir = os.environ.get("SHA_WATCH_STATE_DIR") or \
            os.path.expanduser("~/.claude/state")
        path = statefile(state_dir, session)
        doc = remembered(path)
        roots = doc.get("roots") if doc.get("v") == VERSION and \
            isinstance(doc.get("roots"), dict) else {}
        said = roots.get(root, [])
        whole = isinstance(said, list) and all(
            isinstance(t, str) and FULL.fullmatch(t) for t in said)
        first = root not in roots or not whole  # первый обход сессии по этому корню
        if first:                             # форма перечня неверна — снова базлайн
            said = []
        new = {} if first else {t: f for t, f in off.items() if t not in said}
        if first or new:               # базлайн пишется молча, пустой — тоже
            roots[root] = sorted(set(said) | set(off))
            if not remember(path, {"v": VERSION, "roots": roots}):
                return 0                      # не записалось — событие не подано
            if new:
                emit(f"⌗ {t} вне истории main — {f}"
                     for t, f in sorted(new.items(), key=lambda kv: (kv[1], kv[0])))
        return 0
    except Exception:
        return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
