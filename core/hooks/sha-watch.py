#!/usr/bin/env python3
"""Сторож «SHA вне ствола»: каждое ИМЯ КОММИТА вне истории ствола,
процитированное в `backlog/**/*.md`, говорит о себе один раз за сессию — в
тот ход, когда имя появилось.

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
размолотое и только коммит — ответ вида `<40 hex> commit`. Имя вне ствола —
полный SHA не лежит в истории ствола, `git rev-list` по двум полным ref:
локальная ветка ствола и `origin/<ствол>`, какая есть. Ветка ниже по пути —
`develop/feature-x`, когда локальной `develop` нет, — стволом не читается
(решение владельца 30.11.2026, DF-55). Имя ствола — ветка, на
которую смотрит `origin/HEAD` (вывод сессии C·49.1, владельцем по отдельности
не подтверждён), с косой чертой тоже — `release/1.0` (решение владельца
29.11.2026, DF-55): рядом могут быть `main` и `master`, стволом они не
становятся; нет `origin/HEAD` — локальная `main`, нет её — `master` (решение
владельца 29.11.2026, одно и с origin, и без него). Полный ref: файл или
каталог с именем ствола в корне хук не глушит. Всё, что не коммит этого
репозитория, молчит: блобы, отпечатки sha256, имена бакетов, id сессий,
коммиты форков в других репозиториях. Имя — коммит, а не запись (DF-51):
короткая и полная запись одного коммита сходятся в полный SHA, тег печатается
именем коммита, а файл — первый по порядку обхода среди файлов обеих записей.

Событие, а не состояние (довод `canon-drift.py`, замер v4.17): тревога,
которую промотали сто раз, перестаёт читаться. Перечень имён, о которых сессии
говорить нечего, лежит в `~/.claude/state/<session_id>.sha.json` по корню
репозитория, и печатается только то, чего в перечне нет. Перечни всех корней
сессии лежат в одном файле — по корню репозитория, не по cwd (DF-51): `{"v": 2,
"roots": {"<корень репозитория>": ["<полные SHA вне истории ствола>"]}}`.

Первый обход сессии по корню — молчаливый базлайн (DF-48): всё, что уже вне
истории ствола, уходит в перечень без печати. Отметка ставится и при пустом
перечне: без неё первое появившееся имя было бы принято за базлайн. Событие,
за которым следят, — имя, появившееся в ходе сессии. Влитие в ствол,
исчезновение цитаты и возвращение имени молчат: базлайн — освобождение на
всю сессию, перечень только растёт (решение владельца 28.11.2026). Без
`session_id` — ни в payload, ни в env `ZCODE_SESSION_ID` — памяти нет: хуку
нечего сказать, и файла он не заводит; то же при каталоге состояния,
недоступном на запись. Битый файл состояния читается как пустой — и перечень
неверной формы тоже (null вместо перечня): следующий обход — снова базлайн,
и файл заменяется. Файл без `"v": 2` — прежний формат DF-48 либо битый —
читается так же, и файл с версией, но без перечней либо с перечнями не
словарём: один новый базлайн молча. Событие печатается только после удачной
записи файла: не записалось — событие не подано, иначе напечатанное без
памяти вернулось бы каждым ходом. Проход, на котором git отказал, не
считается: отказ отличим от пустого перечня, иначе сбой на старте оставил бы
базлайн пустым, и следующий ход кричал бы всеми именами. Проход с нечитаемым
файлом или каталогом в `backlog/` не считается: иначе базлайн взялся бы без
имён этого файла или каталога, и, когда файл станет читаемым, они
напечатались бы как новые.

Слепые пятна. Токены короче семи знаков; усечённая запись «b459ae30…72ae»;
коммиты чужих репозиториев; hex в верхнем регистре; репозиторий без ствола —
нет ни `main`, ни `master`, нет и `origin/HEAD` (молчит целиком); репозиторий
с origin, но без `origin/HEAD` и без локальных `main` и `master` — только
`origin/main` — молчит целиком: `origin/<имя>` стволом не делает (решение
владельца 29.11.2026); репозиторий SHA-256 (полное имя — 64 знака — не токен,
короткое разрешается в 64, а не в 40) и симлинк файловой системы `origin/HEAD`
(не запись `ref:`): `for-each-ref` его не печатает (git 2.54.0), и ствол ищется
среди `main`, `master`, как без `origin/HEAD`; то же, когда `origin/HEAD`
смотрит мимо `refs/remotes/origin/` (`git symbolic-ref`: цель —
`refs/heads/<имя>`): `for-each-ref` печатает цель вне origin, имя теряется,
ствол — локальные `main`, `master` (git 2.54.0; исполнено 29.11.2026, шесть
повторов из шести); постоянно нечитаемый файл в `backlog/` — проход не
считается, и сессия по такому дереву молчит всегда; среды без записи хука.
История ствола — локальная ветка и `origin/<ствол>`: имя, не дошедшее ни
до одной (запушено в иной remote либо живёт только на другой машине), зовётся
вне истории; remote, названный не `origin`, за ствол не читается — ствол
локальный (так у sms-gate: deploy, deploy-remote, github). Смена ствола внутри
одной сессии: базлайн держит только имена вне истории ствола, и, когда после
базлайна история ствола стала уже (переименовали remote; удалили ветку ствола,
когда `origin/HEAD` нет; перевели `origin/HEAD` на ветку с иной историей),
имена из истории прежнего ствола, процитированные до базлайна,
зовутся «вне истории <новый ствол>», как новые; удаление ветки ствола при живом
`origin/<ствол>` молчит — история та же (исполнено 29.11.2026 на
одноразовой фикстуре, два прогона, исходы одни).
Смена поведения — не правка (DF-41, пункт 11 плана).

Скорость (29.11.2026, 13:11 МСК; медиана из 5; DF-49). При чужой нагрузке
(load 9,7–10,2, тихой машины в сессии не было): новый хук — живой корень
120/117 мс (python 3.15.2) и 120/118 (3.9.6), дерево ворктри — 123/119
и 125/124. Хук из main (до DF-49 — три вызова git) против нового вразнобой
на тех же деревьях и в тех же условиях, холодный/тёплый: живой корень — 111/111
против 122/122 (python 3.15.2) и 112/111 против 124/123 (3.9.6); дерево ворктри
— 112/113 против 129/126 (python 3.15.2) и 110/108 против 121/119 (3.9.6) —
разница внутри пары 11–17 мс, цена одного лишнего вызова git, `for-each-ref`
(сравнивать внутри пары: одиночный замер и вразнобой — разные прогоны).
Раскладка на живом корне (python 3.15.2): старт Python 16,1 мс, четыре вызова
git 9,1 + 9,8 + 11,6 + 24,8 (rev-parse, for-each-ref, rev-list, cat-file),
обход corpus() 21,3; чтение и запись файла состояния — 0,2 мс, тишина стоит
столько же, сколько и строка. В лимит 5 с укладывается с запасом не меньше
чем в 40 раз: в этом замере самый медленный холодный запуск — 125 мс
(python 3.9.6, дерево ворктри). DF-55 (29.11.2026, 18:44–18:45 МСК;
load 9,26–9,28; 278 токенов на живом корне): новый хук — живой корень
130/128 мс (python 3.15.2) и 131/128 (3.9.6), дерево ворктри — 131/127
и 132/129; хук из `main` против нового вразнобой — разница внутри пары не
больше 4 мс, вызовов git столько же. Худший холодный замер линии — 222 мс
под чужой нагрузкой (17:58 МСК, load 34, дерево ворктри): и в него запас не
меньше чем в 22 раза. Замеры DF-41, DF-48, DF-51 и DF-55 — в шапке стенда."""
import json
import os
import re
import subprocess
import sys

TOKEN = re.compile(r"(?<![0-9A-Za-z])([0-9a-f]{7,40})(?![0-9A-Za-z])")
FULL = re.compile(r"[0-9a-f]{40}")
VERSION = 2              # формат файла состояния; файл без него — прежний
GIT_TIMEOUT = 2          # с; хуку дано 5
TRUNKS = ("main", "master")   # имена ствола без origin/HEAD: первое, у которого есть
                              # локальная ветка
ORIGIN = "refs/remotes/origin/"
REF_ROWS = "--format=%(refname) %(symref)"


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


def trunk(root):
    """(имя ствола, [полные ref истории]) либо None. Имя — ветка, на которую
    смотрит `origin/HEAD` (вывод сессии C·49.1, владелец по отдельности не
    подтверждал), с косой чертой тоже — `release/1.0` (решение владельца
    29.11.2026, DF-55): условие «нет черты в имени» снято, при локальных
    `main` и `master` стволом остаётся названная ветка; нет `origin/HEAD` —
    remote не назван `origin` либо HEAD на нём не задан — локальная `main`,
    нет её — `master`: первое из TRUNKS, у которого есть локальная ветка
    (решение владельца 29.11.2026, одно и с origin, и без него;
    `origin/<имя>` стволом не делает). История — обе, какая есть: отсутствие
    одной из веток — не отказ git. Второй вызов держит два точных имени:
    шаблон `for-each-ref` читает и ветки ниже по пути (`release/1.0/hotfix`
    под `release/1.0`), в историю берутся две ветки ствола — сравнением
    целых имён (решение владельца 30.11.2026, DF-55). None — ствола нет
    вовсе либо git отказал, и проход не считается."""
    pats = [ORIGIN + "HEAD"]
    for n in TRUNKS:
        pats += ["refs/heads/" + n, ORIGIN + n]
    rows = git(root, "for-each-ref", REF_ROWS, *pats)
    if rows is None:
        return None
    have = dict(line.partition(" ")[::2] for line in rows.splitlines())
    head = have.get(ORIGIN + "HEAD", "").strip()
    named = head[len(ORIGIN):]
    name = named if head.startswith(ORIGIN) else \
        next((n for n in TRUNKS if "refs/heads/" + n in have), "")
    refs = [r for r in ("refs/heads/" + name, ORIGIN + name) if r in have]
    if name and name not in TRUNKS:    # ствол назван иначе: в первом вызове его не было
        rows = git(root, "for-each-ref", REF_ROWS, "refs/heads/" + name, ORIGIN + name)
        if rows is None:
            return None
        exact = {line.partition(" ")[0] for line in rows.splitlines()}
        refs = [r for r in ("refs/heads/" + name, ORIGIN + name) if r in exact]
    return name, refs


def off_main(root, cites):
    """({полный SHA: файл}, имя ствола) для коммитов этого репозитория вне
    истории ствола — имя коммит, а не запись: короткая и полная запись одного
    коммита сходятся в один ключ, файл — первый по порядку обхода среди файлов
    обеих записей. None — git отказал либо ствола нет, и проход не считается:
    пустой перечень обязан отличаться от нечитаемого."""
    named = trunk(root)
    if not named or not named[1]:
        return None
    trunk_name, refs = named
    names = git(root, "rev-list", *refs)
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
    return off, trunk_name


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
        named = off_main(root, corpus(root))
        if named is None:
            return 0                  # git отказал либо ствола нет: проход не считается
        off, name = named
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
                emit(f"⌗ {t} вне истории {name} — {f}"
                     for t, f in sorted(new.items(), key=lambda kv: (kv[1], kv[0])))
        return 0
    except Exception:
        return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
