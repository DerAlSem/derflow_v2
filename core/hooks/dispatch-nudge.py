#!/usr/bin/env python3
"""Первая правка исходника без dispatch — напоминание отдать работу GLM (DF-72).

Канон derflow: реализацию полос B/C и разведку по коду делает GLM через
`dispatch`, а сессия читает канон и правит сама. Правка исходника — единственный
момент, когда передача ещё возможна: дальше понимание уже в контексте сессии.

PreToolUse Bash|Write|Edit|NotebookEdit, формат Claude Code: JSON на stdin,
напоминание — stdout {"hookSpecificOutput": {"hookEventName": "PreToolUse",
"additionalContext": …}}, код 0. Не deny и не ненулевой код никогда: на мусорном
входе и любой своей ошибке молчит.

Правка исходника — Write/Edit/NotebookEdit по file_path/notebook_path либо
Bash: `> f`, `>> f`, `tee [-a] f` (смотрим на цель), `sed -i`, `perl -i`,
`.write_text(`/`.write_bytes(`, `open(…, 'w'|'a')` (путь чаще в переменной —
годится любой путь исходника в команде). Относительные пути — от `cd <путь>`
в начале команды, иначе от cwd. Исходник — расширение из EXT.

Раз в сессию: маркер ~/.claude/tmp/dispatch-nudge/<session_id> ставится после
напоминания и когда Bash-команда запускает `dispatch` в позиции команды (начало
строки или после `;&|(`, можно с путём); `command -v dispatch`, `grep dispatch`,
`cat dispatch.py` запуском не считаются.

Молчит: путь в `backlog/`, `.claude/handoff/`, `.zstate/`, `/tmp/claude-*`,
`scratchpad/`; файл вне git-репозитория; в корне репо CLAUDE.md со строкой
«исполнитель: нет» (с начала строки, можно с маркером списка); `dispatch` не
найден в PATH; субагент (agent_id); DERFLOW_HOST=glm — там сессия сама исполнитель.

Не закрывает: запись из запущенной программы (`python3 gen.py`, make), `git apply`,
`patch`, `cp`, `mv` и путь,
целиком лежащий в переменной. Ложное срабатывание стоит одну строку раз за
сессию: упоминание `sed -i` в коммит-сообщении рядом с путём исходника, чтение
исходника с записью не-исходника через `open(…, 'w')`.
Это упор против забывчивости, не сторож.
"""
import json, os, re, shlex, shutil, subprocess, sys

MARK_DIR = os.path.expanduser("~/.claude/tmp/dispatch-nudge")
EXT = ("py js mjs cjs ts tsx jsx vue svelte go rs rb php java kt swift c h cc cpp hpp "
       "cs css scss html sql sh bash zsh lua dart").split()
DISPATCH_RUN = re.compile(r"(?:^|[;&|(\n])\s*(?:(?:\w+=\S*|nohup|env|time|exec|timeout\s+\S+)\s+)*"
                          r"(?:[\w.@%+=~$-]+/)?dispatch\b")
# `2>`, `>&2`, `->`, `=>` — не запись в файл
REDIRECT = re.compile(r"(?<![\d<>=-])>{1,2}\|?\s*[\"']?([^\s;&|<>()`\"']+)")
TEE = re.compile(r"\btee\s+([^;&|\n]*)")
# `-i` в любом месте команды sed/perl; режим open — после `,` или `=`, перенос строки допустим
WRITER = re.compile(r"\b(?:sed|perl)\b(?:'[^']*'|\"[^\"]*\"|[^;&|\n'\"])*?\s(?:--in-?place|-[a-zA-Z]*i)"
                    r"|\.(?:write_text|write_bytes)\s*\("
                    r"|\bopen\s*\((?:[^;()]|\([^()]*\)){0,200}?[,=]\s*['\"][wax][bt+]*['\"]")
# текст heredoc и кавычек — не запуск команды
HEREDOC = re.compile(r"(<<-?[ \t]*[\"']?(\w+)[^\n]*\n).*?^[ \t]*\2[ \t]*$", re.S | re.M)
QUOTED = re.compile(r"'[^']*'|\"[^\"]*\"")
SRC_PATH = re.compile(r"(?<![\w.-])[\w./~$-]*\.(?:" + "|".join(EXT) + r")(?!\w)")
QUIET_PATH = re.compile(r"/(?:backlog|\.zstate|\.claude/handoff|scratchpad)/"
                        r"|^/(?:private/)?tmp/claude-")
NO_EXEC = re.compile(r"(?m)^[ \t]*(?:[-*+][ \t]+|\d+[.)][ \t]+)?исполнитель:[ \t]*нет\b")
TOPS = {}


def is_src(p):
    m = re.search(r"\.([A-Za-z0-9]+)$", p)
    return bool(m) and m.group(1).lower() in EXT


def abspath(p, base):
    p = os.path.expandvars(os.path.expanduser(p))
    return os.path.realpath(p if os.path.isabs(p) else os.path.join(base, p))


def top(d):
    """Корень git-репозитория, где лежит d (файл может ещё не существовать); вне git — None."""
    while not os.path.isdir(d):
        d = os.path.dirname(d)
    if d not in TOPS:
        try:
            r = subprocess.run(["git", "-C", d, "rev-parse", "--show-toplevel"],
                               capture_output=True, text=True, timeout=3)
            TOPS[d] = r.stdout.strip() if r.returncode == 0 else None
        except (OSError, subprocess.SubprocessError):
            TOPS[d] = None
    return TOPS[d]


def quiet(full):
    """True — по этому пути хук молчит."""
    if QUIET_PATH.search(full):
        return True
    t = top(os.path.dirname(full))
    if not t:
        return True  # вне git-репозитория
    try:
        with open(os.path.join(t, "CLAUDE.md"), encoding="utf-8", errors="replace") as f:
            return bool(NO_EXEC.search(f.read()))
    except OSError:
        return False


def touch(mark):
    try:
        os.makedirs(MARK_DIR, exist_ok=True)
        open(mark, "w").close()
    except OSError:
        pass  # защёлка не встала — напоминание повторится, мешать сессии это не должно


def nudge(mark, full):
    t = top(os.path.dirname(full))
    what = os.path.relpath(full, t) if t else full
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "additionalContext": (
            f"⚠️ Первая правка исходника за сессию: {what}.\n"
            "Дальше реализацию (полосы B/C) отдай GLM через "
            "`dispatch <ворктри> <задача> <хендофф.md>`; разведку по коду — тем же dispatch, "
            "хендофф «только чтение».\n"
            "Делаешь сам — назови одной строкой причину (полоса A/Dx, понимание уже в контексте, "
            "в проекте «исполнитель: нет»).\n"
            "Напоминание разовое.")}}, ensure_ascii=False))
    touch(mark)


def tee_targets(cmd):
    """Файлы tee — всё после опций: цель видна, в переменную её не спрятать."""
    return [t.strip("\"'") for m in TEE.finditer(cmd) for t in m.group(1).split()
            if not t.startswith("-")]


def run():
    ev = json.load(sys.stdin)
    if os.environ.get("DERFLOW_HOST") == "glm" or not shutil.which("dispatch"):
        return
    if not isinstance(ev, dict) or ev.get("agent_id") or \
            ev.get("hook_event_name", "PreToolUse") != "PreToolUse":
        return
    sid, tool, ti = ev.get("session_id"), ev.get("tool_name"), ev.get("tool_input")
    if not isinstance(sid, str) or not re.fullmatch(r"[\w-]+", sid) or not isinstance(ti, dict):
        return
    mark = os.path.join(MARK_DIR, sid)
    cwd = ev.get("cwd") or os.getcwd()
    base = cwd

    if tool == "Bash":
        cmd = ti.get("command")
        if not isinstance(cmd, str):
            return
        if DISPATCH_RUN.search(QUOTED.sub("''", HEREDOC.sub(r"\1", cmd))):
            touch(mark)
            return
        paths = [t for t in REDIRECT.findall(cmd) + tee_targets(cmd) if is_src(t)]
        if WRITER.search(cmd):
            paths += SRC_PATH.findall(cmd)
        m = re.match(r"\s*cd\s+(\"[^\"]+\"|'[^']+'|[^\s;&|]+)", cmd)
        if m:  # `cd <путь>` в начале команды важнее cwd события: правка идёт из ворктри
            d = abspath(shlex.split(m.group(1))[0], cwd)
            base = d if os.path.isdir(d) else cwd
    elif tool in ("Edit", "Write", "NotebookEdit"):
        p = ti.get("file_path") or ti.get("notebook_path")
        paths = [p] if isinstance(p, str) and is_src(p) else []
    else:
        return
    if os.path.exists(mark):
        return

    for p in paths:
        full = abspath(p, base)
        if "$" not in full and not quiet(full):  # нераскрытая переменная — цель неизвестна
            nudge(mark, full)
            return


if __name__ == "__main__":
    try:
        run()
    except SystemExit:
        raise
    except Exception:
        pass  # сломанный сторож не имеет права остановить сессию
