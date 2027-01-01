#!/usr/bin/env python3
"""Правка исходника без запуска GLM — отказ, пока сессия не назвала себя исполнителем (DF-91; DF-89; DF-72).

Канон derflow: реализацию полос B/C и разведку по коду делает GLM через
`dispatch`, а сессия читает канон и правит сама. Хук отклоняет КАЖДУЮ правку
исходника, пока нет ни одного из четырёх; найденное ставит маркер
~/.claude/tmp/dispatch-nudge/<session_id>. Сама команда `dispatch` маркер НЕ
ставит — отказавший запуск блок не снимает:

- GLM запущен: в журнале харнесса (${HARNESS_HOME:-~/.harness}/journal.jsonl)
  есть {"type":"launch","data":{"by":"<session_id>",…}}. Журнал десятки
  мегабайт — json разбирается только у строк с session_id; нет файла или битая
  строка — не найдено;
- в самой Bash-команде есть строка-комментарий `# сам: …` (DF-92): tool_input
  хук видит всегда. Для Write/Edit — таким Bash-вызовом до правки. Тела heredoc
  в cat/tee не считаются;
- в transcript_path есть видимый текст ассистента (блок "type":"text" записи
  "type":"assistant") со строкой, начинающейся с `сам: полоса A`, `сам: Dx`,
  `сам: F` или `сам: исполнитель: нет` (регистр «сам» любой; отступ допустим,
  маркер списка и цитата — нет). Thinking, tool_use, tool_result, сообщения
  пользователя и записи субагентов не считаются; «понимание уже в контексте» —
  не основание.
  Путь ненадёжный: текст между вызовами Claude Code может записать позже вызова
  хука или только пересказом в thinking, без этой строки (замер 01.01.2027);
- владелец разрешил: `сам: разрешаю` (регистр «сам» любой) в записи
  "type":"user" без isSidechain, isMeta, isCompactSummary и с origin.kind
  "human" либо без origin (уведомления задач и агентов не считаются) — набранный текст
  (message.content строкой или блок "type":"text") со строки, начинающейся с
  `сам: разрешаю` (отступ допустим, маркер списка и цитата — нет), либо значение
  в toolUseResult.answers (ответ на AskUserQuestion: вопрос → ответ) — где угодно.
  Текст ассистента, thinking, tool_use, content tool_result и ключ-вопрос
  не считаются.

PreToolUse Bash|Write|Edit|NotebookEdit, формат Claude Code: JSON на stdin,
отказ — stdout {"hookSpecificOutput": {"hookEventName": "PreToolUse",
"permissionDecision": "deny", "permissionDecisionReason": …}}, код 0. Нет или
не читается transcript_path или журнал — не найдено, отказ. Мусорный вход и любая
своя ошибка — молча, код 0: сломанный сторож не имеет права остановить сессию.

Правка исходника — Write/Edit/NotebookEdit по file_path/notebook_path либо
Bash: `> f`, `>> f`, `tee [-a] f` (смотрим на цель), `sed -i`, `perl -i`,
`.write_text(`/`.write_bytes(`, `open(…, 'w'|'a')` (путь чаще в переменной —
годится любой путь исходника в команде). Относительные пути — от `cd <путь>`
в начале команды, иначе от cwd. Исходник — расширение из EXT.

Тело heredoc, ушедшее в `cat`/`tee` (хендофф, сообщение коммита с `sed -i` и
именами файлов), — данные, не запись; heredoc интерпретатору (`python3 - <<E`,
`bash -s <<E`) — код, считается по-прежнему. Цель самого редиректа
(`cat > o.py <<EOF`) считается.

Молчит: маркер стоит; путь в `backlog/`, `.claude/handoff/`, `.zstate/`,
`/tmp/claude-*`, `scratchpad/`; файл вне git-репозитория; в корне репо CLAUDE.md
со строкой «исполнитель: нет» (с начала строки, можно с маркером списка);
`dispatch` не найден в PATH; субагент (agent_id).

Транскрипт бывает десятки мегабайт при таймауте 5 с: читается построчно, json
разбирается только у строк с «сам:» (кириллица может быть экранирована, \\u0441).

Не закрывает: запись из запущенной программы (`python3 gen.py`, make), `git apply`,
`patch`, `cp`, `mv` и путь,
целиком лежащий в переменной. Ложное срабатывание осталось на: упоминание `sed -i`
в коммит-сообщении в одну строку рядом с путём исходника, чтение исходника с
записью не-исходника через `open(…, 'w')`.
Это упор против забывчивости, не сторож.
"""
import json, os, re, shlex, shutil, subprocess, sys, time

MARK_DIR = os.path.expanduser("~/.claude/tmp/dispatch-nudge")
EXT = ("py js mjs cjs ts tsx jsx vue svelte go rs rb php java kt swift c h cc cpp hpp "
       "cs css scss html sql sh bash zsh lua dart").split()
# `2>`, `>&2`, `->`, `=>` — не запись в файл
REDIRECT = re.compile(r"(?<![\d<>=-])>{1,2}\|?\s*[\"']?([^\s;&|<>()`\"']+)")
TEE = re.compile(r"\btee\s+([^;&|\n]*)")
# `-i` в любом месте команды sed/perl; режим open — после `,` или `=`, перенос строки допустим
WRITER = re.compile(r"\b(?:sed|perl)\b(?:'[^']*'|\"[^\"]*\"|[^;&|\n'\"])*?\s(?:--in-?place|-[a-zA-Z]*i)"
                    r"|\.(?:write_text|write_bytes)\s*\("
                    r"|\bopen\s*\((?:[^;()]|\([^()]*\)){0,200}?[,=]\s*['\"][wax][bt+]*['\"]")
# текст heredoc — не запись; группа 1 — строка открытия целиком
HEREDOC = re.compile(r"([^\n]*?<<-?[ \t]*[\"']?(\w+)[^\n]*\n).*?^[ \t]*\2[ \t]*$", re.S | re.M)
# интерпретатор читает heredoc — его тело код, а не данные
INTERP = re.compile(r"(?:^|[;&|(\n])\s*(?:\w+=\S+\s+)*(?:[\w./-]+/)?"
                    r"(?:python[\d.]*|node|deno|bun|perl|ruby|php|lua|(?:ba|z|da)?sh)(?:\s+-[\w.-]*)*\s*$")
# строка-исключение: с начала строки (отступ — пробелы), без маркера списка и цитаты
SAM = re.compile(r"^[ \t]*(?i:сам):[ \t]*(?:полоса[ \t]+A\b|Dx\b|F\b|исполнитель:[ \t]*нет\b)", re.M)
# та же строка комментарием в самой команде
SAM_CMD = re.compile(r"(?m)^[ \t]*#[ \t]*" + SAM.pattern.removeprefix(r"^[ \t]*"))
# фильтр строк до json: «сам:» влоб или с экранированной кириллицей (\u0441 = с)
SAM_RAW = re.compile(r"(?i)(?:с|\\u0441|\\u0421)(?:а|\\u0430|\\u0410)(?:м|\\u043c|\\u041c):")
# ответ владельца на отказ «сам: разрешаю»: набранный текст — с начала строки, ответ на вопрос — где угодно
ALLOW = re.compile(r"^[ \t]*(?i:сам):[ \t]*разрешаю", re.M)
ALLOW_IN = re.compile(r"(?i:сам):[ \t]*разрешаю")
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
        pass  # защёлка не встала — отказ повторится, мешать сессии это не должно


def deny(full):
    t = top(os.path.dirname(full))
    what = os.path.relpath(full, t) if t else full
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": (
            f"⛔ Правка исходника без dispatch: {what}.\n"
            "Реализацию отдай GLM: `dispatch <ворктри> <задача> <хендофф.md>`; разведку — тем же, "
            "хендофф «только чтение».\n"
            "Исключение — строка `# сам: …` в Bash-команде (для Edit/Write — таким вызовом до правки), одна из:\n"
            "`сам: полоса A` · `сам: Dx` · `сам: F` · `сам: исполнитель: нет`\n"
            "`dispatch` отказал или GLM не стартовал — стоп: спроси владельца вопросом с вариантами и "
            "рекомендацией; в названии варианта „делать самому“ — `сам: разрешаю`.\n"
            "Запуск в фоне — блок снимется, когда в журнале появится launch: подожди и повтори.\n"
            "Каталог грязный (чужие правки) — закоммить своё или возьми отдельный ворктри.")}},
        ensure_ascii=False))


def launched(sid):
    """Есть ли в журнале харнесса (${HARNESS_HOME:-~/.harness}/journal.jsonl) запуск этой сессией:
    {"type":"launch","data":{"by":"<session_id>",…}}. Файл десятки мегабайт — json разбирается
    только у строк с session_id; нет файла или битая строка — не найдено."""
    try:
        with open(os.path.join(os.environ.get("HARNESS_HOME") or os.path.expanduser("~/.harness"),
                               "journal.jsonl"), encoding="utf-8", errors="replace") as f:
            for line in f:
                if sid not in line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict) and r.get("type") == "launch" and \
                        isinstance(r.get("data"), dict) and r["data"].get("by") == sid:
                    return True
    except OSError:
        pass  # нет или не читается — запуска не найдено
    return False


def owner_allows(r, c):
    """Ответ владельца «сам: разрешаю» в записи "type":"user": набранный текст (c — строка или
    блоки, у блока text) — с начала строки; ответ на AskUserQuestion (toolUseResult.answers:
    вопрос → ответ) — где угодно в значении. Ключ-вопрос не считается."""
    if (isinstance(c, str) and ALLOW.search(c)) or \
            (isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "text"
                                          and isinstance(b.get("text"), str) and ALLOW.search(b["text"])
                                          for b in c)):
        return True
    tur = r.get("toolUseResult")
    a = tur.get("answers") if isinstance(tur, dict) else None
    return isinstance(a, dict) and any(isinstance(v, str) and ALLOW_IN.search(v) for v in a.values())


def said_self(path, seen):
    """Есть ли в transcript_path строка-исключение: «сам: …» в видимом тексте ассистента
    или «сам: разрешаю» от владельца (запись "type":"user" без isSidechain/isMeta/isCompactSummary)."""
    if not isinstance(path, str) or not path:
        return False
    try:
        with open(path, "rb") as f:
            f.seek(seen[0])
            for raw in f:
                if raw.endswith(b"\n"):
                    seen[0] += len(raw)  # недописанную строку перечитаем
                line = raw.decode("utf-8", "replace")
                if not SAM_RAW.search(line):
                    continue  # без «сам:» строку не разбираем — транскрипт десятки мегабайт
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(r, dict) or r.get("isSidechain"):
                    continue
                m = r.get("message")
                c = m.get("content") if isinstance(m, dict) else None
                if r.get("type") == "assistant" and isinstance(c, list) and any(
                        isinstance(b, dict) and b.get("type") == "text"
                        and isinstance(b.get("text"), str) and SAM.search(b["text"]) for b in c):
                    return True
                o = r.get("origin")  # уведомления задач и агентов — тоже "user", но не владелец
                if r.get("type") == "user" and not (r.get("isMeta") or r.get("isCompactSummary")) \
                        and (not isinstance(o, dict) or o.get("kind") == "human") and owner_allows(r, c):
                    return True
    except OSError:
        return False  # нет или не читается — строки не найдено
    return False


def said_self_wait(path):
    """Claude Code пишет транскрипт асинхронно: текст того же ответа доезжает позже вызова хука
    (замер 01.01.2027) — перед отказом ждём и перечитываем."""
    seen = [0]  # сколько уже прочитано: повторы берут только дописанное
    for delay in (0, 0.3, 0.7):
        time.sleep(delay)
        if said_self(path, seen):
            return True
    return False


def without_data(cmd):
    """Команда без тел heredoc-данных: их пишут cat/tee (хендофф, сообщение коммита).
    Heredoc интерпретатору (`python3 - <<E`) — код, остаётся целиком."""
    return HEREDOC.sub(lambda m: m.group(0) if INTERP.search(m.group(1).split("<<")[0]) else m.group(1), cmd)


def tee_targets(cmd):
    """Файлы tee — всё после опций: цель видна, в переменную её не спрятать."""
    return [t.strip("\"'") for m in TEE.finditer(cmd) for t in m.group(1).split()
            if not t.startswith("-")]


def run():
    ev = json.load(sys.stdin)
    if not shutil.which("dispatch"):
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
        body = without_data(cmd)
        if SAM_CMD.search(body):
            touch(mark)
            return
        paths = [t for t in REDIRECT.findall(body) + tee_targets(body) if is_src(t)]
        if WRITER.search(body):
            paths += SRC_PATH.findall(body)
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
            if launched(sid) or said_self_wait(ev.get("transcript_path")):
                touch(mark)
            else:
                deny(full)
            return


if __name__ == "__main__":
    try:
        run()
    except SystemExit:
        raise
    except Exception:
        pass  # сломанный сторож не имеет права остановить сессию
