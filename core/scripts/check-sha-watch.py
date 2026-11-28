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
a–f. №26 ожидает обе строки: сессия там новая, и её первый обход честно называет
и имя, сказанное другой. Всё во временном каталоге, уборка в finally; хук
зовётся с HOME во временном каталоге (№28): живой `~/.claude/state` не
читается и не пишется. «Молчит» = пустой stdout, пустой stderr, код 0.

Заглушки и мутанты — вне git, `~/.claude/tmp/df41/` (mkmut.py, go.sh).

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
    # Иначе 42 одинаковых красных «код 2» с путём, обрезанным до 60 знаков
    sys.exit(f"стенд: хука нет — {WATCH} (WATCH=<путь> называет копию)")
GITCFG = ("-c", "user.name=t", "-c", "user.email=t@t")
results = []          # (номер, имя, ошибка или None)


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


def side(repo, name="side"):
    """Коммит на боковой ветке; возвращает (sha, ветка)."""
    g(repo, "checkout", "-q", "-b", name)
    sha = commit(repo, "боковой")
    g(repo, "checkout", "-q", "main")
    return sha


def hook(cwd, session=None, zcode=False, payload=None, raw=None):
    """Один вызов хука: (stdout, stderr, код)."""
    env = dict(os.environ)
    env.pop("ZCODE_SESSION_ID", None)
    env["HOME"] = HOME
    env["SHA_WATCH_STATE_DIR"] = STATE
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
    out, err, rc = hook(cwd, session, **kw)
    results.append((n, name, None if (out == "" and err == "" and rc == 0)
                    else f"код {rc}, stdout {out[:60]!r}, stderr {err[:60]!r}"))


def prints(n, name, cwd, session, need, forbid=(), zcode=False, **kw):
    """need — имена, каждое в своей строке вместе с путём файла [(имя, файл)]."""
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


def live_count():
    if not os.path.isdir(LIVE):
        return 0
    return len([f for f in os.listdir(LIVE) if f.endswith(".sha.json")])


TMP = tempfile.mkdtemp(prefix="chk-sha-")
STATE = os.path.join(TMP, "state")
HOME = os.path.join(TMP, "home")      # с ним зовётся хук: живой state/ не трогается
LIVE = os.path.join(HOME, ".claude", "state")
BEFORE = live_count()
try:
    # --- №1–7: одно имя вне main --------------------------------------------
    A = repo("a")
    m1 = commit(A, "main-один")
    m2 = g(A, "rev-parse", "HEAD")
    put(A, "backlog/task.md", f"в main: `{m1[:7]}`, `{m2}`\n")
    silent(1, "все имена в main — пусто, plain", A, "s1")
    silent(2, "все имена в main — пусто, ZCode", A, "s1", zcode=True)
    s1 = side(A)
    put(A, "backlog/task.md", f"в main: `{m1[:7]}`; ветка: `{s1[:7]}`\n")
    prints(3, "имя вне main — первый обход даёт строку", A, "s3", [(s1[:7], "backlog/task.md")])
    silent(4, "повтор с тем же деревом пуст", A, "s3")
    p_out = hook(A, "s5p")[0]
    prints(5, "первый обход в ZCode — один JSON, равный plain", A, "s5z",
           [(s1[:7], "backlog/task.md")], zcode=True)
    z_out = hook(A, "s5z2", zcode=True)[0]
    results[-1] = (5, results[-1][1], results[-1][2] or (
        None if p_out and z_out and json.loads(z_out) == {"additionalContext": p_out.strip()}
        else f"JSON {z_out[:60]!r} ≠ plain {p_out[:60]!r}"))
    g(A, "merge", "-q", "--ff-only", "side")
    silent(6, "после влития в main пусто", A, "s6")
    s7 = side(A, "side2")
    put(A, "backlog/gone.md", f"`{s7[:7]}`\n")
    prints(7, "цитата появилась", A, "s7", [(s7[:7], "backlog/gone.md")])
    os.unlink(os.path.join(A, "backlog/gone.md"))
    silent(7, "после исчезновения цитаты пусто", A, "s7")

    # --- №8–13: ложные --------------------------------------------------------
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

    # --- №14–18: события ------------------------------------------------------
    C = repo("c")
    c1 = side(C, "c1")
    c2 = side(C, "c2")
    put(C, "backlog/b.md", f"`{c2[:7]}`\n")
    put(C, "backlog/a.md", f"заметка `{c1[:7]}`\n")
    prints(14, "два имени в двух файлах — две строки со своими файлами", C, "s14",
           [(c1[:7], "backlog/a.md"), (c2[:7], "backlog/b.md")])
    c3 = side(C, "c3")
    put(C, "backlog/c.md", f"`{c3[:7]}`\n")
    prints(15, "второе новое имя не перепечатывает первое", C, "s14",
           [(c3[:7], "backlog/c.md")], forbid=(c1[:7], c2[:7]))
    silent(15, "повтор после второго события пуст", C, "s14")
    D = repo("d")
    d1 = side(D, "d")
    g(D, "branch", "-q", "-D", "d")
    put(D, "backlog/d.md", f"`{d1[:7]}`\n")
    prints(16, "висячий коммит (ветка удалена, объект жив) печатается", D, "s16",
           [(d1[:7], "backlog/d.md")])
    g(D, "checkout", "-q", "main")
    commit(D, "main ушла")
    silent(17, "после ухода main сказанное молчит", D, "s16")
    prints(18, "другая сессия с тем же деревом имеет свою строку", D, "s18",
           [(d1[:7], "backlog/d.md")])
    if results[-1][2] is None:
        results[-1] = (18, results[-1][1],
                       None if os.path.isfile(os.path.join(STATE, "s18.sha.json"))
                       else "файла s18.sha.json нет")
    # сессии в payload нет — только env; файл состояния заводит эта проба одна
    prints(30, "сессия только из env ZCODE_SESSION_ID — первый обход даёт строку",
           D, None, [(d1[:7], "backlog/d.md")], zcode=True)
    if results[-1][2] is None:
        results[-1] = (30, results[-1][1],
                       None if os.path.isfile(os.path.join(STATE, "t-stand.sha.json"))
                       else "файла t-stand.sha.json нет")
    silent(30, "сессия только из env ZCODE_SESSION_ID — повтор пуст", D, None, zcode=True)

    # --- №19–24: обставловка --------------------------------------------------
    E = repo("e")
    e1 = side(E, "e")
    put(E, "backlog/e.md", f"`{e1[:7]}`\n")
    need = [(e1[:7], "backlog/e.md")]
    prints(19, "без session_id печатает каждый обход — первый", E, None, need)
    prints(19, "без session_id печатает каждый обход — второй", E, None, need)
    NGIT = os.path.join(TMP, "nogit")           # не git, но backlog/ есть
    put(NGIT, "backlog/n.md", "`0a1b2c3`\n")
    silent(20, "не-git пусто", NGIT, "s20")
    NG = repo("nobacklog", backlog=False)
    silent(21, "git без backlog/ пусто", NG, "s21")
    NM = repo("nomain", branch="master")
    nm = commit(NM, "master")
    put(NM, "backlog/m.md", f"`{nm[:7]}`\n")
    silent(22, "репозиторий без ветки main пусто", NM, "s22")
    os.makedirs(os.path.join(E, "sub", "deep"))
    prints(23, "cwd в подкаталоге читается как от корня", os.path.join(E, "sub", "deep"),
           "s23", need)
    silent(24, "пустой stdin пусто", E, "s24", raw="")
    silent(24, "не-JSON stdin пусто", E, "s24", raw="{")
    prints(32, "без cwd в payload корень — каталог процесса", E, "s32", need,
           raw=json.dumps({"session_id": "s32"}))

    # --- №25–28: рабочее дерево ----------------------------------------------
    F = repo("f")
    f1 = side(F, "f")
    put(F, "backlog/a.md", "заметка\n")
    silent(25, "цитаты ещё нет", F, "s25")
    put(F, "backlog/a.md", f"заметка `{f1[:7]}`\n")
    prints(25, "незафиксированная цитата печатается при появлении", F, "s25",
           [(f1[:7], "backlog/a.md")])
    f2 = side(F, "f2")
    put(F, "backlog/sub/new.md", f"`{f2[:7]}`\n")
    # сессия новая: первый её обход честно называет и уже виденное другой
    prints(26, "неотслеженный файл в backlog/sub читается", F, "s26",
           [(f1[:7], "backlog/a.md"), (f2[:7], "backlog/sub/new.md")])
    W = repo("w")
    wm = g(W, "rev-parse", "HEAD")
    ws = side(W, "ws")
    WT = os.path.join(TMP, "wt")
    g(W, "worktree", "add", "-q", "-b", "wt", WT, "ws")
    put(WT, "backlog/wt.md", f"main `{wm[:7]}`; ветка `{ws[:7]}`\n")
    prints(27, "ворктри на боковой ветке: имя ветки печатается, из main молчит",
           WT, "s27", [(ws[:7], "backlog/wt.md")], forbid=(wm[:7],))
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
    put(T, "backlog/tag.md", f"`{tag[:7]}`\n")
    prints(29, "имя аннотированного тега размалывается до коммита", T, "s29",
           [(tag[:7], "backlog/tag.md")])

    # --- №33: первый файл по порядку обхода ----------------------------------
    # Один и тот же токен в двух файлах и в двух каталогах: назван первый по
    # СОРТИРОВАННОМУ порядку обхода. Совпади порядок файловой системы с
    # сортировкой — «обход без сортировки» был бы неотличим; имена подбираются
    # по факту, не вышло — строка красная и говорит об этом.
    U = repo("u")
    u1 = side(U, "u1")
    u2 = side(U, "u2")
    fa, fx = unsorted_pair(U, ["0.md", "1.md", "2.md", "3.md", "4.md", "5.md"],
                           f"`{u1[:7]}`\n")
    da, dx = unsorted_pair(U, ["d0", "d1", "d2", "d3", "d4", "d5"],
                           f"`{u2[:7]}`\n", sub="x.md")
    name33 = "один токен в двух файлах — назван первый по порядку обхода"
    if fa and da:
        prints(33, name33, U, "s33",
               sorted([(u1[:7], f"backlog/{fa}"), (u2[:7], f"backlog/{da}/x.md")],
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
    put(G, "backlog/g.md", f"`{gs[:7]}`\n")
    put(G, "main", "не ветка\n")
    prints(34, "файл main в корне не глушит хука", G, "s34", [(gs[:7], "backlog/g.md")])
    os.unlink(os.path.join(G, "main"))
    os.makedirs(os.path.join(G, "main"))
    prints(34, "каталог main в корне не глушит хука", G, "s34d", [(gs[:7], "backlog/g.md")])
finally:
    after = live_count()          # до уборки: LIVE лежит в TMP
    shutil.rmtree(TMP, ignore_errors=True)
    results.append((28, "хук зовётся с HOME во временном каталоге — *.sha.json под ним нет",
                    None if after == BEFORE else f"было {BEFORE}, стало {after}"))

results.sort(key=lambda r: r[0])
bad = [r for r in results if r[2]]
for n, name, e in results:
    print(f"  ✅ №{n} {name}" if e is None else f"  ❌ №{n} {name} — {e[:100]}")
print(f"итог: ✅ {len(results) - len(bad)} ❌ {len(bad)}")
sys.exit(0 if not bad else 1)
