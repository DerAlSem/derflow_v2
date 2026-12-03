#!/usr/bin/env python3
"""Проба stale-root.py на фиктивных репозиториях (DF-65, 03.12.2026).

    python3 core/scripts/check-stale-root.py                  # хук того же чекаута
    STALE_ROOT=/путь/к/копии python3 core/scripts/check-stale-root.py

Бегунка тестов в репо нет — канон check-hook-emit.py: прогон руками после
правки хука. Здесь проверяется текст сторожа о грязи корня; проводку (JSON
для ZCode) проверяет check-hook-emit.py, потому хук зовётся в одном контракте.

Без upstream (репозиторий без remote — derharness, 02.12.2026) rev-list
@{u}...HEAD падал, счёт становился «?», и чистое дерево получало 🔴
«основной чекаут грязный». Теперь без upstream хук молчит, а настоящая
грязь без upstream по-прежнему называется. С upstream счёт и строка прежние.

Фикстуры — во временном каталоге: репозиторий без remote и клон от bare
со вторым клоном, который двигает origin/main.
"""
import json, os, shutil, subprocess, sys, tempfile, time

SC = os.path.dirname(os.path.realpath(__file__))
HOOK = os.environ.get("STALE_ROOT") or os.path.join(SC, "stale-root.py")
PY = sys.executable
ID = ["-c", "user.name=t", "-c", "user.email=t@t"]   # фикстура коммитит без личности владельца
RED = "🔴 основной чекаут"
TAIL = (". Корень этого репо не объявлен только для чтения: проверь, не правит ли его "
        "параллельная сессия, прежде чем счесть грязь чужой.")
TAIL_RO = ". Корень только для чтения: разобрать или сказать владельцу; свою работу — в ворктри."
ok = True


def mark(name, good, out):
    global ok
    if not good:
        ok = False
    print(f"  {'ок' if good else 'ПРОВАЛ':6} {name}")
    if not good:
        print(f"        вышел: {out!r}")


def hook(repo):
    """Хук на репозитории: plain-контракт, ровно то, что ушло бы в контекст."""
    env = dict(os.environ)
    env.pop("ZCODE_SESSION_ID", None)
    p = subprocess.run([PY, HOOK], input=json.dumps({"cwd": repo}),
                       capture_output=True, text=True, env=env, cwd=repo, timeout=60)
    return p.stdout.strip()


def g(repo, *args):
    subprocess.run(["git", "-C", repo, *ID, *args], check=True,
                   capture_output=True, text=True)


def commit(repo, name):
    """Коммит с новым файлом — дерево после него чистое."""
    open(os.path.join(repo, name), "w", encoding="utf-8").write("файл фикстуры\n")
    g(repo, "add", name)
    g(repo, "commit", "-q", "-m", name)


def red(name, dirt):
    return f"{RED} {name} грязный — {dirt}{TAIL}"


tmp = tempfile.mkdtemp(prefix="chk-stale-")


def g0(*args):
    """git вне репозитория: init и clone — в каталоге проб."""
    subprocess.run(["git", *ID, *args], check=True, capture_output=True,
                   text=True, cwd=tmp)


try:
    # --- без remote: чистое дерево молчит, настоящая грязь называется ----------
    N = os.path.join(tmp, "noremote")
    g0("init", "-q", "-b", "main", N)
    commit(N, "a.txt")
    out = hook(N)
    mark("без remote, чистое дерево — молчит", out == "", out)

    open(os.path.join(N, "a.txt"), "w", encoding="utf-8").write("правка\n")
    out = hook(N)
    mark("без remote, правка — 🔴 только про правку",
         out == red("noremote", "правок 1"), out)

    # --- DF-62: «только для чтения» — только у репо с маркером ------------------
    os.makedirs(os.path.join(N, ".claude"))
    open(os.path.join(N, ".claude", "readonly-root"), "w").write("")
    out = hook(N)
    mark("маркер readonly-root — хвост «только для чтения»",
         out.endswith(TAIL_RO) and "не объявлен" not in out, out)
    shutil.rmtree(os.path.join(N, ".claude"))

    # --- DF-68: замок у закрытой задачи (закрыли мимо bl-done.sh) ---------------
    O = os.path.join(tmp, "orphan")
    g0("init", "-q", "-b", "main", O)
    os.makedirs(os.path.join(O, "backlog", "tasks"))
    for tid, st in (("DF-7", "Done"), ("DF-8", "In Progress")):
        open(os.path.join(O, "backlog", "tasks", f"{tid.lower()} - задача.md"), "w",
             encoding="utf-8").write(f"---\nid: {tid}\ntitle: x\nstatus: {st}\n---\n")
    g(O, "add", "backlog")
    g(O, "commit", "-q", "-m", "tasks")
    for tid in ("DF-7", "DF-8"):
        os.makedirs(os.path.join(O, ".git", "bl-locks", tid))
        open(os.path.join(O, ".git", "bl-locks", tid, "owner"), "w").write(
            f"who: main\nbranch: main\nsince: {int(time.time())}\n")
    out = hook(O)
    mark("замок у Done-задачи — строка «осиротевшие», живой замок молчит",
         out == red("orphan", "осиротевшие замки (задача Done): DF-7 — bl-lock.sh sweep"), out)
    shutil.rmtree(os.path.join(O, ".git", "bl-locks", "DF-7"))
    out = hook(O)
    mark("после снятия замка Done-задачи — молчит", out == "", out)

    # --- с upstream: счёт и строка прежние ------------------------------------
    R = os.path.join(tmp, "remote.git")
    g0("init", "-q", "-b", "main", "--bare", R)
    seed = os.path.join(tmp, "seed")
    g0("init", "-q", "-b", "main", seed)
    commit(seed, "a.txt")
    g(seed, "push", "-q", R, "main")
    c1 = os.path.join(tmp, "c1")   # корень под опытами
    c2 = os.path.join(tmp, "c2")   # двигает origin/main
    g0("clone", "-q", R, c1)
    g0("clone", "-q", R, c2)
    on = "на ветке main: "
    out = hook(c1)
    mark("с upstream, отставания нет — молчит", out == "", out)

    commit(c1, "b.txt")
    out = hook(c1)
    mark("с upstream, непушенный коммит — непушенных 1, отстаёт на 0",
         out == red("c1", on + "непушенных 1, отстаёт на 0"), out)

    commit(c2, "c.txt")
    g(c2, "push", "-q", "origin", "main")
    g(c1, "fetch", "-q")
    out = hook(c1)
    mark("с upstream, свой и чужой коммиты — непушенных 1, отстаёт на 1",
         out == red("c1", on + "непушенных 1, отстаёт на 1"), out)

    g(c1, "reset", "-q", "--hard", "origin/main")
    commit(c2, "d.txt")
    g(c2, "push", "-q", "origin", "main")
    g(c1, "fetch", "-q")
    out = hook(c1)
    mark("с upstream, только отставание — непушенных 0, отстаёт на 1",
         out == red("c1", on + "непушенных 0, отстаёт на 1"), out)

    # --- живой remote, ветка без upstream: та же немота ------------------------
    g(c1, "checkout", "-q", "-b", "feature")
    out = hook(c1)
    mark("ветка без upstream при живом remote, чистое дерево — молчит", out == "", out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("\nИТОГ:", "всё зелено" if ok else "ЕСТЬ ПРОВАЛЫ")
sys.exit(0 if ok else 1)
