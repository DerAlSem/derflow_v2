#!/usr/bin/env python3
"""Проба dispatch-nudge.py на фиктивном репозитории (DF-72, 10.12.2026).

    python3 core/scripts/check-dispatch-nudge.py                  # хук того же чекаута
    HOOK=/путь/к/копии python3 core/scripts/check-dispatch-nudge.py

Бегунка тестов в репо нет — канон check-hook-emit.py: прогон руками после
правки хука. Укус: HOOK=/bin/true обязан выйти ненулевым.

HOME, репозиторий и PATH — во временном каталоге: в PATH только git и (если
не сказано иное) фальшивый dispatch. У каждой пробы своя сессия, кроме проб
защёлки «раз за сессию». DERFLOW_HOST и GIT_* сессии, где идёт прогон, до
хука не доезжают: в GLM-сессии хук молчит по контракту, стенд — нет.
"""
import json, os, shutil, subprocess, sys, tempfile

SC = os.path.dirname(os.path.realpath(__file__))
HOOK = os.environ.get("HOOK") or os.path.join(os.path.dirname(SC), "hooks", "dispatch-nudge.py")
PY = sys.executable
ok = True


def mark(name, good, out=""):
    global ok
    if not good:
        ok = False
    print(f"  {'ок' if good else 'ПРОВАЛ':6} {name}")
    if not good:
        print(f"        вышел: {out!r}")


tmp = tempfile.mkdtemp(prefix="chk-dispatch-")
HOME = os.path.join(tmp, "home")
REPO = os.path.join(tmp, "repo")
OUT = os.path.join(tmp, "outside")       # вне git-репозитория
WITH = os.path.join(tmp, "with")         # PATH: git + фальшивый dispatch
WITHOUT = os.path.join(tmp, "without")   # PATH: только git
NOGIT = os.path.join(tmp, "nogit")       # PATH: только фальшивый dispatch
MARKS = os.path.join(HOME, ".claude", "tmp", "dispatch-nudge")
GIT = shutil.which("git")
ENV = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "DERFLOW_"))}
ENV.update(HOME=HOME, PATH=WITH + ":/usr/bin:/bin")
n = 0


def hook(tool, ti, cwd=REPO, sid=None, env=None, agent_id=None, raw=None):
    """(stdout, stderr, код) одного вызова хука; sid=None — свежая сессия."""
    global n
    n += 1
    ev = {"hook_event_name": "PreToolUse", "session_id": sid or f"s{n}", "cwd": cwd,
          "tool_name": tool, "tool_input": ti}
    if agent_id:
        ev["agent_id"] = agent_id
    p = subprocess.run([PY, HOOK], input=raw if raw is not None else json.dumps(ev),
                       capture_output=True, text=True, env={**ENV, **(env or {})},
                       cwd=cwd, timeout=30)
    return p.stdout.strip(), p.stderr.strip(), p.returncode


def silent(name, tool, ti, **kw):
    out, err, rc = hook(tool, ti, **kw)
    mark(name, rc == 0 and not out and not err, f"код {rc}, {out[:160]} {err[:160]}")


def nudges(name, tool, ti, **kw):
    out, err, rc = hook(tool, ti, **kw)
    try:
        h = json.loads(out)["hookSpecificOutput"]
        text = h["additionalContext"]
        shape = list(h) == ["hookEventName", "additionalContext"] and \
            h["hookEventName"] == "PreToolUse" and isinstance(text, str)
    except (ValueError, KeyError, TypeError):
        text, shape = "", False
    good = shape and rc == 0 and not err and "реализац" in text and "разведк" in text \
        and text.count("\n") < 4
    mark(name, good, f"код {rc}, {out[:200]} {err[:200]}")
    return text


os.makedirs(os.path.join(REPO, "sub"))
os.makedirs(OUT)
subprocess.run(["git", "init", "-q", REPO], check=True)
for d in (WITH, WITHOUT, NOGIT):
    os.makedirs(d)
    if d != NOGIT:
        os.symlink(GIT, os.path.join(d, "git"))
open(os.path.join(WITH, "dispatch"), "w").write("#!/bin/sh\nexit 0\n")
os.chmod(os.path.join(WITH, "dispatch"), 0o755)
os.symlink(os.path.join(WITH, "dispatch"), os.path.join(NOGIT, "dispatch"))
homefile = os.path.join(tmp, "home-file")   # HOME файлом: маркер не пишется
open(homefile, "w").close()
scratch = None

try:
    mark("хук исполняемый (в settings.json — без python3)", os.access(HOOK, os.X_OK))

    # --- каждый вид записи из списка — напоминание ---------------------------
    nudges("Edit file_path", "Edit", {"file_path": "a.py"})
    nudges("Write file_path в подкаталоге", "Write", {"file_path": "sub/b.py"})
    nudges("NotebookEdit notebook_path", "NotebookEdit", {"notebook_path": "c.py"})
    for what, c in [
            ("> f", "echo x > d.py"),
            (">> f", "echo x >> e.py"),
            ("tee f", "echo x | tee f.py"),
            ("tee -a f", "echo x | tee -a g.py"),
            ("sed -i", "sed -i '' 's/a/b/' h.py"),
            ("perl -i", "perl -pi -e 's/a/b/' i.py"),
            (".write_text(", "python3 -c \"from pathlib import Path; Path('j.py').write_text('x')\""),
            (".write_bytes(", "python3 -c \"from pathlib import Path; Path('k.py').write_bytes(b'x')\""),
            ("open(…, 'w')", "python3 -c \"open('l.py', 'w').write('x')\""),
            ("open(…, 'a')", "python3 -c \"open('m.py', 'a').write('x')\""),
            ("heredoc > f", "cat > o.py <<'EOF'\nprint(1)\nEOF")]:
        nudges(f"Bash {what}", "Bash", {"command": c})

    # --- относительный путь: от `cd` в начале команды, иначе от cwd -----------
    nudges("cd <репозиторий> в начале команды — цель в репозитории", "Bash",
           {"command": f"cd {REPO} && echo x > n.py"}, cwd=OUT)
    nudges("cd sub в начале команды — цель в подкаталоге", "Bash",
           {"command": "cd sub && echo x > n.py"})
    silent("та же запись без cd из каталога вне git", "Bash", {"command": "echo x > n.py"}, cwd=OUT)
    silent("cd в начале команды ведёт мимо репозитория, cwd события — в нём", "Bash",
           {"command": f"cd {OUT} && echo x > n.py"}, cwd=REPO)

    # --- раз за сессию ---------------------------------------------------------
    S = "s-once"
    nudges("первая правка — напоминание", "Edit", {"file_path": "a.py"}, sid=S)
    mark("после напоминания маркер стоит", os.path.isfile(os.path.join(MARKS, S)))
    silent("повтор — молчит", "Edit", {"file_path": "a.py"}, sid=S)
    silent("повтор другим инструментом — молчит", "Bash", {"command": "echo x > b.py"}, sid=S)
    nudges("другая сессия — своё напоминание", "Edit", {"file_path": "a.py"}, sid=S + "-2")

    # --- запуск dispatch глушит, упоминание — нет ------------------------------
    D = "s-dispatch"
    for c in ("dispatch wt DF-1 hand.md", "~/.local/bin/dispatch wt DF-1 hand.md",
              "cd wt && dispatch . DF-1 hand.md", "(dispatch wt DF-1 h.md &)"):
        silent(f"запуск dispatch: {c}", "Bash", {"command": c}, sid=D)
    mark("после запуска dispatch маркер стоит", os.path.isfile(os.path.join(MARKS, D)))
    silent("после запуска dispatch правка — молчит", "Edit", {"file_path": "a.py"}, sid=D)

    M = "s-mention"
    for c in ("command -v dispatch", "grep dispatch a.py", "cat dispatch.py", "echo dispatch"):
        silent(f"упоминание dispatch: {c}", "Bash", {"command": c}, sid=M)
    mark("упоминание dispatch маркера не ставит", not os.path.exists(os.path.join(MARKS, M)))
    nudges("после command -v dispatch правка — напоминание", "Edit", {"file_path": "a.py"}, sid=M)

    # --- условия молчания --------------------------------------------------------
    for what, p in (("backlog/", "backlog/tasks/x.py"), (".claude/handoff/", ".claude/handoff/x.py"),
                    (".zstate/", ".zstate/x.py"), ("scratchpad/", "scratchpad/x.py")):
        silent(f"путь в {what}", "Write", {"file_path": p})
        silent(f"путь в {what} через Bash", "Bash", {"command": f"echo x > {p}"})
    # репозиторий в /tmp/claude-*: молчит именно правило scratch, а не «вне git»
    scratch = tempfile.mkdtemp(prefix="claude-", dir="/tmp")
    subprocess.run(["git", "init", "-q", scratch], check=True)
    silent("путь в /tmp/claude-*", "Write", {"file_path": "/tmp/claude-x/a.py"})
    silent("git-репозиторий в /tmp/claude-*", "Write", {"file_path": os.path.join(scratch, "x.py")})
    silent("файл вне git-репозитория", "Write", {"file_path": os.path.join(OUT, "x.py")})
    silent("файл вне git-репозитория, путь относительный", "Write", {"file_path": "x.py"}, cwd=OUT)

    CL = os.path.join(REPO, "CLAUDE.md")
    for what, text in (
            ("строкой с начала", "# Проект\n\nисполнитель: нет\n"),
            ("с маркером списка", "- исполнитель: нет (делает сессия)\n"),
            ("с нумерацией и отступом", "  1. исполнитель: нет\n")):
        open(CL, "w", encoding="utf-8").write(text)
        silent(f"CLAUDE.md «исполнитель: нет» {what}", "Edit", {"file_path": "a.py"})
        silent(f"CLAUDE.md «исполнитель: нет» {what}, Bash", "Bash", {"command": "echo x > b.py"})
    for what, text in (
            ("цитатой", "> исполнитель: нет\n"),
            ("внутри строки", "Проект пишет «исполнитель: нет» — делай сам.\n"),
            ("другим текстом", "исполнитель: GLM через dispatch\n")):
        open(CL, "w", encoding="utf-8").write(text)
        nudges(f"CLAUDE.md «исполнитель: нет» {what} — не отключает", "Edit", {"file_path": "a.py"})
    open(os.path.join(REPO, "sub", "CLAUDE.md"), "w", encoding="utf-8").write("исполнитель: нет\n")
    nudges("CLAUDE.md не в корне репозитория — не отключает", "Edit", {"file_path": "sub/c.py"})
    os.unlink(CL)
    os.unlink(os.path.join(REPO, "sub", "CLAUDE.md"))
    nudges("без CLAUDE.md в корне — напоминание", "Edit", {"file_path": "a.py"})

    silent("dispatch не найден в PATH", "Edit", {"file_path": "a.py"},
           env={"PATH": WITHOUT + ":/usr/bin:/bin"})
    silent("dispatch не найден в PATH, Bash-запись", "Bash", {"command": "echo x > b.py"},
           env={"PATH": WITHOUT + ":/usr/bin:/bin"})
    nudges("с dispatch в PATH та же правка — напоминание", "Edit", {"file_path": "a.py"})
    silent("субагент (agent_id)", "Edit", {"file_path": "a.py"}, agent_id="a1")
    silent("субагент (agent_id), Bash-запись", "Bash", {"command": "echo x > b.py"}, agent_id="a1")
    silent("DERFLOW_HOST=glm", "Edit", {"file_path": "a.py"}, env={"DERFLOW_HOST": "glm"})
    silent("DERFLOW_HOST=glm, Bash-запись", "Bash", {"command": "echo x > b.py"},
           env={"DERFLOW_HOST": "glm"})

    # --- чтения и не-исходники молчат -----------------------------------------
    for c in ("cat a.py", "grep -n x a.py", "cat a.py 2>/dev/null", "python3 a.py > out.txt",
              "cat a.py | tee out.txt", "sed -n '1,5p' a.py", "sed 's/a/b/i' a.py",
              "python3 -c \"print(open('a.py').read())\"", "echo x > /tmp/claude-x/a.py",
              "ls sub/b.py", "git commit -m 'правка a.py'", "git commit -m 'sed -i'"):
        silent(f"чтение: {c}", "Bash", {"command": c})
    for p in ("README.md", "x.json", "x.yaml", "x.toml", "notes.txt", "a.py.bak"):
        silent(f"не исходник: Write {p}", "Write", {"file_path": p})
    silent("не исходник: NotebookEdit по .ipynb", "NotebookEdit", {"notebook_path": "n.ipynb"})
    silent("чужой инструмент", "Read", {"file_path": "a.py"})
    for i, c in enumerate(("cat > h.md <<'E'\ndispatch . DF-1 h.md\nE", 'echo "(dispatch)"',
                           "git commit -m 'x\ndispatch берёт замок'")):
        sid = f"mention-{os.getpid()}-{i}"
        silent(f"упоминание: {c!r}", "Bash", {"command": c}, sid=sid)
        nudges(f"после упоминания {c!r} правка напоминает", "Edit", {"file_path": "a.py"}, sid=sid)
    sid = f"heredoc-then-{os.getpid()}"
    silent("запуск после heredoc", "Bash", {"command": "cat > h.md <<E\nx\nE\ndispatch . DF-1 h.md"}, sid=sid)
    silent("после него правка молчит", "Edit", {"file_path": "a.py"}, sid=sid)
    for c in ('echo "x -> a.py"', "grep -rn '=> a.py' .", "python3 -c \"print(open('a.py').read(), 'x')\""):
        silent(f"не запись: {c}", "Bash", {"command": c})
    for c in ("sed -e 's/a/b/' -i a.py", "sed 's|a|b|' -i a.py", "python3 -c \"open('a.py','wb')\"",
              "python3 -c \"open('a.py','w+')\"", "python3 - <<E\nopen('a.py',\n 'w')\nE"):
        nudges(f"запись: {c!r}", "Bash", {"command": c})
    for c in ('cat > "q.py" <<EOF', "echo x >> 'q.py'", 'echo x | tee "q.py"',
              f"cd {REPO}; echo x > q.py", f"cd {REPO}&& echo x > q.py"):
        nudges(f"запись: {c}", "Bash", {"command": c})
    silent("нераскрытая переменная в цели", "Bash", {"command": "echo x > $NOPE_DF72/t.py"})
    for i, c in enumerate(("FOO=1 dispatch . DF-1 h.md", "nohup dispatch . DF-1 h.md",
                           "timeout 600 dispatch . DF-1 h.md")):
        sid = f"wrap-{os.getpid()}-{i}"
        silent(f"запуск: {c}", "Bash", {"command": c}, sid=sid)
        silent(f"после «{c}» правка молчит", "Edit", {"file_path": "a.py"}, sid=sid)

    # --- мусорный вход и своя ошибка — молча, код 0 --------------------------
    for what, raw in (("не JSON", "мусор"), ("пустой stdin", ""), ("JSON-массив", "[]")):
        out, err, rc = hook("Edit", {"file_path": "a.py"}, raw=raw)
        mark(f"{what} — молча, код 0", rc == 0 and not out and not err,
             f"код {rc}, {out[:160]} {err[:160]}")
    for what, ev in (
            ("без session_id", {"cwd": REPO, "tool_name": "Edit", "tool_input": {"file_path": "a.py"}}),
            ("session_id с путём", {"session_id": "../../x", "cwd": REPO, "tool_name": "Edit",
                                    "tool_input": {"file_path": "a.py"}}),
            ("tool_input не словарь", {"session_id": "s-bad", "cwd": REPO, "tool_name": "Bash",
                                       "tool_input": "echo x > a.py"}),
            ("другое событие", {"session_id": "s-bad", "cwd": REPO, "hook_event_name": "PostToolUse",
                                "tool_name": "Edit", "tool_input": {"file_path": "a.py"}})):
        out, err, rc = hook(None, None, raw=json.dumps(ev))
        mark(f"{what} — молча, код 0", rc == 0 and not out and not err,
             f"код {rc}, {out[:160]} {err[:160]}")
    nudges("HOME не пишется — напоминание всё равно вышло", "Edit", {"file_path": "a.py"},
           env={"HOME": homefile})
    # фальшивый dispatch хук не запускает — только ищет: /bin/sh в PATH не нужен
    silent("git недоступен — молча, код 0", "Edit", {"file_path": "a.py"}, env={"PATH": NOGIT})
finally:
    shutil.rmtree(tmp, ignore_errors=True)
    if scratch:
        shutil.rmtree(scratch, ignore_errors=True)

print("\nИТОГ:", "всё зелено" if ok else "ЕСТЬ ПРОВАЛЫ")
sys.exit(0 if ok else 1)
