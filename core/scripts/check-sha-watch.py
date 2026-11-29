#!/usr/bin/env python3
"""Стенд сторожа «SHA вне main» — `hooks/sha-watch.py`.

    python3 core/scripts/check-sha-watch.py                 # хук того же чекаута
    WATCH=/путь/к/копии python3 core/scripts/check-sha-watch.py

Прогоны №1–28 — план задачи DF-41, пункт 7; №29 добавлен исполнителем: без
неё мутант M6 («без `^{commit}`») неотличим — блоб и без размола отвечает не
`commit`, различает только аннотированный тег, который `^{commit}` размалывает
до коммита. №30–34 и вторая строка №15 — после ревью (28.11.2026): стенд был
глух к мутантам «сессия только из payload», «cwd только из payload», «без
фильтра "цифра и буква"», «защёлка перезаписывается», «обход без сортировки»
и к файлу `main` в корне. Фикстуры — временные git-репозитории, SHA берутся в
рантайме; «коммит» здесь --allow-empty, пока имя не получит и цифру, и букву
a–f. №35–40 — DF-48, молчаливый базлайн первого обхода: под него перевёрнуты
№3, №5, №18, №19, №30 и добавлены строки №5, №6, №7, №18, №19, №23, №30,
№32. №41–44 и две строки №23 — DF-51: файл состояния формата 2 с
ключом-корнем, имя — коммит, а не запись, нечитаемый файл в `backlog/`.
Сессия, которой предстоит печатать, берёт базлайн до события — вызовы
`hook(…)` с пометкой «базлайн». Всё во временном каталоге, уборка в finally;
хук зовётся с HOME во временном каталоге (№28): живой `~/.claude/state` не
читается и не пишется. «Молчит» = пустой stdout, пустой stderr, код 0.

Заглушки и мутанты — вне git, `~/.claude/tmp/df51/` (mkmut.py, mutlines.py,
go.sh, final51.sh, ac3.py).

История — DF-41, до молчаливого базлайна: номера проб и мутантов
ниже — на закрытие DF-41.

Числа «было → стало» (28.11.2026, DF-41; 34 строки по №1–29, из них 14
«печатает» и 19 «молчит», №28 хук не зовёт). Живой хук — из шелла ztui, чистой
`env -i HOME PATH` и с `ZCODE_SESSION_ID=t-stand`: ✅ 34 ❌ 0, выводы равны по
cmp. Заглушка silent (всегда пусто): было ✅ 0 ❌ 0 на пустом стенде → стало
✅ 20 ❌ 14 — краснит ровно все «печатает». Заглушка loud (всегда строка):
✅ 1 ❌ 33 — краснит все «молчит» и все «печатает». Мутанты M1–M11 — все
покраснели: M1 №1,3,5,6,7,27 · M2 №27 · M3 №4,15,17,27 · M4 №15 · M5 №5,18,26 ·
M6 №29 · M7 №3,5,7,14–16,18,19,23,26,27,29 (широко: фикстуры лежат в дереве
незафиксированными, а ls-files их не видит) · M8 №26 · M9 №5 · M10 №18,28 ·
M11 №12. Первый вариант M6 — замена на пустую строку вместе с переводом —
склеивал токены и краснил №3,5,7,14,15,26,27,29: красное было про склейку, не
про размол. check-hook-emit — «всё зелено»; AC#3 — равны, 34 имени.
Скорость хука на живом корне, медиана из 5: холодный 96 мс, тёплый 94 мс
(python 3.15); 94 / 93 мс (python 3.9.6).

Правки по ревью (28.11.2026, вечер). Стенд был глух к пяти мутантам — пробы
добавлены, и мутанты нашли слепоту уже нового стенда: №28 после переезда HOME
во временный каталог считалась ПОСЛЕ уборки TMP и была зелёной всегда, M10 её
не краснил (счёт перенесён до уборки); эскиз №33 с парой `0.md`/`c.md` слеп —
на APFS порядок листинга хэшевый, `0.md` идёт первым, как и в сортировке
(имена подбираются по факту, расхождение проверяется). Было → стало: 34 строки
→ 42 (19 «печатает», 22 «молчит», №28 хук не зовёт); живой хук в тех же трёх
средах ✅ 34 ❌ 0 → ✅ 42 ❌ 0, выводы равны по cmp; заглушка silent
✅ 20 ❌ 14 → ✅ 23 ❌ 19; loud ✅ 1 ❌ 33 → ✅ 1 ❌ 41; мутантов 11 копий → 18
(M12–M17, у M16 два якоря — копии a и b), красят все: M1 №1,3,5,6,7,27 ·
M2 №27 · M3 №4,15,17,27,30 · M4 №15 · M5 №5,18,26,30,32,34 · M6 №29 ·
M7 №3,5,7,14–16,18,19,23,26,27,29,30,32–34 · M8 №26,33 · M9 №5,30 ·
M10 №18,28,30 · M11 №12 · M12 №15 · M13 №30 · M14 №31 · M15 №32 · M16a №33 ·
M16b №33 · M17 №34. check-hook-emit — «всё зелено»; AC#3 — равны, 37 имён.
Скорость, медиана из 5: дерево ворктри — холодный 88 мс, тёплый 87 (python
3.15), 83 / 83 (python 3.9.6); живой корень — 85 / 88 и 87 / 86.

Молчаливый базлайн первого обхода — DF-48 (29.11.2026, 04:16–04:21 МСК;
решения владельца — в описании задачи). Первый обход сессии по корню пишет
перечень имён вне main молча, пустой тоже; печатается только имя,
появившееся после него, один раз. Было → стало: 42 строки (19 «печатает», 22
«молчит») → 70 (23 «печатает», 46 «молчит»); живой хук в тех же трёх средах
✅ 42 ❌ 0 → ✅ 70 ❌ 0, выводы равны по cmp; заглушка silent ✅ 23 ❌ 19 → ✅ 37 ❌
33 — красны все 23 «печатает» и десять сверок файла состояния (№3, №18, обе
первые строки №30, отметка №35, вторая №37, третья №38, первая и третья
строки №39, вторая №40); loud ✅ 1 ❌ 41 → ✅ 1 ❌ 69. Мутантов 18 копий → 28:
M1–M17 перечитаны под новый код, M18–M26 новые, красят все: M1 №3,6,27,30,35
· M2 №27 · M3 №4–7,15,17,18,23,26,27,30,32,34,36,37,39,40 · M4
№5–7,15,18,23,26,30,32,34,37,39,40 · M5 №3,5,18,30,35,37–40 · M6 №29 · M7
№3,5,7,14–16,18,23,26,27,29,30,32–40 · M8 №26,33 · M9 №5,30 · M10
№3,18,28,30,35,37–40 · M11 №12 · M12 №36 · M13 №30 · M14 №31 · M15 №32 ·
M16a №33 · M16b №33 · M17 №34 · M18 №3,5,18,23,30,32,37,39,40 · M19
№3,5,7,14–16,18,23,25–27,29,30,32–40 · M20 №14,16,25,27,29,30,33–35 · M21a
№37 · M21b №40 · M22 №3,5,7,14–16,18,23,25–27,29,32–40 · M23 №7,36 · M24
№30,39 · M25 №38 · M26 №39. Карта по строкам (`mutlines.py`): у 10 из 28
мутантов набор красных строк не вложен ни в чей другой — строки опознают
мутанта. У M2, M4, M5, M6, M7, M8, M9, M12, M13, M15, M17, M20, M23, M24,
M25, M26 набор вложен в чужой целиком — их различает карта по номерам.
Совпадают и номера, и строки: №33 (M16a = M16b) — две правки одной мутации.
check-hook-emit — «всё зелено», 13 проб. Критерий #3 DF-41: перечень из
файла состояния на живом корне равен обходчику — 38 имён, печать пуста; на
дереве ворктри — 38 имён по одному предикату. Скорость (29.11.2026, 04:01
МСК), медиана из 5, при чужой нагрузке (load 5,2–8,3, тихой машины в сессии
не было): новый хук — живой корень 84/81 мс (python 3.15.2) и 82/82 (3.9.6),
дерево ворктри — 82/80 и 88/89; хук из main против нового вразнобой на тех
же деревьях, холодный/тёплый: живой корень — 104/103 против 103/102 (python
3.15.2) и 103/103 против 103/104 (3.9.6); дерево ворктри — 105/105 против
108/103 и 105/106 против 106/104 — цена базлайна в пределах разброса
(сравнивать внутри пары: одиночный замер и вразнобой — разные прогоны).

Файл состояния и имя коммита — DF-51 (29.11.2026, 09:08–09:31 МСК; решения
владельца — в описании задачи). Файл состояния — формата 2: `{"v": 2,
"roots": {"<корень репозитория>": ["<полные SHA вне main>"]}}`, один файл
сессии на все корни; ключ — корень репозитория, не cwd, и запись перечня
одного корня прочие перечни не трогает. Имя — коммит, а не запись: короткая
и полная запись одного коммита сходятся в полный SHA, событие печатает его с
первым файлом по порядку обхода среди файлов обеих записей. Проход с
нечитаемым файлом или каталогом в `backlog/` не считается — как при отказе
git. Файл без `"v": 2` — прежний формат либо битый, файл с версией, но без
перечней либо с перечнями не словарём — читается как пустой: один новый
базлайн молча. Было → стало: 70 строк (23 «печатает», 46 «молчит») → 100 (38
«печатает», 61 «молчит») — новые строки №23 (строки первая и вторая), №41
(все 5 строк), №42 (все 9 строк), №43 (все 6 строк), №44 (все 8 строк);
живой хук в тех же трёх средах ✅ 70 ❌ 0 → ✅ 100 ❌ 0, выводы равны по cmp;
заглушка silent ✅ 37 ❌ 33 → ✅ 45 ❌ 55 — красны все 38 «печатает» и
семнадцать сверок файла состояния (№3, №18 (строка первая), №30 (строки
первая и вторая), №35 (строка первая), №37 (строка вторая), №38 (строка
третья), №39 (строки первая и вторая), №40 (строка вторая), №42 (строки
первая, вторая и третья), №43 (строка первая), №44 (строки первая, вторая и
третья)); loud ✅ 1 ❌ 69 → ✅ 1 ❌ 99. Мутантов 28 копий → 39: M1–M26
перечитаны под новый код, M27–M35 новые, красят все: M1 №3,6,27,30,35 · M2
№27 · M3 №4–7,15,17,18,23,26,27,30,32,34,36,37,39–44 · M4
№5–7,15,18,23,26,30,32,34,37,39–44 · M5 №3,5,18,23,30,35,37–44 · M6 №29 · M7
№3,5,7,14–16,18,23,26,27,29,30,32–44 · M8 №26,33,42,43 · M9 №5,30 · M10
№3,18,23,28,30,35,37–44 · M11 №12 · M12 №36 · M13 №30 · M14 №31 · M15 №32 ·
M16a №33 · M16b №33 · M17 №34 · M18 №3,5,18,23,30,32,37,39–44 · M19
№3,5,7,14–16,18,23,25–27,29,30,32–44 · M20 №14,16,25,27,29,30,33–35 · M21a
№37 · M21b №40 · M22 №3,5,7,14–16,18,23,25–27,29,32–44 · M23 №7,36 · M24
№30,39,41,44 · M25 №38 · M26 №39 · M27 №41,44 · M28 №23 · M29a №42 · M29b
№42 · M30 №3,5,7,14–16,18,23,25–27,29,30,32–44 · M31a №43 · M31b №43 · M32
№44 · M33 №3,5,7,14–16,18,23,25–27,29,30,32–44 · M34 №44 · M35 №44. Карта по
строкам (`mutlines.py`): у 12 из 39 мутантов набор красных строк не вложен
ни в чей другой — строки опознают мутанта. У M2, M4, M5, M6, M7, M8, M9,
M12, M13, M15, M17, M20, M23, M24, M25, M26, M27, M28, M29b, M31a, M31b,
M32, M33, M34, M35 набор вложен в чужой целиком — их различает карта по
номерам. Номера совпадают, строки различают:
№3,5,7,14–16,18,23,25–27,29,30,32–44 (M19 = M30 = M33) и №42 (M29a = M29b) и
№43 (M31a = M31b) и №44 (M32 = M34 = M35). Совпадают и номера, и строки: №33
(M16a = M16b) — две правки одной мутации. check-hook-emit — «всё зелено», 13
проб. Критерий #3 DF-41: перечень из файла состояния на живом корне равен
обходчику по полным SHA — 37 имён, печать пуста; на дереве ворктри — 37 имён
по одному предикату. Нечитаемых в `backlog/` у владельца не оказалось (замер
29.11.2026: 24 репозитория с `backlog/`, 1668 файлов `.md`, не читается 0,
висячих симлинков 0, каталогов с отказом 0) — случай держит стенд — №42 (все
9 строк). Скорость (29.11.2026, 10:34 МСК), медиана из 5, при чужой нагрузке
(load 4,5–5,2, тихой машины в сессии не было): новый хук — живой корень
98/97 мс (python 3.15.2) и 98/97 (3.9.6), дерево ворктри — 96/94 и 99/96;
хук из main против нового вразнобой на тех же деревьях, холодный/тёплый:
живой корень — 97/95 против 96/94 (python 3.15.2) и 99/97 против 98/99
(3.9.6); дерево ворктри — 100/97 против 100/100 и 103/102 против 103/101 —
цена в пределах разброса (сравнивать внутри пары: одиночный замер и
вразнобой — разные прогоны).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

SC = os.path.dirname(os.path.realpath(__file__))
WATCH = os.environ.get("WATCH") or os.path.join(os.path.dirname(SC), "hooks",
                                                "sha-watch.py")
if not os.path.isfile(WATCH):
    # Иначе одинаковые красные «код 2» с путём, обрезанным до 60 знаков
    sys.exit(f"стенд: хука нет — {WATCH} (WATCH=<путь> называет копию)")
GITCFG = ("-c", "user.name=t", "-c", "user.email=t@t")
results = []          # (номер, имя, ошибка или None)
kinds = {"печатает": 0, "молчит": 0}


def git(*args, **kw):
    return subprocess.run(["git", *args], capture_output=True, text=True, **kw)


def g(repo, *args):
    p = git("-C", repo, *GITCFG, *args)
    assert p.returncode == 0, p.stderr
    return p.stdout.strip()


def is_name(sha):
    """И цифру, и букву a–f обязана иметь именно СОКРАЩЁННАЯ форма: хук
    цитирует как есть, и `0777267` — не имя по предикату, даже если полная
    форма букву имеет (28.11.2026: 4% прогонов краснели именно на этом)."""
    return all(bool(re.search(r"[a-f]", t) and re.search(r"\d", t))
               for t in (sha[:7], sha))


SALT = [0]


def commit(repo, msg="c"):
    """Коммит с именем, в котором есть цифра и буква a–f. Сообщение солится
    счётчиком: два пустых коммита с одним родителем в одну секунду — один SHA."""
    for _ in range(500):
        SALT[0] += 1
        g(repo, "commit", "-q", "--allow-empty", "-m", f"{msg} {SALT[0]}")
        sha = g(repo, "rev-parse", "HEAD")
        if is_name(sha):
            return sha
    raise SystemExit("git не дал подходящего имени")


def digits_commit(repo):
    """Висячий коммит вне main (без refs), у которого СОКРАЩЁННОЕ имя — одни
    цифры: токен по регулярке есть, и отсекает его только фильтр «цифра и
    буква». Вероятность (10/16)^7 ≈ 3,7% за попытку."""
    tree = g(repo, "rev-parse", "HEAD^{tree}")
    for i in range(5000):
        sha = g(repo, "commit-tree", tree, "-m", f"цифры {i}")
        if sha[:7].isdigit():
            assert g(repo, "rev-parse", "--verify", f"{sha[:7]}^{{commit}}") == sha
            return sha
    raise SystemExit("git не дал имени из одних цифр")


def put(repo, rel, text):
    path = os.path.join(repo, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def stub(folder, verb):
    """Каталог с заглушкой git на PATH: команда verb выходит 128, остальное —
    настоящему git (№37, №40, №45)."""
    put(folder, "git", '#!/bin/sh\ncase " $* " in *" ' + verb + ' "*) exit 128 ;; esac\n'
                      f'exec "{shutil.which("git")}" "$@"\n')
    os.chmod(os.path.join(folder, "git"), 0o755)


def unsorted_pair(repo, names, text, sub=None):
    """Для №33: раскладывает text по backlog/<имя> (файлам; при sub — каталогам
    с файлом sub), имена — от последнего по сортировке к первому, и
    возвращает (первый по сортировке, первый по порядку файловой системы), как
    только они расходятся. Не разошлись — (None, None): порядок файловой
    системы как сортировка, и «обход без сортировки» неотличим — проба слепа."""
    base = os.path.join(repo, "backlog")
    live = []
    for n in reversed(names):
        put(repo, os.path.join("backlog", n, *([sub] if sub else [])), text)
        live = sorted(live + [n])
        first_fs = [f for f in os.listdir(base) if f in live][0]
        if first_fs != live[0]:
            return live[0], first_fs
    return None, None


def repo(name, branch="main", backlog=True):
    r = os.path.join(TMP, name)
    os.makedirs(r)
    g(r, "init", "-q", "-b", branch)
    if backlog:
        put(r, "backlog/a.md", "заметка\n")
        g(r, "add", ".")
        commit(r, "корень")
    return r


def side(repo, name="side", base="main"):
    """Коммит на боковой ветке; возвращает (sha, ветка). base — ветка, на которую
    вернуться: ствол репозитория (у части фикстур DF-49 — master) либо HEAD."""
    g(repo, "checkout", "-q", "-b", name)
    sha = commit(repo, "боковой")
    g(repo, "checkout", "-q", base)
    return sha


def hook(cwd, session=None, zcode=False, payload=None, raw=None, state=None,
         path=None):
    """Один вызов хука: (stdout, stderr, код). state — иной каталог состояния."""
    env = dict(os.environ)
    env.pop("ZCODE_SESSION_ID", None)
    env["HOME"] = HOME
    env["SHA_WATCH_STATE_DIR"] = state or STATE
    if path:                         # иной PATH: заглушка git впереди (№40)
        env["PATH"] = path
    if zcode:
        env["ZCODE_SESSION_ID"] = "t-stand"
    if raw is None:
        pay = {"cwd": cwd}
        if session is not None:
            pay["session_id"] = session
        pay.update(payload or {})
        raw = json.dumps(pay)
    p = subprocess.run([sys.executable, WATCH], input=raw, capture_output=True,
                       text=True, env=env, cwd=cwd or TMP, timeout=60)
    return p.stdout, p.stderr, p.returncode


def silent(n, name, cwd, session, **kw):
    kinds["молчит"] += 1
    out, err, rc = hook(cwd, session, **kw)
    results.append((n, name, None if (out == "" and err == "" and rc == 0)
                    else f"код {rc}, stdout {out[:60]!r}, stderr {err[:60]!r}"))


def prints(n, name, cwd, session, need, forbid=(), zcode=False, **kw):
    """need — имена, каждое в своей строке вместе с путём файла [(имя, файл)]."""
    kinds["печатает"] += 1
    out, err, rc = hook(cwd, session, zcode=zcode, **kw)
    bad = None
    lines = out.splitlines()
    if err or rc != 0:
        bad = f"код {rc}, stderr {err[:60]!r}"
    elif zcode:
        try:
            doc = json.loads(out)
            ok = list(doc) == ["additionalContext"] and out.count("\n") <= 1
            lines = doc["additionalContext"].split("\n")
        except (ValueError, KeyError, TypeError):
            ok = False
        if not ok:
            bad = f"не один JSON: {out[:80]!r}"
    if bad is None:
        if len(lines) != len(need):
            bad = f"строк {len(lines)} из {len(need)}: {out[:80]!r}"
        else:
            for (tok, f), line in zip(need, lines):
                if tok not in line or f not in line or any(x in line for x in forbid):
                    bad = f"ожидал {tok} {f}, получил {line[:70]!r}"
    results.append((n, name, bad))


def sha_files(folder):
    """Файлы состояния (*.sha.json) в каталоге, по имени."""
    if not os.path.isdir(folder):
        return []
    return sorted(f for f in os.listdir(folder) if f.endswith(".sha.json"))


def raw_state(session, folder=None):
    """Байты файла состояния сессии; None — файла нет."""
    try:
        with open(os.path.join(folder or STATE, session + ".sha.json"), "rb") as f:
            return f.read()
    except OSError:
        return None


def state_doc(session, folder=None):
    """Файл состояния сессии целиком — сверка формы; None — файла нет."""
    try:
        with open(os.path.join(folder or STATE, session + ".sha.json"),
                  encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def state_list(session, root, folder=None):
    """Перечень корня root в файле сессии формата 2; None — нет файла, версии
    либо корня в нём."""
    try:
        with open(os.path.join(folder or STATE, session + ".sha.json"),
                  encoding="utf-8") as f:
            doc = json.load(f)
        return doc["roots"].get(root) if doc.get("v") == 2 else None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


TMP = os.path.realpath(tempfile.mkdtemp(prefix="chk-sha-"))
# realpath: git отдаёт корень физическим путём (macOS: /var → /private/var), и
# ключ состояния обязан совпасть с путём фикстуры — иначе сверки файла слепы
STATE = os.path.join(TMP, "state")
HOME = os.path.join(TMP, "home")      # с ним зовётся хук: живой state/ не трогается
LIVE = os.path.join(HOME, ".claude", "state")
BEFORE = len(sha_files(LIVE))
try:
    # --- №1–7, №30, №35: одно имя вне main ----------------------------------
    # Сессия, которой предстоит печатать, берёт базлайн до события — строки
    # hook(…) с пометкой «базлайн»: молчание первого обхода проверяет №3.
    A = repo("a")
    m1 = commit(A, "main-один")
    m2 = g(A, "rev-parse", "HEAD")
    put(A, "backlog/task.md", f"в main: `{m1[:7]}`, `{m2}`\n")
    silent(1, "все имена в main — пусто, plain", A, "s1")
    silent(2, "все имена в main — пусто, ZCode", A, "s1", zcode=True)
    got = state_list("s1", A)
    kinds["молчит"] += 1
    results.append((35, "первый обход без имён вне main ставит отметку — файл с пустым перечнем",
                    None if got == [] else f"в файле {got!r}"))
    # сессии в payload нет — только env; файл t-stand заводит эта строка,
    # и в новом корне он нужен №30
    silent(30, "сессия только из env — первый обход молчит", A, None, zcode=True)
    got = state_list("t-stand", A)
    results[-1] = (30, results[-1][1], results[-1][2] or (
        None if got == [] else f"в файле {got!r}"))
    s1 = side(A)
    put(A, "backlog/task.md", f"в main: `{m1[:7]}`; ветка: `{s1[:7]}`\n")
    prints(35, "имя, появившееся после пустого первого обхода, печатается", A, "s1",
           [(s1, "backlog/task.md")])
    silent(3, "имя вне main — первый обход молчит", A, "s3")
    got = state_list("s3", A)
    results[-1] = (3, results[-1][1], results[-1][2] or (
        None if got == [s1] else f"в файле {got!r}"))
    silent(4, "повтор с тем же деревом пуст", A, "s3")
    silent(5, "первый обход в ZCode — пусто, как plain", A, "s5z", zcode=True)
    hook(A, "s5p")                                # базлайн
    hook(A, "s5z2", zcode=True)                   # базлайн
    s5 = side(A, "s5")
    put(A, "backlog/five.md", f"`{s5[:7]}`\n")
    p_out = hook(A, "s5p")[0]
    prints(5, "второе событие в ZCode — один JSON, равный plain", A, "s5z",
           [(s5, "backlog/five.md")], zcode=True)
    z_out = hook(A, "s5z2", zcode=True)[0]
    results[-1] = (5, results[-1][1], results[-1][2] or (
        None if p_out and z_out and json.loads(z_out) == {"additionalContext": p_out.strip()}
        else f"JSON {z_out[:60]!r} ≠ plain {p_out[:60]!r}"))
    hook(A, "s6")                                 # базлайн
    g(A, "merge", "-q", "--ff-only", "side")
    silent(6, "после влития в main пусто", A, "s6")
    m3 = commit(A, "main left")                   # новое имя — из main
    put(A, "backlog/in-main.md", f"`{m3[:7]}`\n")
    silent(6, "цитата имени из main, появившаяся после базлайна, молчит", A, "s6")
    hook(A, "s7")                                 # базлайн
    s7 = side(A, "side2")
    put(A, "backlog/gone.md", f"`{s7[:7]}`\n")
    prints(7, "цитата появилась", A, "s7", [(s7, "backlog/gone.md")])
    os.unlink(os.path.join(A, "backlog/gone.md"))
    silent(7, "после исчезновения цитаты пусто", A, "s7")
    put(A, "backlog/gone.md", f"`{s7[:7]}`\n")
    silent(7, "сказанная цитата, исчезнувшая и вернувшаяся, молчит", A, "s7")

    # --- №8–13, №31: ложные ---------------------------------------------------
    B = repo("b")
    bs = side(B)
    F = "backlog/fp.md"
    blob = ""                                   # имя блоба — с цифрой и буквой a–f
    for i in range(500):
        put(B, F, f"блоб {i}\n")
        blob = g(B, "hash-object", "-w", F)
        if is_name(blob):
            break
    import hashlib
    fp = hashlib.sha256(b"derflow").hexdigest()

    def fp_case(n, name, text, session):
        """Сессия берёт базлайн до цитаты: не-имя молчит и появившись."""
        put(B, F, "заметка\n")
        hook(B, session)                        # базлайн
        put(B, F, text + "\n")
        silent(n, name, B, session)

    fp_case(8, "блоб молчит", f"файл `{blob}`", "s8")
    fp_case(9, "отпечаток sha256 молчит", f"sha256 `{fp}`", "s9")
    fp_case(10, "слова из a–f и дата молчат",
            "added, decade, facade, cafe2026, 2026-11-28, `b459ae30…72ae`", "s10")
    fp_case(11, "токен короче семи знаков молчит", f"`{bs[:6]}`", "s11")
    # суффикс обязан быть не hex: с `000` раз в 4096 прогонов bs[7:10] == "000",
    # и `id-<10 hex>` — законное сокращение, хук его печатает
    fp_case(12, "SHA, влитый в более длинный идентификатор, молчит",
            f"id-{bs[:7]}zz, x{bs[:7]}, {bs}aa", "s12")
    X = repo("foreign")
    xs = commit(X, "чужой")
    fp_case(13, "коммит чужого репозитория молчит", f"`{xs[:7]}` `{xs}`", "s13")
    dg = digits_commit(B)
    fp_case(31, "имя без буквы a–f в сокращённой записи молчит", f"`{dg[:7]}`", "s31")

    # --- №14–15: события ------------------------------------------------------
    C = repo("c")
    c1 = side(C, "c1")
    c2 = side(C, "c2")
    hook(C, "s14")                              # базлайн
    put(C, "backlog/b.md", f"`{c2[:7]}`\n")
    put(C, "backlog/a.md", f"заметка `{c1[:7]}`\n")
    prints(14, "два имени в двух файлах — две строки со своими файлами", C, "s14",
           [(c1, "backlog/a.md"), (c2, "backlog/b.md")])
    c3 = side(C, "c3")
    put(C, "backlog/c.md", f"`{c3[:7]}`\n")
    prints(15, "второе новое имя не перепечатывает первое", C, "s14",
           [(c3, "backlog/c.md")], forbid=(c1[:7], c2[:7]))
    silent(15, "повтор после второго события пуст", C, "s14")

    D = repo("d")
    d1 = side(D, "d")
    g(D, "branch", "-q", "-D", "d")
    put(D, "backlog/d.md", "заметка\n")
    hook(D, "s16")                              # базлайн
    put(D, "backlog/d.md", f"`{d1[:7]}`\n")
    prints(16, "висячий коммит (ветка удалена, объект жив) печатается", D, "s16",
           [(d1, "backlog/d.md")])
    commit(D, "main ушла")
    silent(17, "после ухода main сказанное молчит", D, "s16")
    silent(18, "другая сессия берёт свой базлайн молча", D, "s18")
    got = state_list("s18", D)
    results[-1] = (18, results[-1][1], results[-1][2] or (
        None if got == [d1] else f"в файле {got!r}"))
    d2 = side(D, "d2")
    put(D, "backlog/e.md", f"`{d2[:7]}`\n")
    prints(18, "новое имя печатается каждой сессией своей строкой", D, "s18",
           [(d2, "backlog/e.md")])
    prints(18, "…и первой сессией тоже", D, "s16", [(d2, "backlog/e.md")])
    # сессии в payload нет — только env; файл t-stand заведён в блоке A
    silent(30, "сессия только из env — в новом корне первый обход молчит", D, None,
           zcode=True)
    got = state_list("t-stand", D)
    results[-1] = (30, results[-1][1], results[-1][2] or (
        None if got == sorted([d1, d2]) else f"в файле {got!r}"))
    d3 = side(D, "d3")
    put(D, "backlog/f.md", f"`{d3[:7]}`\n")
    prints(30, "сессия только из env — второе событие даёт один JSON", D, None,
           [(d3, "backlog/f.md")], zcode=True)
    silent(30, "сессия только из env — повтор пуст", D, None, zcode=True)

    # --- №19–24, №32: обставловка ---------------------------------------------
    E = repo("e")
    e1 = side(E, "e")
    put(E, "backlog/e.md", f"`{e1[:7]}`\n")
    files = sha_files(STATE)          # перечисление: без сессии файлов не прибавится
    silent(19, "без session_id молчит всегда — первый", E, None)
    silent(19, "без session_id молчит всегда — второй", E, None)
    e2 = side(E, "e2")
    put(E, "backlog/e2.md", f"`{e2[:7]}`\n")
    silent(19, "без session_id новое имя не печатается", E, None)
    got = sha_files(STATE)
    results[-1] = (19, results[-1][1], results[-1][2] or (
        None if got == files else f"файлов состояния {len(files)} → {len(got)}"))
    NGIT = os.path.join(TMP, "nogit")           # не git, но backlog/ есть
    put(NGIT, "backlog/n.md", "`0a1b2c3`\n")
    silent(20, "не-git пусто", NGIT, "s20")
    NG = repo("nobacklog", backlog=False)
    silent(21, "git без backlog/ пусто", NG, "s21")
    NM = repo("nomain", branch="master")
    nm = commit(NM, "master")
    put(NM, "backlog/m.md", f"`{nm[:7]}`\n")
    silent(22, "ствол master без origin: имя из ствола молчит", NM, "s22")
    nm2 = side(NM, "nm2", base="master")
    put(NM, "backlog/m2.md", f"`{nm2[:7]}`\n")
    prints(22, "ствол master без origin: имя вне ствола печатается", NM, "s22",
           [(nm2, "backlog/m2.md")], forbid=(nm[:7],))
    SUB = os.path.join(E, "sub", "deep")
    os.makedirs(SUB)
    silent(23, "cwd в подкаталоге — первый обход молчит", SUB, "s23")
    e3 = side(E, "e3")
    put(E, "backlog/deep.md", f"`{e3[:7]}`\n")
    prints(23, "cwd в подкаталоге читается как от корня", SUB, "s23",
           [(e3, "backlog/deep.md")])
    # --- DF-51: ключ — корень, а не cwd. Базлайн из подкаталога, событие из
    # корня — и наоборот: при ключе-cwd второй вызов — снова первый обход
    e5 = side(E, "e5")
    put(E, "backlog/e5.md", f"`{e5[:7]}`\n")
    hook(SUB, "s23r")                             # базлайн из подкаталога
    hook(E, "s23s")                               # базлайн из корня
    e6 = side(E, "e6")
    put(E, "backlog/e6.md", f"`{e6[:7]}`\n")
    prints(23, "базлайн из подкаталога — событие из корня печатается", E, "s23r",
           [(e6, "backlog/e6.md")])
    got = state_list("s23r", E)
    results[-1] = (23, results[-1][1], results[-1][2] or (
        None if e6 in (got or []) else f"в файле {got!r}"))
    prints(23, "базлайн из корня — событие из подкаталога печатается", SUB, "s23s",
           [(e6, "backlog/e6.md")])
    silent(24, "пустой stdin пусто", E, "s24", raw="")
    silent(24, "не-JSON stdin пусто", E, "s24", raw="{")
    RAW32 = json.dumps({"session_id": "s32"})
    silent(32, "без cwd в payload — первый обход молчит", E, "s32", raw=RAW32)
    e4 = side(E, "e4")
    put(E, "backlog/e4.md", f"`{e4[:7]}`\n")
    prints(32, "без cwd в payload корень — каталог процесса", E, "s32",
           [(e4, "backlog/e4.md")], raw=RAW32)

    # --- №25–27: рабочее дерево ----------------------------------------------
    F = repo("f")
    f1 = side(F, "f")
    put(F, "backlog/a.md", "заметка\n")
    silent(25, "цитаты ещё нет — пусто", F, "s25")
    put(F, "backlog/a.md", f"заметка `{f1[:7]}`\n")
    prints(25, "незафиксированная цитата печатается при появлении", F, "s25",
           [(f1, "backlog/a.md")])
    hook(F, "s26")                              # базлайн
    f2 = side(F, "f2")
    put(F, "backlog/sub/new.md", f"`{f2[:7]}`\n")
    prints(26, "неотслеженный файл в backlog/sub читается", F, "s26",
           [(f2, "backlog/sub/new.md")], forbid=(f1[:7],))
    W = repo("w")
    wm = g(W, "rev-parse", "HEAD")
    ws = side(W, "ws")
    WT = os.path.join(TMP, "wt")
    g(W, "worktree", "add", "-q", "-b", "wt", WT, "ws")
    put(WT, "backlog/wt.md", "заметка\n")
    hook(WT, "s27")                             # базлайн
    put(WT, "backlog/wt.md", f"main `{wm[:7]}`; ветка `{ws[:7]}`\n")
    prints(27, "ворктри на боковой ветке: имя ветки печатается, из main молчит",
           WT, "s27", [(ws, "backlog/wt.md")], forbid=(wm[:7],))
    silent(27, "ворктри на той же ветке — повтор пуст", WT, "s27")

    # --- №29: тег ---------------------------------------------------------------
    T = repo("t")
    t1 = side(T, "t")
    tag = None
    for i in range(500):
        g(T, "tag", "-a", "tmp", "-m", f"t {i}", t1)
        tag = g(T, "rev-parse", "tmp")
        g(T, "tag", "-d", "tmp")
        if is_name(tag):
            break
    put(T, "backlog/tag.md", "заметка\n")
    hook(T, "s29")                              # базлайн
    put(T, "backlog/tag.md", f"`{tag[:7]}`\n")
    prints(29, "имя аннотированного тега размалывается до коммита", T, "s29",
           [(t1, "backlog/tag.md")], forbid=(tag[:7],))

    # --- №33: первый файл по порядку обхода ----------------------------------
    # Один и тот же токен в двух файлах и в двух каталогах: назван первый по
    # СОРТИРОВАННОМУ порядку обхода. Совпади порядок файловой системы с
    # сортировкой — «обход без сортировки» был бы неотличим; имена подбираются
    # по факту, не вышло — строка красная и говорит об этом.
    U = repo("u")
    u1 = side(U, "u1")
    u2 = side(U, "u2")
    hook(U, "s33")                              # базлайн
    fa, fx = unsorted_pair(U, ["0.md", "1.md", "2.md", "3.md", "4.md", "5.md"],
                           f"`{u1[:7]}`\n")
    da, dx = unsorted_pair(U, ["d0", "d1", "d2", "d3", "d4", "d5"],
                           f"`{u2[:7]}`\n", sub="x.md")
    name33 = "один токен в двух файлах — назван первый по порядку обхода"
    if fa and da:
        prints(33, name33, U, "s33",
               sorted([(u1, f"backlog/{fa}"), (u2, f"backlog/{da}/x.md")],
                      key=lambda x: x[1]),
               forbid=(f"backlog/{fx}", f"backlog/{dx}/"))
    else:
        results.append((33, name33,
                        "слепа: порядок файловой системы совпадает с сортировкой"))

    # --- №34: файл и каталог `main` в корне -----------------------------------
    # Короткое имя `main` git при них считает неоднозначным (fatal: ambiguous
    # argument) — и глушит хука на весь репозиторий; полный ref спасает.
    G = repo("g")
    gs = side(G, "g")
    gs2 = side(G, "g2")
    put(G, "backlog/g.md", "заметка\n")
    hook(G, "s34")                              # базлайн
    put(G, "backlog/g.md", f"`{gs[:7]}`\n")
    put(G, "main", "не ветка\n")
    prints(34, "файл main в корне не глушит хука", G, "s34", [(gs, "backlog/g.md")])
    os.unlink(os.path.join(G, "main"))
    os.makedirs(os.path.join(G, "main"))
    put(G, "backlog/g.md", f"`{gs[:7]}`, `{gs2[:7]}`\n")
    prints(34, "каталог main в корне не глушит хука", G, "s34", [(gs2, "backlog/g.md")])

    # --- №36: имя из базлайна, пропавшее и вернувшееся ------------------------
    V = repo("v")
    v1 = side(V, "v1")
    put(V, "backlog/v.md", f"`{v1[:7]}`\n")
    hook(V, "s36")                              # базлайн
    os.unlink(os.path.join(V, "backlog/v.md"))
    silent(36, "имя из базлайна пропало — пусто", V, "s36")
    v2 = side(V, "v2")
    put(V, "backlog/w.md", f"`{v2[:7]}`\n")
    prints(36, "новое имя при пропавшем из базлайна печатается", V, "s36",
           [(v2, "backlog/w.md")])
    put(V, "backlog/v.md", f"`{v1[:7]}`\n")
    silent(36, "имя из базлайна, пропавшее и вернувшееся, молчит", V, "s36")

    # --- №37: отказ git на первом обходе ---------------------------------------
    # Заглушка git на PATH отказывает на rev-list: корень rev-parse ещё отдаёт.
    # Снятая refs/heads/main — больше не отказ, а «ствола нет» (DF-49, №45).
    R = repo("r")
    r1 = side(R, "r1")
    put(R, "backlog/r.md", f"`{r1[:7]}`\n")
    B37 = os.path.join(TMP, "bin37")
    stub(B37, "rev-list")
    silent(37, "git отказал на первом обходе — пусто", R, "s37",
           path=B37 + os.pathsep + os.environ.get("PATH", "/usr/bin:/bin"))
    got = state_list("s37", R)
    results[-1] = (37, results[-1][1], results[-1][2] or (
        None if got is None else f"отказ поставил отметку {got!r}"))
    silent(37, "следом успешный обход — первый, молчит", R, "s37")
    got = state_list("s37", R)
    results[-1] = (37, results[-1][1], results[-1][2] or (
        None if got == [r1] else f"в файле {got!r}"))
    r2 = side(R, "r2")
    put(R, "backlog/r2.md", f"`{r2[:7]}`\n")
    prints(37, "после отказа событие печатается", R, "s37",
           [(r2, "backlog/r2.md")], forbid=(r1[:7],))

    # --- №38–39: памяти нет или она битая — решение владельца 28.11.2026 ------
    O = repo("o")
    o1 = side(O, "o1")
    put(O, "backlog/o.md", f"`{o1[:7]}`\n")
    RO = os.path.join(TMP, "ro")                # только чтение; под root проба слепа
    os.makedirs(RO)
    os.chmod(RO, 0o500)
    silent(38, "каталог состояния недоступен на запись — первый обход пусто", O, "s38",
           state=RO)
    o2 = side(O, "o2")
    put(O, "backlog/o2.md", f"`{o2[:7]}`\n")
    silent(38, "каталог состояния недоступен на запись — появление молчит", O, "s38",
           state=RO)
    os.chmod(RO, 0o700)
    os.makedirs(os.path.join(TMP, "rw"))   # заведёт стенд: заглушка его не создаст
    RW = os.path.join(TMP, "rw")     # запись есть, потом её снимают
    hook(O, "s38w", state=RW)        # базлайн, пока каталог писался
    o3 = side(O, "o3")
    put(O, "backlog/o3.md", f"`{o3[:7]}`\n")
    os.chmod(RW, 0o500)
    silent(38, "каталог закрылся после базлайна — появление молчит", O, "s38w",
           state=RW)
    os.chmod(RW, 0o700)
    got = state_list("s38w", O, RW)
    results[-1] = (38, results[-1][1], results[-1][2] or (
        None if got == sorted([o1, o2]) else f"в файле {got!r}"))
    Q = repo("q")
    q1 = side(Q, "q1")
    put(Q, "backlog/q.md", f"`{q1[:7]}`\n")
    os.makedirs(STATE, exist_ok=True)
    put(STATE, "s39.sha.json", "{не json")
    silent(39, "битый файл состояния — первый обход молчит", Q, "s39")
    got = state_list("s39", Q)
    results[-1] = (39, results[-1][1], results[-1][2] or (
        None if got == [q1] else f"в файле {got!r}"))
    q2 = side(Q, "q2")
    put(Q, "backlog/q2.md", f"`{q2[:7]}`\n")
    prints(39, "битый файл состояния заменён базлайном — событие печатается", Q, "s39",
           [(q2, "backlog/q2.md")], forbid=(q1[:7],))
    # валидный JSON, но перечень корня — null: файл не битый, форма неверная
    put(STATE, "s39n.sha.json", json.dumps({"v": 2, "roots": {Q: None}}))
    silent(39, "перечень неверной формы — снова базлайн, молчит", Q, "s39n")
    got = state_list("s39n", Q)
    results[-1] = (39, results[-1][1], results[-1][2] or (
        None if got == sorted([q1, q2]) else f"в файле {got!r}"))
    q3 = side(Q, "q3")
    put(Q, "backlog/q3.md", f"`{q3[:7]}`\n")
    prints(39, "перечень неверной формы заменён базлайном — событие печатается", Q, "s39n",
           [(q3, "backlog/q3.md")], forbid=(q1[:7], q2[:7]))
    # --- №40: отказ одного cat-file на первом обходе -----------------------------
    # Заглушка git на PATH: cat-file выходит 128, остальное — настоящему git.
    BIN = os.path.join(TMP, "bin")
    stub(BIN, "cat-file")
    BINP = BIN + os.pathsep + os.environ.get("PATH", "/usr/bin:/bin")
    W = repo("w40")
    w1 = side(W, "w1")
    put(W, "backlog/w.md", f"`{w1[:7]}`\n")
    silent(40, "cat-file отказал на первом обходе — пусто", W, "s40", path=BINP)
    got = state_list("s40", W)
    results[-1] = (40, results[-1][1], results[-1][2] or (
        None if got is None else f"отказ поставил отметку {got!r}"))
    silent(40, "следом успешный обход — первый, молчит", W, "s40")
    got = state_list("s40", W)
    results[-1] = (40, results[-1][1], results[-1][2] or (
        None if got == [w1] else f"в файле {got!r}"))
    w2 = side(W, "w2")
    put(W, "backlog/w2.md", f"`{w2[:7]}`\n")
    prints(40, "после отказа cat-file событие печатается", W, "s40",
           [(w2, "backlog/w2.md")], forbid=(w1[:7],))
    # --- №41: два корня у одной сессии — ключ корень (DF-51) ------------------
    # Код верен с DF-48, но строки с двумя корнями не было: мутанты «запись
    # стирает прочие корни» и «ключ — cwd» проходили стенд зелёным.
    H = repo("h")
    h1 = side(H, "h1")
    put(H, "backlog/h.md", f"`{h1[:7]}`\n")
    silent(41, "первый корень — первый обход молчит", H, "s41")
    I = repo("i")
    i1 = side(I, "i1")
    put(I, "backlog/i.md", f"`{i1[:7]}`\n")
    silent(41, "второй корень — свой первый обход молчит", I, "s41")
    i2 = side(I, "i2")
    put(I, "backlog/i2.md", f"`{i2[:7]}`\n")
    prints(41, "во втором корне новое имя печатается", I, "s41",
           [(i2, "backlog/i2.md")])
    h2 = side(H, "h2")
    put(H, "backlog/h2.md", f"`{h2[:7]}`\n")
    prints(41, "первый корень после записи второго — базлайн держится, имя печатается",
           H, "s41", [(h2, "backlog/h2.md")], forbid=(h1, i1, i2))
    got = (state_list("s41", H), state_list("s41", I))
    results[-1] = (41, results[-1][1], results[-1][2] or (
        None if got == (sorted([h1, h2]), sorted([i1, i2])) else f"в файле {got!r}"))
    silent(41, "возврат во второй корень — повтор пуст", I, "s41")

    # --- №42: нечитаемый файл или каталог в backlog/ — проход не считается -----
    N = repo("n")
    n1 = side(N, "n1")
    put(N, "backlog/n.md", f"`{n1[:7]}`\n")
    NF = os.path.join(N, "backlog", "n.md")
    os.chmod(NF, 0)
    silent(42, "нечитаемый файл — первый обход молчит", N, "s42")
    got = state_list("s42", N)
    results[-1] = (42, results[-1][1], results[-1][2] or (
        None if got is None else f"проход поставил отметку {got!r}"))
    os.chmod(NF, 0o644)
    silent(42, "файл стал читаемым — следом первый обход молчит", N, "s42")
    got = state_list("s42", N)
    results[-1] = (42, results[-1][1], results[-1][2] or (
        None if got == [n1] else f"в файле {got!r}"))
    n2 = side(N, "n2")
    put(N, "backlog/n2.md", f"`{n2[:7]}`\n")
    prints(42, "после нечитаемого событие печатается", N, "s42",
           [(n2, "backlog/n2.md")], forbid=(n1,))
    n3 = side(N, "n3")
    put(N, "backlog/n3.md", f"`{n3[:7]}`\n")
    os.chmod(NF, 0)
    was = raw_state("s42")
    silent(42, "нечитаемый файл после базлайна — событие молчит", N, "s42")
    results[-1] = (42, results[-1][1], results[-1][2] or (
        None if was is not None and raw_state("s42") == was
        else "файл состояния изменён" if was is not None else "файла состояния нет"))
    os.chmod(NF, 0o644)
    prints(42, "файл стал читаемым — событие печатается один раз", N, "s42",
           [(n3, "backlog/n3.md")], forbid=(n1, n2))
    ND = os.path.join(N, "backlog", "ro")
    n4 = side(N, "n4")
    put(ND, "x.md", f"`{n4[:7]}`\n")
    os.chmod(ND, 0o500)       # только чтение: читается — это не «нечитаемый»
    prints(42, "каталог только для чтения читается — событие печатается", N, "s42",
           [(n4, "backlog/ro/x.md")], forbid=(n1, n2, n3))
    os.chmod(ND, 0o700)
    n5 = side(N, "n5")
    put(N, "backlog/n5.md", f"`{n5[:7]}`\n")
    os.chmod(ND, 0)
    was = raw_state("s42")
    silent(42, "нечитаемый каталог — событие молчит", N, "s42")
    results[-1] = (42, results[-1][1], results[-1][2] or (
        None if was is not None and raw_state("s42") == was
        else "файл состояния изменён" if was is not None else "файла состояния нет"))
    os.chmod(ND, 0o700)
    prints(42, "каталог стал читаемым — событие печатается один раз", N, "s42",
           [(n5, "backlog/n5.md")], forbid=(n1, n2, n3, n4))
    silent(42, "повтор пуст", N, "s42")

    # --- №43: короткая и полная запись одного коммита — одно имя (DF-51) ------
    K = repo("k")
    k1 = side(K, "k1")
    put(K, "backlog/k.md", f"`{k1[:7]}`\n")
    silent(43, "первый обход по короткой записи молчит", K, "s43")
    got = state_list("s43", K)
    results[-1] = (43, results[-1][1], results[-1][2] or (
        None if got == [k1] else f"в файле {got!r}"))
    put(K, "backlog/full.md", f"`{k1}`\n")
    silent(43, "полная запись после первого обхода молчит", K, "s43")
    k2 = side(K, "k2")
    put(K, "backlog/k2.md", f"`{k2}`\n")
    prints(43, "событие в полной записи печатает имя коммита", K, "s43",
           [(k2, "backlog/k2.md")], forbid=(k1,))
    put(K, "backlog/k2s.md", f"`{k2[:7]}`\n")
    silent(43, "короткая запись того же коммита следом молчит", K, "s43")
    # обе записи в одном ходе: одна строка, файл — первый по порядку обхода
    # (файлы каталога раньше подкаталогов, строкой пути выходит наоборот)
    k3 = side(K, "k3")
    put(K, "backlog/a/k3.md", f"`{k3}`\n")
    put(K, "backlog/z.md", f"`{k3[:7]}`\n")
    prints(43, "обе записи в одном ходе — одна строка, файл первый по порядку обхода",
           K, "s43", [(k3, "backlog/z.md")], forbid=("backlog/a/",))
    got = state_list("s43", K)
    results[-1] = (43, results[-1][1], results[-1][2] or (
        None if got == sorted([k1, k2, k3]) else f"в файле {got!r}"))
    # подкаталог `a` против файла в соседнем `b`: обход приходит в `a/x` раньше;
    # порядок «по уровню, потом по пути» назвал бы файл из `b`
    k4 = side(K, "k4")
    put(K, "backlog/a/x/k4.md", f"`{k4}`\n")
    put(K, "backlog/b/y.md", f"`{k4[:7]}`\n")
    prints(43, "подкаталог раньше соседнего каталога — назван файл из подкаталога",
           K, "s43", [(k4, "backlog/a/x/k4.md")], forbid=("backlog/b/",))

    # --- №44: файл прежнего формата — один новый базлайн молча (DF-51) --------
    OLD = repo("old")
    o1 = side(OLD, "o1")
    put(OLD, "backlog/o.md", f"`{o1[:7]}`\n")
    OLDR = repo("oldr")
    o4 = side(OLDR, "o4")
    put(OLDR, "backlog/o.md", f"`{o4[:7]}`\n")
    # файл формата DF-48 — {корень: [записи]}, без версии
    os.makedirs(STATE, exist_ok=True)
    put(STATE, "s44.sha.json", json.dumps({OLD: [o1[:7]], OLDR: [o4[:7]]}))
    o2 = side(OLD, "o2")
    put(OLD, "backlog/o2.md", f"`{o2[:7]}`\n")    # появилось по старому перечню
    silent(44, "файл прежнего формата — новый базлайн молчит", OLD, "s44")
    got = state_doc("s44")
    results[-1] = (44, results[-1][1], results[-1][2] or (
        None if got == {"v": 2, "roots": {OLD: sorted([o1, o2])}}
        else f"в файле {got!r}"))
    o3 = side(OLD, "o3")
    put(OLD, "backlog/o3.md", f"`{o3[:7]}`\n")
    prints(44, "после нового базлайна событие печатается", OLD, "s44",
           [(o3, "backlog/o3.md")], forbid=(o1, o2))
    o5 = side(OLDR, "o5")
    put(OLDR, "backlog/o5.md", f"`{o5[:7]}`\n")
    silent(44, "второй корень прежнего файла — свой новый базлайн молчит", OLDR, "s44")
    o6 = side(OLDR, "o6")
    put(OLDR, "backlog/o6.md", f"`{o6[:7]}`\n")
    prints(44, "и в нём после нового базлайна событие печатается", OLDR, "s44",
           [(o6, "backlog/o6.md")], forbid=(o4, o5))
    got = (state_list("s44", OLD), state_list("s44", OLDR))
    results[-1] = (44, results[-1][1], results[-1][2] or (
        None if got == (sorted([o1, o2, o3]), sorted([o4, o5, o6]))
        else f"в файле {got!r}"))
    # файл с версией, но битый выше корней — без "roots" либо "roots" не
    # словарь: читается как пустой, иначе KeyError либо AttributeError глушат
    # сессию на каждом ходе, и файл не заменяется
    NOB = repo("nob")
    b1 = side(NOB, "b1")
    put(NOB, "backlog/b.md", f"`{b1[:7]}`\n")
    put(STATE, "s44n.sha.json", json.dumps({"v": 2}))
    silent(44, "файл с версией, но без перечней — читается как пустой, молчит",
           NOB, "s44n")
    got = state_doc("s44n")
    results[-1] = (44, results[-1][1], results[-1][2] or (
        None if got == {"v": 2, "roots": {NOB: [b1]}} else f"в файле {got!r}"))
    b2 = side(NOB, "b2")
    put(NOB, "backlog/b2.md", f"`{b2[:7]}`\n")
    prints(44, "после файла без перечней событие печатается", NOB, "s44n",
           [(b2, "backlog/b2.md")], forbid=(b1,))
    LST = repo("lst")
    l1 = side(LST, "l1")
    put(LST, "backlog/l.md", f"`{l1[:7]}`\n")
    put(STATE, "s44l.sha.json", json.dumps({"v": 2, "roots": [LST]}))
    silent(44, "перечни не словарь — читается как пустой, молчит", LST, "s44l")
    got = state_doc("s44l")
    results[-1] = (44, results[-1][1], results[-1][2] or (
        None if got == {"v": 2, "roots": {LST: [l1]}} else f"в файле {got!r}"))
    l2 = side(LST, "l2")
    put(LST, "backlog/l2.md", f"`{l2[:7]}`\n")
    prints(44, "после перечней не словарём событие печатается", LST, "s44l",
           [(l2, "backlog/l2.md")], forbid=(l1,))

    # --- №45: ствол — обе истории, локальная и origin (DF-49) -------------------
    # До DF-49 историей служила одна локальная refs/heads/main: репозиторий со
    # стволом master молчал целиком, имя, влитое в origin/main при отстающей
    # локальной, звалось вне истории. Имя ствола — по origin/HEAD; нет его —
    # первое из main, master, у которого есть локальная ветка либо origin/<имя>
    # (решение владельца 29.11.2026). Клоны настоящие: git clone ставит
    # origin/HEAD на ветку источника; источники — фикстуры выше.
    SRC = repo("src", branch="master")
    s0 = g(SRC, "rev-parse", "HEAD")
    MA = os.path.join(TMP, "ma")
    git("clone", "-q", SRC, MA)
    assert g(MA, "symbolic-ref", "refs/remotes/origin/HEAD") == "refs/remotes/origin/master"
    ma1 = side(MA, "ma1", base="master")
    put(MA, "backlog/ma.md", f"ствол `{s0[:7]}`\n")
    silent(45, "ствол master по origin/HEAD: имя из ствола молчит", MA, "s45")
    got = state_list("s45", MA)
    results[-1] = (45, results[-1][1], results[-1][2] or (
        None if got == [] else f"в файле {got!r}"))
    put(MA, "backlog/ma1.md", f"`{ma1[:7]}`\n")
    prints(45, "ствол master по origin/HEAD: имя вне ствола печатается со своим стволом",
           MA, "s45", [(ma1, "backlog/ma1.md")], forbid=("вне истории main",))
    # origin ушёл вперёд, локальная отстаёт (mprz, gmb_v2): fetch без слияния
    adv1 = commit(SRC, "на origin")
    g(MA, "fetch", "-q", "origin")
    assert g(MA, "rev-parse", "refs/remotes/origin/master") == adv1
    put(MA, "backlog/origin.md", f"`{adv1[:7]}`\n")
    silent(45, "локальная ветка ствола отстаёт от origin: имя из origin молчит", MA, "s45")
    # влито локально, не запушено (romantsova.store): в истории по локальной
    ma2 = side(MA, "ma2", base="master")
    g(MA, "merge", "-q", "--ff-only", "ma2")
    put(MA, "backlog/ma2.md", f"`{ma2[:7]}`\n")
    silent(45, "имя, влитое в ствол локально и не запушенное, молчит", MA, "s45")
    got = state_list("s45", MA)
    results[-1] = (45, results[-1][1], results[-1][2] or (
        None if got == [ma1] else f"в файле {got!r}"))
    # локальной ветки ствола нет, origin/<ствол> жива: отсутствие ветки — не отказ.
    # Сессия новая: влитый локально ma2 с удалением ветки стал вне истории — событие
    adv2 = commit(SRC, "на origin ещё")
    g(MA, "fetch", "-q", "origin")
    g(MA, "checkout", "-q", "--detach")
    g(MA, "branch", "-q", "-D", "master")
    put(MA, "backlog/origin2.md", f"`{adv2[:7]}`\n")
    hook(MA, "s45l")                             # базлайн: ma1 и ma2 вне истории, молча
    got = state_list("s45l", MA)
    kinds["молчит"] += 1
    results.append((45, "локальной ветки ствола нет: влитый локально уходит в базлайн молча",
                    None if got == sorted([ma1, ma2]) else f"в файле {got!r}"))
    silent(45, "локальной ветки ствола нет: имя из origin молчит", MA, "s45l")
    ma4 = side(MA, "ma4", base="HEAD")
    put(MA, "backlog/ma4.md", f"`{ma4[:7]}`\n")
    prints(45, "локальной ветки ствола нет: событие печатается", MA, "s45l",
           [(ma4, "backlog/ma4.md")])
    # remote назван не origin (sms-gate: deploy, deploy-remote, github):
    # origin/HEAD нет, ствол локальный; имя из github/master зовётся вне истории
    adv3 = commit(SRC, "на origin третье")
    g(MA, "fetch", "-q", "origin")               # ещё до переименования
    g(MA, "remote", "rename", "origin", "github")
    g(MA, "checkout", "-q", "-b", "master", s0)  # ствол локальный — только корень
    put(MA, "backlog/gh.md", "заметка\n")
    hook(MA, "s45o")                             # базлайн: ствол стал локальным
    off6 = sorted([ma1, ma2, ma4, adv1, adv2])
    got = state_list("s45o", MA)
    kinds["молчит"] += 1
    results.append((45, "remote назван не origin: базлайн — имена из бывшего origin вне локального ствола",
                    None if got == off6 else f"в файле {got!r}"))
    s0b = commit(MA, "на локальном стволе")
    put(MA, "backlog/gh.md", f"ствол `{s0b[:7]}`\n")
    silent(45, "remote назван не origin: имя из локального ствола молчит", MA, "s45o")
    put(MA, "backlog/gh.md", f"`{adv3[:7]}`\n")
    prints(45, "remote назван не origin: имя вне локального ствола печатается", MA, "s45o",
           [(adv3, "backlog/gh.md")])
    # origin есть, origin/HEAD не задан (git remote add вместо clone): ствол —
    # первое из main, master; обе ветки есть — main
    # ствол main, локальная отстаёт (mprz, gmb_v2): до DF-49 имя из origin/main
    # звалось вне истории — ложная тревога
    NH = os.path.join(TMP, "nh")
    git("clone", "-q", A, NH)
    adv4 = commit(A, "на origin у a")
    g(NH, "fetch", "-q", "origin")
    put(NH, "backlog/nh.md", f"`{adv4[:7]}`\n")
    silent(45, "ствол main по origin/HEAD, локальная отстаёт: имя из origin/main молчит",
           NH, "s45m")
    got = state_list("s45m", NH)
    results[-1] = (45, results[-1][1], results[-1][2] or (
        None if got == [] else f"в файле {got!r}"))
    # origin есть, origin/HEAD не задан (git remote add вместо clone): ствол —
    # первое из main, master; обе ветки есть — main
    git("-C", NH, "symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
    assert git("-C", NH, "symbolic-ref", "-q", "refs/remotes/origin/HEAD").returncode != 0
    nh0 = g(NH, "rev-parse", "refs/heads/main")
    put(NH, "backlog/nh.md", f"ствол `{nh0[:7]}`\n")
    silent(45, "origin/HEAD не задан: ствол main, имя из него молчит", NH, "s45h")
    nh1 = side(NH, "master", base="main")
    put(NH, "backlog/nh1.md", f"`{nh1[:7]}`\n")
    prints(45, "origin/HEAD не задан, обе ветки есть: ствол main — имя из master зовётся",
           NH, "s45h", [(nh1, "backlog/nh1.md")], forbid=("вне истории master",))
    # ствола нет вовсе: ни main, ни master, ни origin/HEAD — проход не считается
    NT = repo("nt", branch="develop")
    nt1 = commit(NT, "develop")
    put(NT, "backlog/nt.md", f"`{nt1[:7]}`\n")
    silent(45, "ствола нет вовсе — пусто", NT, "s45n")
    got = state_list("s45n", NT)
    results[-1] = (45, results[-1][1], results[-1][2] or (
        None if got is None else f"проход поставил отметку {got!r}"))
    # файл и каталог `master` в корне: короткое имя git считает неоднозначным
    GM = repo("gm", branch="master")
    gm1 = side(GM, "gm1", base="master")
    gm2 = side(GM, "gm2", base="master")
    put(GM, "backlog/gm.md", "заметка\n")
    hook(GM, "s45g")                              # базлайн
    put(GM, "backlog/gm.md", f"`{gm1[:7]}`\n")
    put(GM, "master", "не ветка\n")
    prints(45, "файл master в корне не глушит хука", GM, "s45g", [(gm1, "backlog/gm.md")])
    os.unlink(os.path.join(GM, "master"))
    os.makedirs(os.path.join(GM, "master"))
    put(GM, "backlog/gm.md", f"`{gm1[:7]}`, `{gm2[:7]}`\n")
    prints(45, "каталог master в корне не глушит хука", GM, "s45g", [(gm2, "backlog/gm.md")])
    # отказ for-each-ref: история не прочитана — проход не считается. Фикстура со
    # стволом main: мутант, подставляющий при отказе refs/heads/main, на стволе
    # master молчит сам — rev-list отказывает и там
    B45 = os.path.join(TMP, "bin45")
    stub(B45, "for-each-ref")
    silent(45, "for-each-ref отказал — проход не считается", A, "s45r",
           path=B45 + os.pathsep + os.environ.get("PATH", "/usr/bin:/bin"))
    got = state_list("s45r", A)
    results[-1] = (45, results[-1][1], results[-1][2] or (
        None if got is None else f"отказ поставил отметку {got!r}"))
    # for-each-ref назвал ствол, веток которого нет: настоящий git так не печатает
    # (висячий симлинк origin/HEAD он пропускает, git 2.54), случай держит
    # заглушка — без сторожа rev-list без аргументов читал бы историю HEAD
    B46 = os.path.join(TMP, "bin46")
    put(B46, "git", '#!/bin/sh\ncase " $* " in *" for-each-ref "*) '
        'echo "refs/remotes/origin/HEAD refs/remotes/origin/main"; exit 0 ;; esac\n'
        f'exec "{shutil.which("git")}" "$@"\n')
    os.chmod(os.path.join(B46, "git"), 0o755)
    silent(45, "for-each-ref назвал ствол без веток — проход не считается", NT, "s45e",
           path=B46 + os.pathsep + os.environ.get("PATH", "/usr/bin:/bin"))
    got = state_list("s45e", NT)
    results[-1] = (45, results[-1][1], results[-1][2] or (
        None if got is None else f"ствол без веток поставил отметку {got!r}"))
    # ствол назван иначе (git-flow: develop): первый вызов for-each-ref его ref не
    # видел, читаются вторым вызовом; строка зовёт ствол его именем
    DV = os.path.join(TMP, "dv")
    git("clone", "-q", NT, DV)
    assert g(DV, "symbolic-ref", "refs/remotes/origin/HEAD") == "refs/remotes/origin/develop"
    dv0 = g(DV, "rev-parse", "HEAD")
    put(DV, "backlog/dv.md", f"ствол `{dv0[:7]}`\n")
    silent(45, "ствол develop по origin/HEAD: имя из ствола молчит", DV, "s45d")
    got = state_list("s45d", DV)
    results[-1] = (45, results[-1][1], results[-1][2] or (
        None if got == [] else f"в файле {got!r}"))
    dv1 = side(DV, "dv1", base="develop")
    put(DV, "backlog/dv1.md", f"`{dv1[:7]}`\n")
    prints(45, "ствол develop по origin/HEAD: имя вне ствола печатается со своим стволом",
           DV, "s45d", [(dv1, "backlog/dv1.md")], forbid=("вне истории main",))

finally:
    after = len(sha_files(LIVE))     # до уборки: LIVE лежит в TMP
    shutil.rmtree(TMP, ignore_errors=True)
    results.append((28, "хук зовётся с HOME во временном каталоге — *.sha.json под ним нет",
                    None if after == BEFORE else f"было {BEFORE}, стало {after}"))

results.sort(key=lambda r: r[0])
bad = [r for r in results if r[2]]
for n, name, e in results:
    print(f"  ✅ №{n} {name}" if e is None else f"  ❌ №{n} {name} — {e[:100]}")
print(f"итог: ✅ {len(results) - len(bad)} ❌ {len(bad)} — печатает {kinds['печатает']}, "
      f"молчит {kinds['молчит']}, №28 хук не зовёт")
sys.exit(0 if not bad else 1)
