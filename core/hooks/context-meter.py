#!/usr/bin/env python3
"""Каждый ход показывает размер контекста сессии и два события смены задачи.

Агент не умеет самодетектить, что его контекст дорос до полумиллиона токенов:
у него нет показания. Та же болезнь, что у параллельности в `_parallel.md`, и
то же лечение — факт печатается хуком `UserPromptSubmit`, а не живёт правилом,
которое надо помнить.

Контекст = input + cache_write + cache_read последнего хода главного цикла:
именно эта сумма перечитывается на КАЖДОМ следующем ходу и составляет
основную часть счёта (замер: `~/.claude/scripts/context-spend.py`).

ZCode (ztui и десктоп — один движок) отличается от Claude Code трижды, и все
три — контракт среды, а не этого скрипта (замер 09.11.2026, исходники
`~/dev/ZCode`, `apps/zcode-cli/packages/core/src/hooks/`; третье — 28.11.2026,
DF-36): 1)
`transcript_path` из stdin — суррогат во временном каталоге (для PostToolUse
пустой, для UserPromptSubmit одна строка промпта), настоящий ход лежит в
`~/.zcode/cli/rollout/model-io-<session_id>.jsonl` — записи `model_io`, usage
в `response.usage` camelCase, сабагенты отсеиваются по `querySource`;
2) plain stdout движок молча выбрасывает как «диагностический текст» — в
контекст идёт только JSON `{"additionalContext": …}`; 3) каталог rollout —
не журнал: файл живой сессии удаляют чужие, поэтому анонсы второй полосы
читаются из базы CLI (`db_lanes`), а хвост rollout для них — запасной путь.
Событие анонса в обоих контурах — один ответ ассистента; что считается второй
полосой — у `STAY`.
Среда опознаётся по `ZCODE_SESSION_ID` в env: движок ставит его всем
command-хукам.

`ctx:` — состояние, а не событие: оно ни с чем не сравнивается. Поэтому рядом
печатаются два СОБЫТИЯ, оба машинные и даром:

1. **смена ветки** с прошлого хода — недостающий механизм правила «новая
   проблема = новая ветка И новая сессия» (`derflow/_parallel.md`);
2. **возврат после паузы в дорогой контекст** — опасен не разрыв сам по себе,
   а разрыв в большой контекст: именно тогда на старую дорогую сессию цепляют
   новую задачу.

Прошлый ход лежит в `~/.claude/state/<session_id>.json`: ветка берётся из
файла, пауза — из его mtime. Файл на сессию, поэтому сестринские сессии не
топчут друг друга.
"""
import json, os, re, sqlite3, subprocess, sys, time
from urllib.request import pathname2url

# Хвост транскрипта; полный файл бывает сотнями МБ. Для анонсов второй полосы
# это потолок только в Claude Code (104 перехода из 137, 14.09.2026): в ZCode
# с 28.11.2026 он — запасной путь, основной — база CLI (DB_LANES). Запись
# rollout весит 130–490 КБ, в хвост влезает 8–30 записей, и первый анонс из
# него выпадает: в эпоху детектора хвост видел обоих анонсов в 5 сессиях из 56
# подходящих (вес записи и повтор ротации — замер 28.11.2026, DF-36, заметка
# 14:36 МСК; doc-10).
TAIL_BYTES = 4_000_000
WARN, LOUD = 150_000, 300_000
# Пороги ZCode (GLM-5.3, обе среды — ztui и десктоп). Лимит модели 1М, но
# правило владельца (09.11.2026) — тяжёлые сессии не таскать: со 130k агент
# ОЦЕНИВАЕТ, уведёт ли следующий ход контекст за 200k, и уведёт — предлагает
# расщепление; с 170k расщепляет сам и продолжает в новой — запас хода до 200k.
WARN_Z, LOUD_Z = 130_000, 170_000
# Вторая полоса в сессии = граница СЕССИЙ (derflow/SKILL.md). Замер 14.09.2026:
# 137 сессий со вторым анонсом потратили ПОСЛЕ него $29k из $55,7k всего счёта,
# а по полосе второго анонса разрыв восьмикратный — A $26 и D $34 за сессию
# против B $243, C $198, Dx $309, F $679. Отсюда и список исключений.
# Правило действует кроме A, D и Ops: Ops в списке решением владельца
# 28.11.2026 — деплой едет следом за сборкой, и контекст сборки нужен.
ANNOUNCE = re.compile(r"\*{0,2}Lane\s+([^\n\u2192]{1,40}?)\s*\u2192")
STAY = ("A", "D", "Ops")     # тривиальное, консультация и деплой — ЗДЕСЬ
# Событие — один ответ ассистента. Составная задача анонсируется «строкой на
# часть» (derflow/SKILL.md), и это один анонс: сессия, начатая составным
# анонсом, второй полосой не считается. Печать — первая не из STAY строка
# ВТОРОГО события (`second_lane`). Решение владельца 28.11.2026 (DF-36):
# правилом строк составной старт считался вторым анонсом и печатал на первом
# ходу (замер 28.11.2026, 16:30 МСК — doc-10, сценарий «составной анонс на
# старте»).
# ZCode: анонсы второй полосы — из базы CLI, только чтение, вся сессия без
# окна (28.11.2026, DF-36). 🔴 Оба фильтра обязательны: части инструментов
# лежат при АССИСТЕНТСКИХ сообщениях и несут шаблон «Lane <id> →» из
# прочитанного SKILL.md; рассуждения — тоже текст при ассистенте. Порядок —
# хронологический, части одного сообщения идут подряд: детектор смотрит на
# ВТОРОЕ событие.
ZCODE_DB = "~/.zcode/cli/db/db.sqlite"
DB_TIMEOUT = 0.5             # ожидание занятой базы, с — лимит хука 5 с
DB_LANES = ("select p.message_id, p.data from part p join message m on m.id = p.message_id "
            "where p.session_id = ? and json_extract(m.data, '$.role') = 'assistant' "
            "and json_extract(p.data, '$.type') = 'text' "
            "order by m.time_created, m.sequence, p.sequence")
UNREAD = object()            # сентинел «хвост ещё не читан» в main_tool()
PAUSE_SEC = 2 * 3600         # ниже — перерыв, а не возврат к отложенной задаче
STALE_SEC = 30 * 86_400      # мёртвые файлы состояния
STATE_DIR = os.path.expanduser("~/.claude/state")


def tail_lines(path):
    """Хвост транскрипта строками. Отдельно от разбора: за один вызов хука он
    нужен и контексту, и детектору анонсов — читать файл дважды незачем."""
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            if size > TAIL_BYTES:
                f.seek(size - TAIL_BYTES)
                f.readline()          # выбросить обрезанную строку
            # Режем только по "\n": splitlines() режет и по U+2028, U+2029,
            # U+0085 и разваливает запись на две неразборные половины.
            return f.read().decode("utf-8", "replace").split("\n")
    except OSError:
        return None


def lane_ids(text):
    """Все полосы одного текста, по порядку, — строки ОДНОГО события: составная
    задача анонсируется строкой на часть (derflow/SKILL.md), и это один анонс,
    а не несколько. Заглушка шаблона из пересказа канона — не полоса и события
    не создаёт: настоящая полоса начинается с буквы (28.11.2026, DF-46).

    Заглушки различаются первым знаком — он не буква: `<id>` — угловые скобки,
    `{lane}` — фигурные, `…` — многоточие; `<id>` в бэктиках, экранированных
    слэшами внутри двойных, после снятия бэктиков начинается со слэша. Все
    четыре проверку не проходят. Прежний предохранитель знал только первую:
    в живой базе 28.11.2026, 18:17 МСК, 2 печати из 114 ставили заглушку вместо
    полосы и сжигали защёлку сессии. Буква — любая: полосы пишут и «Разведка»,
    и «Критика», не только латиницей.

    Предел правила — то, что стоит перед первой буквой. Настоящая полоса в
    экранированных бэктиках (`Ops`) тоже начинается со слэша и молчит: в
    корпусе 28.11.2026 такая одна, в сабагентской сессии, печатей не трогает.
    Невидимый знак или кавычки перед полосой — тоже молчит, прежде печатала:
    в корпусе 28.11.2026 таких 0 по обоим корпусам, базе CLI и транскриптам
    Claude Code."""
    out = []
    for m in ANNOUNCE.finditer(text):
        lane = m.group(1).replace("`", "").strip(" *")
        if lane[:1].isalpha():         # заглушка шаблона — не анонс
            out.append(lane)
    return out


def lanes(lines):
    """События анонсов по порядку — список списков, строки одного ответа.
    Только ТЕКСТ ассистента: в tool_result лежит сам SKILL.md с шаблоном
    «Lane `<id> → `<agent>`» и совпал бы (урок cost.py). Сабагент отсеивается —
    его анонс не наш. Запись без анонса события не создаёт.

    Два формата транскрипта: Claude — `type:"assistant"`, текст в
    `message.content[]`; ZCode — `querySource:"main_turn"`, текст хода в
    `response.text` (историю в `request.body.messages` НЕ читать: там
    продублирован каждый прошлый анонс на каждый ход).

    Событие — один ответ: составной анонс на старте («строка на часть») второй
    полоса не делает, вторая полоса — не из STAY строка более позднего ответа
    (`second_lane`, решение владельца 28.11.2026). В Claude Code событие — одна
    запись: ответ, разнесённый по записям с анонсом в каждой, в корпусе с
    24.09 не встретился (139 записей с анонсом, 28.11.2026).

    Хвост в 4 МБ: у очень длинной сессии первый анонс может из него выпасть, и
    тогда детектор просто не сработает. Промолчать здесь дешевле, чем соврать.
    Проверка по корпусу 14.09.2026: детектор видит 104 перехода из 137 найденных
    полным проходом (76%), остальные срезал хвост. Это потолок, а не поломка —
    и потолок только Claude Code. Для ZCode с 28.11.2026 хвост — запасной путь
    (см. db_lanes): файл живой сессии в rollout удаляют чужие (медианная жизнь
    22 с — живой замер 28.11.2026: пять минут, пять сессий; doc-10), и в эпоху
    детектора хвост видел обоих анонсов в 5 сессиях из 56 подходящих (повтор
    ротации 28.11.2026, DF-36, заметка 14:36 МСК; doc-10).
    """
    out = []
    for line in lines or ():
        if "Lane" not in line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("isSidechain"):
            continue
        texts = []
        if d.get("type") == "assistant":            # Claude
            for b in (d.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "text":
                    texts.append(b.get("text") or "")
        elif d.get("querySource") == "main_turn":   # ZCode
            texts = [((d.get("response") or {}).get("text") or "")]
        event = []
        for t in texts:
            event.extend(lane_ids(t))
        if event:
            out.append(event)
    return out


def db_lanes(session):
    """События анонсов сессии из базы CLI — весь журнал, без окна; строки
    одного сообщения — одно событие, части сообщения идут подряд (`lanes`).

    `None` — база не ответила: нет файла, файл не база, в нём нет таблиц, ошибка
    запроса — или ответ пустой, сессии в базе нет (свежая до первой записи;
    контур, который пишет в другую базу). Тогда остаётся запасной путь — хвост
    rollout (`lanes`). `[]` — сессия в базе есть, анонсов нет: база авторитетна,
    на хвост не ходить.
    """
    try:
        db = sqlite3.connect("file:" + pathname2url(os.path.expanduser(ZCODE_DB))
                             + "?mode=ro", uri=True, timeout=DB_TIMEOUT)
        try:
            rows = db.execute(DB_LANES, (session,)).fetchall()
        finally:
            db.close()
    except (sqlite3.Error, OSError, ValueError):
        return None
    if not rows:
        return None
    out = []                         # [(сообщение, [полосы])]
    for mid, data in rows:
        try:
            part = json.loads(data)
            if part.get("type") == "text":
                got = lane_ids(part.get("text") or "")
            else:
                got = []
        except (ValueError, TypeError, AttributeError):
            # Страховка разбора, а не «дурная строка не стоит всей базы»: строка
            # part.data с битым JSON роняет запрос целиком — json_extract в SQL
            # даёт OperationalError: malformed JSON, db_lanes сдаёт None, и хук
            # уходит в запасной хвост. Сюда попадает то, что SQLite счёл JSON,
            # а Python — нет, а ещё целый JSON не-объект и объект с не-строчным
            # text; в живой базе недостижимо: пишет её CLI.
            continue
        if not got:
            continue
        if out and out[-1][0] == mid:
            out[-1][1].extend(got)
        else:
            out.append((mid, got))
    return [got for _, got in out]


def context_from(lines):
    for line in reversed(lines or ()):
        if '"usage"' not in line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("isSidechain"):      # сабагент держит свой контекст, не наш
            continue
        if d.get("querySource", "main_turn") != "main_turn":   # ZCode: то же
            continue
        u = (d.get("message") or {}).get("usage") or {}        # Claude
        if u:
            return (u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                    + u.get("cache_read_input_tokens", 0))
        u = (d.get("response") or {}).get("usage") or {}       # ZCode
        if u:
            # inputTokens — ПОЛНЫЙ вход хода; cache-поля — метрики попадания,
            # не слагаемые (так считает и сам ZCode — core/src/compact/manual.ts:158).
            n = u.get("inputTokens") or ((u.get("cacheReadTokens") or 0)
                                         + (u.get("cacheWriteTokens") or 0))
            if n:
                return n
    return None


def last_context(path):
    return context_from(tail_lines(path))


def current_branch(cwd):
    """Своим вызовом, а не разбором чужого вывода: в транскрипте на месте ветки
    лежит ТЕКСТ команды соседнего хука, и парсер его однажды уже съел."""
    try:
        p = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"],
                           cwd=cwd or None, capture_output=True, timeout=2)
    except (OSError, subprocess.SubprocessError):
        return None
    if p.returncode:                  # не репозиторий / нет коммитов
        return None
    return p.stdout.decode("utf-8", "replace").strip() or None


def is_zcode():
    """ZCode ставит ZCODE_SESSION_ID всем command-хукам; Claude Code — нет."""
    return bool(os.environ.get("ZCODE_SESSION_ID"))


def zcode_transcript(session):
    """Настоящий транскрипт ZCode по session_id (stdin-поле transcript_path —
    суррогат движка, см. докстринг). Нет файла — нет показания."""
    if not session:
        return ""
    p = os.path.expanduser(f"~/.zcode/cli/rollout/model-io-{session}.jsonl")
    return p if os.path.exists(p) else ""


def emit(text):
    """Вывод по контракту среды: Claude Code читает plain stdout, ZCode —
    только JSON с additionalContext, plain она молча выбрасывает."""
    if is_zcode():
        print(json.dumps({"additionalContext": text}, ensure_ascii=False))
    else:
        print(text)


def read_state(path):
    """Прошлый ход: (ветка, когда). Время — mtime файла, отдельного поля нет."""
    try:
        ts = os.path.getmtime(path)
    except OSError:
        return None, None
    try:
        with open(path) as f:
            return (json.load(f) or {}).get("branch"), ts
    except (OSError, ValueError):
        return None, ts


def write_state(path, branch, first_turn):
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        tmp = f"{path}.tmp"
        with open(tmp, "w") as f:
            json.dump({"branch": branch}, f)
        os.replace(tmp, path)         # атомарно: сестринские сессии не увидят полфайла
    except OSError:
        return
    if first_turn:                    # жатва раз за сессию, а не каждый ход
        reap(path)


def reap(keep):
    cutoff = time.time() - STALE_SEC
    try:
        names = os.listdir(STATE_DIR)
    except OSError:
        return
    for name in names:
        p = os.path.join(STATE_DIR, name)
        try:
            if p != keep and os.path.getmtime(p) < cutoff:
                os.remove(p)
        except OSError:
            pass                      # чужая сессия могла удалить его первой


def ago(sec):
    if sec < 3600:
        return f"{sec / 60:.0f}м"
    if sec < 86_400:
        return f"{sec / 3600:.0f}ч"
    return f"{sec / 86_400:.0f}д"


def loud_msg(zcode):
    """Один текст на оба входа: порог, названный дважды по-разному, — два правила."""
    hand = "~/.zcode/scripts/hand.sh" if zcode else "~/.claude/scripts/hand.sh"
    return ("‼ расщепи сессию САМ: доведи хендофф до «здесь и сейчас», позови "
            f"{hand} <каталог> [файл] и продолжай в новой сессии (derflow/_capture.md)")


def warn_msg(zcode):
    if zcode:
        # Правило владельца 09.11.2026: 130k+ — оценка и ПРЕДЛОЖЕНИЕ расщепления.
        return (" ⚠ уведёт ли следующий ход контекст за 200k? Уведёт — предложи "
                "расщепление (~/.zcode/scripts/hand.sh)")
    return " ⚠ дальше каждый ход платит за этот контекст"


def lane2_msg(lane, zcode):
    hand = "~/.zcode/scripts/hand.sh" if zcode else "~/.claude/scripts/hand.sh"
    return (f"‼ вторая полоса в сессии ({lane}) — она открывается НОВОЙ сессией: "
            f"допиши хендофф до «здесь и сейчас» и позови "
            f"{hand} <каталог> [файл] (derflow/SKILL.md)")


def claim(latch):
    """Защёлка «один раз за сессию». Гонку выигрывает тот, кто создал файл."""
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        os.close(os.open(latch, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644))
    except FileExistsError:
        return False
    except OSError:
        return True                   # защёлку не поставили — лучше дважды, чем ни разу
    return True


def head_token(lane):
    """Первый токен строки анонса — до пробела, `·`, `(` или `,`."""
    return re.split(r"[\s\u00b7(,]", lane, maxsplit=1)[0]


def second_lane(events):
    """Полоса печати — первая не из STAY строка ВТОРОГО события; `""` — печати
    нет. Сравнение ТОЧНОЕ по первому токену: `startswith` посчитал бы `Dx`
    исключением по букве D, а Dx вторым анонсом — $309 за сессию (замер
    14.09.2026 — тот же, что у STAY)."""
    events = events or []
    if len(events) < 2:
        return ""
    return next((lane for lane in events[1] if head_token(lane) not in STAY), "")


def main_tool():
    """Вход для `PostToolUse`. Печатает РОВНО ОДИН РАЗ за сессию — каждое из двух.

    🔴 Зачем отдельный вход. `UserPromptSubmit` меряет на РЕПЛИКЕ, а дорожает
    сессия на ХОДАХ. Замер 12.09.2026, `V·хвосты слияния` (82cae91b): одна
    человеческая реплика, 404 хода, контекст 55k → 488k, cache-read 113,5M —
    и метр отработал ровно один раз, на 55k. То есть он слеп именно в том
    случае, который дороже всего: в длинном автономном прогоне. Последняя треть
    ходов там стоила 48% счёта.

    Печатается один раз, а не на каждом вызове: сказать 178 раз (счёт из
    `core/skills/derflow/archive/meter-replica.md`, глава до 13.09.2026) — это
    не громче, это фон, который перестают читать. Защёлка — отдельный файл, а не
    поле в состоянии: `write_state` перезаписывает его целиком на каждой
    реплике, и поле бы стёрлось.
    """
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0
    session = payload.get("session_id")
    if not session:
        return 0
    loud_latch = os.path.join(STATE_DIR, f"{session}.loud")
    lane2_latch = os.path.join(STATE_DIR, f"{session}.lane2")
    need_loud = not os.path.exists(loud_latch)
    need_lane2 = not os.path.exists(lane2_latch)
    # Дешёвая сторона вперёд: когда обе защёлки стоят, транскрипт не читается.
    if not (need_loud or need_lane2):
        return 0
    zcode = is_zcode()
    loud = LOUD_Z if zcode else LOUD
    # Хвост читается один раз и только тому, кому нужен: контекст берёт его
    # всегда, анонсы в ZCode — лишь когда база не ответила (запасной путь).
    lines = UNREAD

    def tail():
        nonlocal lines
        if lines is UNREAD:
            lines = tail_lines(zcode_transcript(session)
                               or payload.get("transcript_path") or "")
        return lines

    out = []
    # Событие вперёд уровня: смена полосы — это ПЕРЕХОД, и он адресный,
    # тогда как «ctx: 384k» лишь состояние. Порог 300k тут сработать не успевает:
    # медиана контекста на втором анонсе — 182k, он ловит 27 сессий из 137
    # (замер 14.09.2026 — тот же, что у STAY).
    if need_lane2:
        events = db_lanes(session) if zcode else None
        if events is None:            # база не ответила — запасной путь
            events = lanes(tail())
        lane = second_lane(events)
        if lane and claim(lane2_latch):
            out.append(lane2_msg(lane, zcode))
    if need_loud:
        n = context_from(tail())
        if n and n >= loud and claim(loud_latch):
            out.append(f"ctx: {n / 1000:.0f}k {loud_msg(zcode)}")
    if out:
        emit("\n".join(out))
    return 0


def main():
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0
    zcode = is_zcode()
    session = payload.get("session_id")
    warn, loud = (WARN_Z, LOUD_Z) if zcode else (WARN, LOUD)
    n = last_context(zcode_transcript(session) or payload.get("transcript_path") or "")
    branch = current_branch(payload.get("cwd"))

    out = []
    if n:
        msg = f"ctx: {n / 1000:.0f}k"
        if n >= loud:
            msg += " " + loud_msg(zcode)
        elif n >= warn:
            msg += warn_msg(zcode)
        out.append(msg)

    if session:
        path = os.path.join(STATE_DIR, f"{session}.json")
        prev_branch, prev_ts = read_state(path)
        if prev_branch and branch and prev_branch != branch:
            out.append(f"⚠ ветка: {prev_branch} → {branch} — другая проблема? "
                       "Тогда своя сессия (derflow/_parallel.md)")
        if prev_ts and n and n >= warn and time.time() - prev_ts >= PAUSE_SEC:
            out.append(f"↩ возврат через {ago(time.time() - prev_ts)} в контекст "
                       f"{n / 1000:.0f}k — новую задачу лучше в свою сессию")
        write_state(path, branch, first_turn=prev_ts is None)

    if out:
        emit("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main_tool() if "--tool" in sys.argv else main())
