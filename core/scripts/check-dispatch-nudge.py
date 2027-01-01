#!/usr/bin/env python3
"""Проба dispatch-nudge.py на фиктивном репозитории (DF-72, 10.12.2026; отказ — DF-89, 01.01.2027;
launch и «сам: разрешаю» — DF-91, 01.01.2027).

    python3 core/scripts/check-dispatch-nudge.py                  # хук того же чекаута
    HOOK=/путь/к/копии python3 core/scripts/check-dispatch-nudge.py

Бегунка тестов в репо нет — канон check-hook-emit.py: прогон руками после
правки хука. Укус: HOOK=/bin/true обязан выйти ненулевым.

HOME, репозиторий, PATH и HARNESS_HOME (журнал харнесса) — во временном каталоге:
в PATH только git и (если не сказано иное) фальшивый dispatch. У каждой пробы своя
сессия, кроме проб повтора, launch и строк «сам: …»; транскрипт и журнал — свой
файл на пробу, где он нужен. GIT_* сессии, где идёт прогон, до хука не доезжают.
"""
import json, os, shutil, subprocess, sys, tempfile, threading, time

SC = os.path.dirname(os.path.realpath(__file__))
HOOK = os.environ.get("HOOK") or os.path.join(os.path.dirname(SC), "hooks", "dispatch-nudge.py")
PY = sys.executable
SELF = ["сам: полоса A", "сам: Dx", "сам: F", "сам: исполнитель: нет"]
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
JOURNAL = os.path.join(tmp, "harness", "journal.jsonl")   # HARNESS_HOME хука
GIT = shutil.which("git")
ENV = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "DERFLOW_"))}
ENV.update(HOME=HOME, PATH=WITH + ":/usr/bin:/bin", HARNESS_HOME=os.path.dirname(JOURNAL))
n = 0


def hook(tool, ti, cwd=REPO, sid=None, env=None, agent_id=None, raw=None, tp=None):
    """(stdout, stderr, код) одного вызова хука; sid=None — свежая сессия, tp — transcript_path."""
    global n
    n += 1
    ev = {"hook_event_name": "PreToolUse", "session_id": sid or f"s{n}", "cwd": cwd,
          "tool_name": tool, "tool_input": ti}
    if tp:
        ev["transcript_path"] = tp
    if agent_id:
        ev["agent_id"] = agent_id
    p = subprocess.run([PY, HOOK], input=raw if raw is not None else json.dumps(ev),
                       capture_output=True, text=True, env={**ENV, **(env or {})},
                       cwd=cwd, timeout=30)
    return p.stdout.strip(), p.stderr.strip(), p.returncode


def silent(name, tool, ti, **kw):
    out, err, rc = hook(tool, ti, **kw)
    mark(name, rc == 0 and not out and not err, f"код {rc}, {out[:160]} {err[:160]}")


def denies(name, tool, ti, **kw):
    """Отказ: форма deny, код 0; причина ≤ 7 строк и называет dispatch, четыре «сам: …»,
    `сам: разрешаю`, вопрос владельцу, launch и грязный каталог; маркера нет."""
    out, err, rc = hook(tool, ti, **kw)
    try:
        h = json.loads(out)["hookSpecificOutput"]
        text = h["permissionDecisionReason"]
        shape = list(h) == ["hookEventName", "permissionDecision", "permissionDecisionReason"] and \
            h["hookEventName"] == "PreToolUse" and h["permissionDecision"] == "deny" and isinstance(text, str)
    except (ValueError, KeyError, TypeError):
        text, shape = "", False
    good = shape and rc == 0 and not err and "dispatch <ворктри> <задача> <хендофф.md>" in text \
        and "только чтение" in text and all(s in text for s in SELF) and "`сам: разрешаю`" in text \
        and "# сам: " in text and "спроси владельца" in text and "launch" in text and "грязн" in text.lower() \
        and text.count("\n") < 7 and not os.path.exists(os.path.join(MARKS, kw.get("sid") or f"s{n}"))
    mark(name, good, f"код {rc}, {out[:200]} {err[:200]}")
    return text


TR = os.path.join(tmp, "transcripts")
os.makedirs(TR)
tn = 0


def tr(*recs, esc=False):
    """Файл транскрипта из записей: словарь — строка json (esc — кириллица как \\uXXXX), строка — как есть."""
    global tn
    tn += 1
    p = os.path.join(TR, f"t{tn}.jsonl")
    with open(p, "w", encoding="utf-8") as f:
        for r in recs:
            f.write((r if isinstance(r, str) else json.dumps(r, ensure_ascii=esc)) + "\n")
    return p


def A(*blocks, **extra):
    return {"type": "assistant", "message": {"role": "assistant", "content": list(blocks)}, **extra}


def U(*blocks, **extra):
    return {"type": "user", "message": {"role": "user", "content": list(blocks)}, **extra}


def journal(*recs):
    """Файл журнала харнесса из записей: словарь — строка json, строка — как есть."""
    os.makedirs(os.path.dirname(JOURNAL), exist_ok=True)
    with open(JOURNAL, "w", encoding="utf-8") as f:
        for r in recs:
            f.write((r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)) + "\n")


def T(text):
    return {"type": "text", "text": text}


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

    # --- каждый вид записи из списка — отказ ---------------------------
    denies("Edit file_path", "Edit", {"file_path": "a.py"})
    mark("отказ называет файл", "sub/b.py" in denies("Write file_path в подкаталоге", "Write", {"file_path": "sub/b.py"}))
    denies("NotebookEdit notebook_path", "NotebookEdit", {"notebook_path": "c.py"})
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
        denies(f"Bash {what}", "Bash", {"command": c})

    # --- относительный путь: от `cd` в начале команды, иначе от cwd -----------
    denies("cd <репозиторий> в начале команды — цель в репозитории", "Bash",
           {"command": f"cd {REPO} && echo x > n.py"}, cwd=OUT)
    denies("cd sub в начале команды — цель в подкаталоге", "Bash",
           {"command": "cd sub && echo x > n.py"})
    silent("та же запись без cd из каталога вне git", "Bash", {"command": "echo x > n.py"}, cwd=OUT)
    silent("cd в начале команды ведёт мимо репозитория, cwd события — в нём", "Bash",
           {"command": f"cd {OUT} && echo x > n.py"}, cwd=REPO)

    # --- отказ повторяется, пока нет строки «сам: …» -------------------------
    S = "s-once"
    denies("первая правка — отказ", "Edit", {"file_path": "a.py"}, sid=S)
    mark("после отказа маркера нет", not os.path.exists(os.path.join(MARKS, S)))
    denies("повтор — снова отказ", "Edit", {"file_path": "a.py"}, sid=S)
    denies("повтор другим инструментом — снова отказ", "Bash", {"command": "echo x > b.py"}, sid=S)
    silent("строка «сам: …» появилась — правка молчит", "Edit", {"file_path": "a.py"}, sid=S,
           tp=tr(A(T("Канон читал, причину ищу здесь.\nсам: Dx"))))
    mark("найденная строка ставит маркер", os.path.isfile(os.path.join(MARKS, S)))
    silent("дальше — молчит и без транскрипта", "Edit", {"file_path": "a.py"}, sid=S)
    denies("другая сессия — свой отказ", "Edit", {"file_path": "a.py"}, sid=S + "-2")

    # --- каждая из четырёх строк «сам: …» снимает блок -------------------------
    for i, (what, line) in enumerate([
            ("полоса A", "сам: полоса A — переименование"), ("Dx", "сам: Dx: ищу причину"),
            ("F", "сам: F"), ("исполнитель: нет", "сам: исполнитель: нет в CLAUDE.md"),
            ("отступ", "    сам: Dx"), ("регистр «сам»", "Сам: F"), ("САМ", "САМ: исполнитель: нет"),
            ("после другого текста", "Канон читал.\n\nсам: полоса A")]):
        sid = f"self-{os.getpid()}-{i}"
        silent(f"строка «сам: …»: {what} — правка молчит", "Edit", {"file_path": "a.py"}, sid=sid,
               tp=tr(A(T(line))))
        mark(f"строка «сам: …»: {what} — маркер стоит", os.path.isfile(os.path.join(MARKS, sid)))
    silent("строка «сам: …» с экранированной кириллицей — правка молчит", "Edit", {"file_path": "a.py"},
           tp=tr(A(T("Сам: Dx")), esc=True))
    for what, r in (
            ("в thinking", A({"type": "thinking", "thinking": "сам: Dx"})),
            ("в tool_use", A({"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "echo сам: Dx"}})),
            ("в сообщении пользователя", U(T("сам: Dx"))),
            ("в tool_result", U({"type": "tool_result", "tool_use_id": "t1", "content": "сам: Dx"})),
            ("в записи субагента", A(T("сам: Dx"), isSidechain=True)),
            ("в середине фразы", A(T("Причина — сам: Dx"))),
            ("после маркера списка", A(T("- сам: Dx"))),
            ("в цитате", A(T("> сам: Dx"))),
            ("с иной полосой", A(T("сам: полоса B"))),
            ("с иной причиной", A(T("сам: понимание уже в контексте"))),
            ("в записи другого типа", {"type": "api-request-blob", "message": {"content": [T("сам: Dx")]}})):
        denies(f"строка «сам: …» {what} — не снимает", "Edit", {"file_path": "a.py"}, tp=tr(r))
    late = tr()
    t = threading.Timer(0.4, lambda: open(late, "a", encoding="utf-8").write(
        json.dumps(A(T("сам: Dx")), ensure_ascii=False) + "\n"))
    t.start()
    silent("строка «сам: …» дописана после вызова хука — дожидается", "Edit", {"file_path": "a.py"}, tp=late)
    t.join()
    for what, kw in (("нет", {}), ("файла нет", {"tp": os.path.join(TR, "nope.jsonl")}), ("не читается", {"tp": TR})):
        denies(f"transcript_path {what} — отказ", "Edit", {"file_path": "a.py"}, **kw)
    silent("мусорная строка перед «сам: …» не мешает", "Edit", {"file_path": "a.py"},
           tp=tr("{недописано", A(T("сам: F"))))
    # таймаут хука в settings.json — 5 с; строка-наполнитель ~17 КБ, 2000 строк ≈ 33 МБ
    filler = json.dumps(U({"type": "tool_result", "tool_use_id": "t", "content": "Привет, мир. " * 300})) + "\n"
    big = os.path.join(TR, "big.jsonl")
    with open(big, "w", encoding="utf-8") as f:
        f.write(filler * 2000)
    t0 = time.monotonic()
    out, err, rc = hook("Edit", {"file_path": "a.py"}, tp=big)
    mark(f"транскрипт {os.path.getsize(big) // 2**20} МБ без «сам: …» — отказ быстрее 5 с",
         rc == 0 and not err and '"deny"' in out and time.monotonic() - t0 < 5, f"код {rc}, {out[:160]} {err[:160]}")
    t0 = time.monotonic()
    with open(big, "a", encoding="utf-8") as f:
        f.write(json.dumps(A(T("сам: F")), ensure_ascii=False) + "\n")
    silent("та же строка в конце большого транскрипта — молчит", "Edit", {"file_path": "a.py"}, tp=big)
    mark("большой транскрипт прочитан быстрее 5 с", time.monotonic() - t0 < 5)

    # --- заявление в самом вызове: транскрипт не нужен (DF-92) ------------------
    for i, c in enumerate(("# сам: полоса A\necho x > a.py", "cd sub\n  # Сам: Dx — причина\necho x > a.py",
                           "python3 - <<E\n# сам: F\nopen('a.py', 'w')\nE", "# сам: исполнитель: нет")):
        sid = f"call-{os.getpid()}-{i}"
        silent(f"заявление в команде: {c!r}", "Bash", {"command": c}, sid=sid)
        silent(f"после {c!r} Edit молчит", "Edit", {"file_path": "a.py"}, sid=sid)
    for what, c in (("в echo", "echo 'сам: Dx' > a.py"), ("иная полоса", "# сам: полоса B\necho x > a.py"),
                    ("хвостом строки", "echo x > a.py  # сам: Dx"),
                    ("в heredoc-данных", "cat > a.py <<E\n# сам: Dx\nE"),
                    ("«разрешаю» комментарием", "# сам: разрешаю\necho x > a.py")):
        denies(f"заявление {what} — не снимает", "Bash", {"command": c})

    # --- ответ владельца «сам: разрешаю» снимает блок; тот же текст от модели и из tool_result — нет ---
    V = "сам: разрешаю"
    ASK = {"type": "tool_result", "tool_use_id": "t1", "content": "Ответ: делать самому"}
    for i, (what, r) in enumerate([
            ("текст строкой", {"type": "user", "message": {"role": "user", "content": V}}),
            ("набранный человеком", U(T(V), origin={"kind": "human"})),
            ("блок text", U(T(V))),
            ("с новой строки после текста", {"type": "user", "message": {"role": "user", "content": f"Хватит.\n{V}"}}),
            ("с отступом", U(T("    сам: разрешаю"))),
            ("регистр «сам»", U(T("Сам: разрешаю"))),
            ("САМ, с пояснением", U(T("САМ: разрешаю, делай сам"))),
            ("ответ на вопрос — где угодно в значении", U(ASK, toolUseResult={"answers": {"Кто делает?": f"самому ({V})"}})),
            ("ответ на вопрос — с начала значения", U(ASK, toolUseResult={"answers": {"Кто делает?": V}}))]):
        sid = f"allow-{os.getpid()}-{i}"
        silent(f"«{V}» от владельца: {what} — правка молчит", "Edit", {"file_path": "a.py"}, sid=sid, tp=tr(r))
        mark(f"«{V}» от владельца: {what} — маркер стоит", os.path.isfile(os.path.join(MARKS, sid)))
    silent("«сам: разрешаю» с экранированной кириллицей — молчит", "Edit", {"file_path": "a.py"},
           tp=tr({"type": "user", "message": {"role": "user", "content": "Сам: разрешаю"}}, esc=True))
    for what, r in (
            ("в тексте ассистента", A(T(V))),
            ("в thinking", A({"type": "thinking", "thinking": V})),
            ("в tool_use", A({"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": f"echo {V}"}})),
            ("в tool_result", U({"type": "tool_result", "tool_use_id": "t1", "content": V})),
            ("в text-блоке внутри tool_result", U({"type": "tool_result", "tool_use_id": "t1", "content": [T(V)]})),
            ("в tool_result при ответе без него", U({"type": "tool_result", "tool_use_id": "t1", "content": V},
                                                     toolUseResult={"answers": {"Кто делает?": "GLM"}})),
            ("в вопросе — ключ answers", U(ASK, toolUseResult={"answers": {f"Вариант «{V}»?": "нет"}})),
            ("в toolUseResult вне answers", U(ASK, toolUseResult={"answers": {"Кто делает?": "GLM"}, "note": V})),
            ("в записи субагента", U(T(V), isSidechain=True)),
            ("в уведомлении фоновой задачи", {"type": "user", "message": {"role": "user", "content": V},
                                              "origin": {"kind": "task-notification"}}),
            ("в isMeta-записи", U(T(V), isMeta=True)),
            ("в isCompactSummary-записи", {"type": "user", "message": {"role": "user", "content": V},
                                           "isCompactSummary": True}),
            ("в середине фразы", {"type": "user", "message": {"role": "user", "content": f"Вариант «{V}» не годится"}}),
            ("после маркера списка", U(T(f"- {V}"))),
            ("в цитате", U(T(f"> {V}"))),
            ("с «разрешаю» в ином регистре", U(T("сам: Разрешаю"))),
            ("в записи другого типа", {"type": "api-request-blob", "message": {"role": "user", "content": V}})):
        denies(f"«{V}» {what} — не снимает", "Edit", {"file_path": "a.py"}, tp=tr(r))

    # --- heredoc: данные — не запись; код интерпретатора и цель редиректа — запись ---
    H = "s-heredoc"
    for what, c in (
            ("хендофф через cat", "cat > h.md <<'EOF'\nправка: sed -i '' x.py и y.py\nEOF"),
            ("сообщение коммита", "git commit -m \"$(cat <<'EOF'\nDF-1: sed -i x.py, perl -pi y.py\nEOF\n)\""),
            ("через tee", "tee notes.md <<'EOF'\nsed -i '' x.py\nEOF"),
            ("с именем .sh в теле", "cat > h.md <<'EOF'\nсм. foo.sh\nsed -i '' x.py\nEOF")):
        silent(f"heredoc-данные ({what}) — не запись", "Bash", {"command": c}, sid=H)
    mark("heredoc-данные маркера не ставят", not os.path.exists(os.path.join(MARKS, H)))
    for what, c in (
            ("цель tee", "cat <<'EOF' | tee -a p.py\nx = 1\nEOF"),
            ("интерпретатор bash", "bash -s <<E\nsed -i '' x.py\nE"),
            ("интерпретатор после cd", f"cd {REPO} && python3 - <<E\nopen('q.py', 'w')\nE")):
        denies(f"heredoc: {what} — отказ", "Bash", {"command": c})

    # --- команда dispatch блок не снимает — снимает только launch своей сессии в журнале ---
    D = "s-dispatch"
    for c in ("dispatch wt DF-1 hand.md", "~/.local/bin/dispatch wt DF-1 hand.md",
              "cd wt && dispatch . DF-1 h.md", "(dispatch wt DF-1 h.md &)"):
        silent(f"команда dispatch: {c}", "Bash", {"command": c}, sid=D)
    denies("команда dispatch маркер не ставит — правка после неё отказ", "Edit", {"file_path": "a.py"}, sid=D)

    L = "s-launch"
    denies("журнала харнесса нет — отказ", "Edit", {"file_path": "a.py"}, sid=L)
    journal({"type": "tool", "data": {"by": L, "cmd": "x"}}, "{недописано",
            {"type": "launch", "data": {"by": L, "worktree": "wt", "task": "DF-1"}})
    silent("событие launch своей сессии в журнале — правка молчит", "Edit", {"file_path": "a.py"}, sid=L)
    mark("launch своей сессии ставит маркер", os.path.isfile(os.path.join(MARKS, L)))
    for i, (what, line) in enumerate((  # в строке есть session_id хука, но launch это не его
            ("чужой сессии", '{"type":"launch","data":{"by":"s-other","parent":"{s}"}}'),
            ("с by: null", '{"type":"launch","data":{"by":null,"note":"{s}"}}'),
            ("другого типа с тем же by", '{"type":"tool","data":{"by":"{s}"}}'),
            ("битой строкой", '{"type":"launch","data":{"by":"{s}"'))):
        sid = f"nolaunch-{os.getpid()}-{i}"
        journal(line.replace("{s}", sid))
        denies(f"launch {what} — не снимает", "Edit", {"file_path": "a.py"}, sid=sid)
    os.unlink(JOURNAL)
    sid = f"launch-home-{os.getpid()}"
    os.makedirs(os.path.join(HOME, ".harness"))
    with open(os.path.join(HOME, ".harness", "journal.jsonl"), "w", encoding="utf-8") as f:
        f.write(json.dumps({"type": "launch", "data": {"by": sid}}) + "\n")
    silent("HARNESS_HOME пуст — журнал ~/.harness: launch своей сессии — молчит", "Edit", {"file_path": "a.py"},
           sid=sid, env={"HARNESS_HOME": ""})
    os.unlink(os.path.join(HOME, ".harness", "journal.jsonl"))

    M = "s-mention"
    for c in ("command -v dispatch", "grep dispatch a.py", "cat dispatch.py", "echo dispatch"):
        silent(f"упоминание dispatch: {c}", "Bash", {"command": c}, sid=M)
    mark("упоминание dispatch маркера не ставит", not os.path.exists(os.path.join(MARKS, M)))
    denies("после command -v dispatch правка — отказ", "Edit", {"file_path": "a.py"}, sid=M)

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
        denies(f"CLAUDE.md «исполнитель: нет» {what} — не отключает", "Edit", {"file_path": "a.py"})
    open(os.path.join(REPO, "sub", "CLAUDE.md"), "w", encoding="utf-8").write("исполнитель: нет\n")
    denies("CLAUDE.md не в корне репозитория — не отключает", "Edit", {"file_path": "sub/c.py"})
    os.unlink(CL)
    os.unlink(os.path.join(REPO, "sub", "CLAUDE.md"))
    denies("без CLAUDE.md в корне — отказ", "Edit", {"file_path": "a.py"})

    silent("dispatch не найден в PATH", "Edit", {"file_path": "a.py"},
           env={"PATH": WITHOUT + ":/usr/bin:/bin"})
    silent("dispatch не найден в PATH, Bash-запись", "Bash", {"command": "echo x > b.py"},
           env={"PATH": WITHOUT + ":/usr/bin:/bin"})
    denies("с dispatch в PATH та же правка — отказ", "Edit", {"file_path": "a.py"})
    silent("субагент (agent_id)", "Edit", {"file_path": "a.py"}, agent_id="a1")
    silent("субагент (agent_id), Bash-запись", "Bash", {"command": "echo x > b.py"}, agent_id="a1")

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
        denies(f"после упоминания {c!r} правку отклоняет", "Edit", {"file_path": "a.py"}, sid=sid)
    sid = f"heredoc-then-{os.getpid()}"
    silent("dispatch после heredoc — не запись", "Bash", {"command": "cat > h.md <<E\nx\nE\ndispatch . DF-1 h.md"}, sid=sid)
    denies("после него правка — отказ", "Edit", {"file_path": "a.py"}, sid=sid)
    for c in ('echo "x -> a.py"', "grep -rn '=> a.py' .", "python3 -c \"print(open('a.py').read(), 'x')\""):
        silent(f"не запись: {c}", "Bash", {"command": c})
    for c in ("sed -e 's/a/b/' -i a.py", "sed 's|a|b|' -i a.py", "python3 -c \"open('a.py','wb')\"",
              "python3 -c \"open('a.py','w+')\"", "python3 - <<E\nopen('a.py',\n 'w')\nE"):
        denies(f"запись: {c!r}", "Bash", {"command": c})
    for c in ('cat > "q.py" <<EOF', "echo x >> 'q.py'", 'echo x | tee "q.py"',
              f"cd {REPO}; echo x > q.py", f"cd {REPO}&& echo x > q.py"):
        denies(f"запись: {c}", "Bash", {"command": c})
    silent("нераскрытая переменная в цели", "Bash", {"command": "echo x > $NOPE_DF72/t.py"})
    for i, c in enumerate(("FOO=1 dispatch . DF-1 h.md", "nohup dispatch . DF-1 h.md",
                           "timeout 600 dispatch . DF-1 h.md")):
        sid = f"wrap-{os.getpid()}-{i}"
        silent(f"команда: {c}", "Bash", {"command": c}, sid=sid)
        denies(f"после «{c}» правка — отказ", "Edit", {"file_path": "a.py"}, sid=sid)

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
    denies("HOME не пишется — отказ всё равно вышел", "Edit", {"file_path": "a.py"},
           env={"HOME": homefile})
    # фальшивый dispatch хук не запускает — только ищет: /bin/sh в PATH не нужен
    silent("git недоступен — молча, код 0", "Edit", {"file_path": "a.py"}, env={"PATH": NOGIT})
finally:
    shutil.rmtree(tmp, ignore_errors=True)
    if scratch:
        shutil.rmtree(scratch, ignore_errors=True)

print("\nИТОГ:", "всё зелено" if ok else "ЕСТЬ ПРОВАЛЫ")
sys.exit(0 if ok else 1)
