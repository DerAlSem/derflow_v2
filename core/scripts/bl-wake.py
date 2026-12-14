#!/usr/bin/env python3
"""Что созрело в колонке Backlog. Хук SessionStart проекта и ручной вызов.

Задача статуса Backlog несёт в описании «почему не сейчас» и, по желанию,
блок пробы:

    ```when
    host: mprz            # local по умолчанию; иначе ssh-хост
    cwd: /home/deralsem   # по умолчанию корень репозитория (для local)
    match: pay_for_event  # необязательно: регэксп по выводу, ^ и $ держатся за строку
    ---
    journalctl -u bot-gmp --since today
    ```

Все три строки шапки необязательны: блок с пустой шапкой — те же значения по
умолчанию (с 30.11.2026, DF-58; до правки такой блок не разбирался и молчал).
Разделитель `---` обязателен: без него блок не читается.
Блок одной из 14 форм (без `---`, отступ у ограждения, CRLF, `--- ` с пробелом и
другие), который BLOCK не читает, с 01.12.2026 (DF-59) не молчит: строка «⚪ проба
не дошла <ID> · блок when не разобран: <причина> · <путь файла задачи>» — тот же
глиф, что у недошедшей пробы, живёт, пока блок не починен; при наступившем сроке
пересмотра стоит вместо строки сроков этой задачи. Разбор не расширен: ни одна из
форм не начала зваться, причину называет unparsed_why().
Прочитанный блок бывает прочитан неверно (03.12.2026, DF-61): команда стоит выше
`---`, и телом становился хвост ниже разделителя, а команда выпадала молча; when-блок
не закрыт, закрывающим встало открывающее чужого блока — тело обрезано. Такой блок
пробу не зовёт, сигнал тот же, причину называет block_flaw(). Блок в цитате и пункт
списка с отступом под маркером — знак впритык к ограждению — узнаёт unparsed_why():
«ограждение не в начале строки» со строкой ограждения. Разбор не расширен и тут.
Созрело — проба вышла с 0 (и вывод совпал с match, если он задан).
Код 141 читается как 0 (с 29.11.2026, DF-57): производитель трубы получает
SIGPIPE, когда потребитель с ранним выходом (`grep -m1`, `grep -q`, `head`)
нашёл и ушёл, — событие наступило, а конвейер под pipefail отвечал 141.
Якоря `^` и `$` в match держатся за строку вывода, а не за весь вывод:
шаблон компилируется с флагом многострочности (с 29.11.2026, DF-47), и
таблица psql, сводка pytest читаются так же, как число одной строкой.
Находка — первая строка вывода, где сработал match; в кэш и на печать она
идёт сжатой: повторы пробельных знаков — один пробел, по краям без них
(с 29.11.2026, DF-56). Предел 120 знаков считается по сжатой строке.
Срок пересмотра — поле Due Date задачи: наступил → строка в выводе, даже
без пробы. Молчит, когда сказать нечего: на старте сессии каждая строка
должна что-то значить, иначе вывод перестанут читать.

Пробы бывают по ssh и медленные, поэтому хук их НЕ ждёт: печатает итог
прошлого прогона из кэша (в общем git-каталоге, виден всем ворктри) и
отцепляет свежий прогон в фон, если кэшу больше 30 минут.

    bl-wake.py                   хук: кэш + фоновое обновление
    bl-wake.py --overdue         то же, 📂 построчно
    bl-wake.py --now             прогнать пробы сейчас и напечатать (руками)
    bl-wake.py --now --overdue   прогнать и напечатать всё

Форма (с 27.11.2026, DF-29): 🟢 и ⚪ — по строке и вперёд; 📂 — наступивший
срок пересмотра (имя категории: в кэше эти строки под 📅), состояние, а не
переход (в кэше gmb_v2 на 27.11.2026 — 79 📂 против 14 🟢), поэтому одной
строкой счёта по месяцам. Кэш хранит список целиком, форма применяется
при печати.

Контракты сред: Claude Code читает plain stdout, ZCode — только JSON
{"additionalContext": …}, plain выбрасывает молча (обёртка emit(), канон
паттерна — context-meter.py:emit). JSON — только в режиме хука: ручные
ключи читает терминал, ему plain всегда. Печатается один раз: две печати
ZCode не довезёт.

Регистрация: Claude Code — проектный .claude/settings.json (docflow/setup.md,
шаг 5); ZCode проектный слой хуков не читает (zcode-cli 0.18.0) — запись
глобальная, ~/.zcode/cli/config.json → hooks.events.SessionStart; её держит
./install.sh из ~/dev/derflow (эталон hosts/zcode/hooks.json, DF-30), руками
файл не править.
Вне docflow-репо (нет backlog/) хук молчит сам, потому глобальная запись
безвредна. Стенд — bl-wake-bite.sh, обёртку держит check-hook-emit.py.

Скрипт исполняет пробы из файлов задач — это код из ТВОЕГО репозитория,
та же модель доверия, что у прежнего реестра `waiting.py`.
"""
import datetime, json, os, re, subprocess, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

TIMEOUT = 20
STALE = 30 * 60
# Скобка захвата стоит до \s* (30.11.2026, DF-58). До правки пробелы после
# открывающего ограждения были вне захвата: на пустой строке шапки жадный \s*
# брал первый из двух переводов строки, литерал \n — второй, захват начинался
# с ---, и разделитель "\n---\n" в нём не находился — блок молчал.
BLOCK = re.compile(r"```when(\s*\n.*?)\n```", re.S)
# Знак перед ограждением (03.12.2026, DF-61): цитата и маркер списка впритык к
# ограждению — `> `, `- `, `1. `. Отступ перед знаком держит сам FENCE. Строка стоит
# отдельно: на ней якорь sed копии стенда, слепой к знаку.
MARK = r"(?:>[ \t]*|[-*+][ \t]+|\d{1,3}[.)][ \t]+)*"
# Ограждение «на глаз» (01.12.2026, DF-59) — шире BLOCK: отступ, пробел между знаками
# и when, текст после when, тильды, заглавные; с 03.12.2026 (DF-61) — знак цитаты или
# маркер списка перед ограждением. Разбор не ведёт — только находит блок,
# который автор написал, а BLOCK не прочитал.
FENCE = re.compile(r"^[ \t]*(?:" + MARK + r")(`{3,}|~{3,})[ \t]*when\b([^\n]*)", re.M | re.I)
# Причина «команда выше ---» (03.12.2026, DF-61) — одна строка на block_flaw() и
# unparsed_why(): обе находят команду и обязаны назвать её одинаково
LATE = "разделитель --- стоит ниже команд: «{}» — команды пишут ниже ---"
DUE = re.compile(r"\(был (\d{4})-(\d{2})-(\d{2})\)\s*$")
MONTHS = ("январь февраль март апрель май июнь июль август "
          "сентябрь октябрь ноябрь декабрь").split()


def sh(argv, **kw):
    return subprocess.run(argv, capture_output=True, text=True,
                          errors="replace", **kw)


def backlog_json(*args):
    p = sh(["backlog", *args, "--json"])
    if p.returncode != 0:
        return None
    try:
        return json.loads(p.stdout)
    except ValueError:
        return None


def head_line(line):
    """Строка шапки без комментария и без пробелов по краям."""
    # комментарий — только через два пробела: `#` бывает в самом match
    # (re.escape превращает его в `\#`), и срезать по нему нельзя
    return re.sub(r"\s{2,}#.*$", "", line).strip()


def parse_block(text):
    m = BLOCK.search(text or "")
    if not m:
        return None
    head, _, script = m.group(1).partition("\n---\n")
    if not script:
        return None
    f = {}
    for line in head.splitlines():
        line = head_line(line)
        if ":" in line:
            k, v = line.split(":", 1)
            f[k.strip()] = v.strip()
    f["script"] = script
    return f


def command_above(lines):
    """Первая строка выше разделителя, которая не поле и не комментарий, или None:
    команда, стоящая не там. Строка читается по правилу шапки — комментарий снят."""
    return next((s for s in map(head_line, lines)
                 if s and not s.startswith("#") and ":" not in s), None)


def block_flaw(text):
    """Почему блок when, который parse_block() прочитал, прочитан неверно (03.12.2026,
    DF-61): причины через «; » или None, когда их нет. Две формы: команда
    стоит в шапке, выше ---, — телом становился хвост ниже разделителя, а команда
    выпадала молча; when-блок не закрыт, закрывающим встало открывающее чужого блока —
    тело обрезано до него. Разбор не расширяет: BLOCK и parse_block() те же, блок,
    прочитанный неверно, пробу не зовёт."""
    m = BLOCK.search(text or "")
    if not m:
        return None
    why = []
    cmd = command_above(m.group(1).partition("\n---\n")[0].splitlines())
    if cmd is not None:
        why.append(LATE.format(cmd))
    # на строке закрывающего ограждения есть текст — это открывающее чужого блока.
    # \r в lstrip обязателен: иначе текст с CRLF давал бы эту причину на каждом блоке
    if text[m.end():].split("\n", 1)[0].lstrip("` \t\r"):
        why.append("нет закрывающего ограждения")
    return "; ".join(why) or None


def unparsed_why(text):
    """Почему блок when не разобран: причины через «; » или None, когда
    ограждения «на глаз» нет. Пустой не бывает: ограждение есть, а форма не
    нашлась — причина по умолчанию. Разбор не расширяет — только называет форму:
    разбирает по-прежнему один BLOCK. Знак цитаты или маркер списка впритык к
    ограждению (03.12.2026, DF-61) — причина одна: остальной разбор назвал бы
    следствие знака (закрывающего ограждения «на глаз» нет, отступ), а не сам знак."""
    text = text or ""
    seen = list(FENCE.finditer(text))
    if not seen:
        return None
    m = seen[0]                       # читается первый — как BLOCK.search
    line = m.group(0).rstrip("\r")
    norm, ind = line.strip(), line[:len(line) - len(line.lstrip(" \t"))]
    why = []

    def put(s):
        if s not in why:
            why.append(s)
    if m.group(0)[:m.start(1) - m.start()].strip():
        # блок в цитате или пункт списка с отступом под маркером: BLOCK его не читает,
        # строка ограждения начинается со знака — назвать её и не искать дальше
        put(f"ограждение не в начале строки: «{norm}»")
        return why[0]
    if ind:
        put("отступ у ограждения")
    tail = m.group(2).strip()
    if tail:
        put(f"текст после when на строке ограждения: «{tail}»")
    if not norm.startswith("```when"):
        put(f"ограждение написано иначе: «{norm}»")
    rest = text[m.end():]
    if "\r\n" in rest:
        put("переводы строки CRLF")
        rest = rest.replace("\r\n", "\n")
    # закрывающее ограждение — линия из тех же знаков, не короче открывающего
    close = re.search(r"^[ \t]*%s{%d,}[ \t]*$"
                      % (re.escape(m.group(1)[0]), len(m.group(1))), rest, re.M)
    if not close:
        put("нет закрывающего ограждения")
    else:
        # отступ открывающего срезан CLI у первой строки описания — остаётся
        # у закрывающего и строк блока; в файле автор видит его у открывающего
        if not ind:
            ind = close.group(0)
            ind = ind[:len(ind) - len(ind.lstrip(" \t"))]
            if ind:
                put("отступ у ограждения")
        body = [l[len(ind):] if ind and l.startswith(ind) else l
                for l in rest[:close.start()].split("\n")[1:-1]]
        # чужое открывающее ограждение внутри тела: when-блок не закрыт, закрывающим
        # встал его «```» — причины ищутся до чужого ограждения
        foreign = next((i for i, l in enumerate(body)
                        if re.match(r"[ \t]*(`{3,}|~{3,})[^`\s~]", l)), None)
        if foreign is not None:
            put("нет закрывающего ограждения")
            body = body[:foreign]
        cut, miss = None, []
        for i, l in enumerate(body):
            if l == "---":
                cut = i
                break
            if re.fullmatch(r"-{4,}", l):
                miss.append((i, f"разделитель не из трёх дефисов: «{l}»"))
            elif re.fullmatch(r"---[ \t]+", l):
                miss.append((i, "разделитель --- с пробелом после дефисов"))
            elif re.fullmatch(r"[ \t]+---[ \t]*", l):
                miss.append((i, "разделитель --- с пробелом перед дефисами"))
        if cut is None:
            # ровный отступ у всего непустого тела: автор видит --- без пробела перед
            # дефисами, отступ открывающего срезан CLI у первой строки описания
            pads = {l[:len(l) - len(l.lstrip(" \t"))] for l in body if l.strip()}
            if len(pads) == 1 and "" not in pads:
                miss = [(i, "отступ у ограждения" if "перед дефисами" in r else r)
                        for i, r in miss]
            if miss:
                for _, r in miss:
                    put(r)
                cut = miss[0][0]
            else:
                put("нет разделителя ---")
        if cut is not None and all(not l.strip() for l in body[cut + 1:]):
            # команда выше ---: автор допишет команду ниже, BLOCK прочтёт блок, а
            # строка выше молча выпадет — назвать её, а не пустое тело
            cmd = command_above(body[:cut])
            put(LATE.format(cmd) if cmd is not None else "пустое тело")
    if len(seen) > 1:
        put("в описании несколько блоков when — читается первый")
    if not why:
        # FENCE видит ровный блок, а BLOCK не прочитал: раньше него ограждение when
        # упомянуто в прозе, и BLOCK.search нашёл упоминание
        put("блок выглядит верно, но не читается — причина не названа: проверьте "
            "ограждения и разделитель по примеру в core/skills/docflow/SKILL.md")
    return "; ".join(why)


def probe(f, root):
    host = f.get("host", "local")
    cwd = f.get("cwd") or (root if host == "local" else "~")
    where = cwd if cwd.startswith("~") else f"'{cwd}'"
    script = f"cd {where} || exit 91\n{f['script']}\n"
    argv = ["bash", "-o", "pipefail", "-s"]
    if host != "local":
        argv = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8",
                host, *argv]
    try:
        p = sh(argv, input=script, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return "unreachable", f"потолок {TIMEOUT} с"
    except OSError as e:
        return "unreachable", f"нечем спросить: {e.strerror}"
    if p.returncode in (91, 255, 127):
        why = {91: f"нет cwd {cwd}", 255: "ssh отказал", 127: "нет команды"}
        return "unreachable", why[p.returncode]
    # 141 — SIGPIPE производителю трубы: потребитель с ранним выходом (grep -m1,
    # grep -q, head) нашёл и ушёл с нулём, а под pipefail конвейер отвечает самым
    # правым ненулевым — этим (29.11.2026, DF-57; до правки — вечное «тихо»).
    # Край принят: им же закрывается и чужой сбой — производитель, убитый SIGPIPE
    # раньше своего кода (хватает двух стадий: cat большой недостающий | grep -m1
    # даёт 141 вместо 1), либо сбой левой стадии за 141 средней (3 141 0). Код 1
    # без совпадения остаётся «тихо».
    rc = 0 if p.returncode == 141 else p.returncode
    if rc != 0:
        return "quiet", ""
    pat = f.get("match")
    rx = None
    if pat:
        try:
            # одна точка компиляции: решающая проверка и выборка строки — один
            # шаблон. Многострочность: якоря ^ и $ держатся за строку вывода
            # (таблица psql, сводка pytest), а не за весь вывод
            rx = re.compile(pat, re.M)
        except re.error as e:
            return "unreachable", f"плохой match: {e}"
        if not rx.search(p.stdout):
            return "quiet", ""
    hit = ""
    if rx:
        hit = next((l for l in p.stdout.splitlines() if rx.search(l)), "")
        # находка ищется по исходной строке (якоря держатся за её пробелы), а в
        # кэш идёт сжатой: колонки таблиц psql выровнены пробелами. Предел — по
        # сжатой строке, и обрезка не оставляет пробел на правом краю
        hit = " ".join(hit.split())
    return "ripe", hit[:120].rstrip()


def check(t, root, today):
    try:
        return _check(t, root, today)
    except Exception as e:  # одна кривая задача не роняет весь прогон
        return f"⚪ проба не дошла {t.get('id')} · {type(e).__name__}: {e}"


def _check(t, root, today):
    tid, title = t["id"], t["title"]
    full = backlog_json("task", "view", tid) or {}
    task = full.get("task", full)
    desc = task.get("description", "")
    f = parse_block(desc)
    # блок прочитан неверно (03.12.2026, DF-61): проба решила бы по телу, которое
    # обрезано, — блок не зовётся, сигнал тот же
    why = block_flaw(desc) if f else unparsed_why(desc)
    if f and not why:
        state, note = probe(f, root)
        if state == "ripe":
            return f"🟢 созрело {tid} · {title}" + (f" · {note}" if note else "")
        if state == "unreachable":
            return f"⚪ проба не дошла {tid} · {note}"
    # блок не прочитан или прочитан неверно — сигнал автору (01.12.2026, DF-59):
    # до проверки срока, та же ⚪
    if why:
        return f"⚪ проба не дошла {tid} · блок when не разобран: {why} · {task.get('path', '')}".rstrip(" ·")
    due = t.get("dueDate")
    if due and due <= today:
        return f"📅 срок пересмотра {tid} · {title} (был {due})"
    return None


def refresh(root):
    lst = backlog_json("task", "list", "--status", "Backlog") or {}
    today = datetime.date.today().isoformat()
    with ThreadPoolExecutor(max_workers=6) as ex:
        res = list(ex.map(lambda t: check(t, root, today), lst.get("tasks", [])))
    return [r for r in res if r]


def emit(text, zcode):
    """Вывод по контракту среды: Claude Code читает plain stdout, ZCode — только
    JSON с additionalContext, plain она молча выбрасывает (канон паттерна —
    hooks/context-meter.py:emit, замер 09.11.2026)."""
    if zcode:
        print(json.dumps({"additionalContext": text}, ensure_ascii=False))
    else:
        print(text)


def summary(due):
    """📂 одной строкой: сколько сроков наступило, с какого по какой, по месяцам;
    дата не разобралась — ведро «без даты»."""
    found = [DUE.search(l) for l in due]
    got = [m.groups() for m in found if m and 1 <= int(m[2]) <= 12]
    span = "–".join(f"{d}.{m}" for _, m, d in (min(got), max(got))) if got else "без дат"
    by = Counter(int(m) for _, m, _ in got)
    months = " · ".join(f"{MONTHS[k - 1]} {n}" for k, n in sorted(by.items()))
    if len(got) < len(due):
        months += f" · без даты {len(due) - len(got)}"
    return (f"📅 наступивших сроков пересмотра {len(due)} ({span}): {months}; "
            "построчно — bl-wake.py --overdue")


def show(lines, full):
    """Форма вывода: 🟢 вперёд, ⚪ за ними в порядке кэша, 📂 — одной строкой
    счёта; full — список целиком, как хранится в кэше."""
    if full:
        return list(lines)
    due = [l for l in lines if l.startswith("📅")]
    ripe = [l for l in lines if l.startswith("🟢")]
    rest = [l for l in lines if not l.startswith(("📅", "🟢"))]
    return ripe + rest + ([summary(due)] if due else [])


def main():
    root = sh(["git", "rev-parse", "--show-toplevel"]).stdout.strip()
    common = sh(["git", "rev-parse", "--path-format=absolute",
                 "--git-common-dir"]).stdout.strip()
    if not root or not os.path.exists(os.path.join(root, "backlog")):
        return 0
    cache = os.path.join(common, "bl-wake.cache")
    full = "--overdue" in sys.argv
    if "--now" in sys.argv or "--refresh" in sys.argv:
        lines = refresh(root)
        tmp = cache + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        os.replace(tmp, cache)
        if "--now" in sys.argv:
            emit("\n".join(show(lines, full)) or "backlog: тихо", False)
        return 0
    try:
        age = time.time() - os.path.getmtime(cache)
        lines = open(cache, encoding="utf-8").read().strip()
    except OSError:
        age, lines = None, ""
    if lines:
        when = f"{int(age // 60)} мин назад" if age is not None else ""
        text = "\n".join([f"backlog (пробы {when}):",
                          *show(lines.splitlines(), full)])
        emit(text, bool(os.environ.get("ZCODE_SESSION_ID")))
    if age is None or age > STALE:
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "--refresh"],
                         cwd=root, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # хук старта не имеет права ронять сессию
        print(f"bl-wake: {e}", file=sys.stderr)
        sys.exit(0)
