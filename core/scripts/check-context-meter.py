#!/usr/bin/env python3
"""Сторож детектора второго анонса в `hooks/context-meter.py`.

    python3 core/scripts/check-context-meter.py     # хук того же чекаута, что и стенд
    METER=/путь/к/копии python3 core/scripts/check-context-meter.py

Молчит только целиком зелёным; каждая проба печатает строку. Зовётся руками
после правки метра — бегунка тестов в этом репозитории нет.

Пробы держат три ловушки, на которых детектор ломается молча: `Dx` против `D`
(startswith посчитал бы Dx исключением по букве D, а это $309 за сессию),
анонс САБАГЕНТА (не наша полоса) и шаблон «Lane <id> → <agent>» из tool_result
— в нём лежит сам SKILL.md, и наивный греп совпадает на нём.

🔴 «Молчит» не стоит одно (25.11.2026, DF-22): на заглушке были зелёны все пять
таких проб. Каждой в том же прогоне добавлен ход контекстом 400k — хук обязан
сказать о пороге и промолчать о второй полосе.

🔴 Замеры после правки (25.11.2026, DF-22, 10 проб). Живой из ворктри — в шелле
ztui, в чистой среде и с подложенным ZCODE_SESSION_ID — ✅ 10 ❌ 0, выводы
равны. METER= заглушки — ✅ 0 ❌ 10 (до правки ✅ 5 ❌ 4). METER= хука с
выключенным детектором — ✅ 6 ❌ 4: пробы 1 и 4, защёлка и укус про файл. Мутации
копии: возвращённый путь через ~/.claude и вызов мимо H — по ✅ 9 ❌ 1, ровно
укус про файл; снятый env.pop в run() — из ztui ✅ 9 ❌ 1 (проба про порог), из
чистой среды ✅ 10 ❌ 0. Сломанный хук ворктри: из ворктри ✅ 6 ❌ 4.

🔴 Исключение Ops (28.11.2026, DF-37; 24 пробы). В конце прогона — матрица
«вторая полоса × контракт»: Ops, B, A, D, Dx, C, F в контракте Claude Code и
те же семь в контракте ZCode (вторая воронка, run_z: хук читает rollout из
подменённого HOME). Новый стенд против хука до правки — ✅ 22 ❌ 2, обе строки
Ops. После: ✅ 24 ❌ 0 в шелле ztui, в чистой среде и с подложенным
ZCODE_SESSION_ID, выводы равны. METER= заглушка — ✅ 0 ❌ 24. Мутации копии:
лишняя B в STAY — ✅ 20 ❌ 4 (№1, укус про файл, B в обоих контрактах);
исключение по любой из двух полос — ✅ 15 ❌ 9 (B, Dx, C, F в обоих контрактах
и №3: снято точное сравнение по первому токену); хук без JSON в контракте
ZCode — ✅ 17 ❌ 7 (все семь строк ZCode); детектор выключен — ✅ 12 ❌ 12.

🔴 Закалка матрицы по ревью (28.11.2026, DF-37). Строка Ops обоих контрактов —
формой шаблона канона, в бэктиках; «молчит» — подстроки «вторая полоса» нет в
выводе целиком; «печатает» — полный текст lane2_msg(). Две мутации проходили
✅ 24 ❌ 0, теперь краснят ровно свои строки: снятый replace бэктиков —
✅ 22 ❌ 2 (обе строки Ops); сокращённый текст lane2_msg() — ✅ 16 ❌ 8 (B, Dx,
C, F в обоих контрактах). У остальных мутаций числа прежние; из ворктри —
✅ 24 ❌ 0 в тех же трёх средах, выводы равны. Шесть мутаций проходят и после
— стенд их не держит: делитель только пробел (полоса со слитным `·` или `(`),
последний анонс вместо второго, сравнение без регистра, снятый strip
звёздочек, защёлка до проверки полосы, порог и вторая полоса не в одном вызове.

🔴 База CLI — основной путь анонсов в ZCode (28.11.2026, DF-36; 36 проб).
Причина редких печатей: каталог rollout — не журнал (три файла на все сессии,
медианная жизнь файла 22 с), хвост 4 МБ и один анонс на запись. Двенадцать
новых проб: две в контракте Claude Code (два анонса в одном ответе) и десять в
ZCode с ПОДДЕЛЬНОЙ базой по живой схеме — хвост срезал первый анонс, ротация,
два анонса в одном отклике, рассуждение и часть инструмента при ассистентском
сообщении, анонс сабагента (другая сессия) и три запасных пути (файл не база;
сессии в базе нет; таблиц нет). Матрица ZCode ходит запасным путём: файла базы
в ZHOME нет. До правки (копия хука d96ea0b) — ✅ 32 ❌ 4: два анонса в одном
отклике в обоих контрактах, хвост, ротация. После — ✅ 36 ❌ 0 в шелле ztui, в
чистой среде и с подложенным ZCODE_SESSION_ID, выводы равны. METER= заглушка —
✅ 0 ❌ 36. Мутации копии, красны ровно свои строки: db_lanes всегда None —
✅ 33 ❌ 3 (хвост, ротация, два анонса в отклике); finditer → первый — ✅ 34
❌ 2 (два анонса, оба контракта); сняты оба фильтра типа — ✅ 35 ❌ 1
(рассуждение и инструмент); ошибка базы → [] вместо None — ✅ 30 ❌ 6 (файл не
база, нет таблиц и четыре строки печати матрицы ZCode — они идут запасным
путём); пустой ответ → [] — ✅ 35 ❌ 1 (сессии в базе нет); фильтр сессии снят
— ✅ 34 ❌ 2 (анонс сабагента, сессии в базе нет); Ops выведена из STAY —
✅ 33 ❌ 3; A выведена из STAY — ✅ 31 ❌ 5.
📏 Урок первой редакции: «s» ложилось в базу буквально, а хук спрашивал
t-db<N> — на правленом хуке красны были те же три пробы. Красный стенд на
правленом продукте — сначала проверить, что стенд подложил то, о чём спрашивает.
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

# 🔴 Испытываемый файл — ИЗ СВОЕГО ЧЕКАУТА: от __file__ физическим путём; хук
# лежит уровнем выше (стенд — в core/scripts, хук — в core/hooks). METER=
# подменяет его копией. Прежний путь, ~/.claude/hooks/context-meter.py, — симлинк
# на КОРЕНЬ: стенд, пущенный из ворктри, гонял живой хук корня, был зелёным на
# любой правке ворктри и молчал о ней (25.11.2026, DF-22).
HERE = os.path.dirname(os.path.realpath(__file__))
OWN = os.path.join(os.path.dirname(HERE), "hooks", "context-meter.py")
H = os.environ.get("METER") or OWN
NAMED = "METER" in os.environ
SD = os.path.expanduser("~/.claude/state")

# 🔴 Статическая половина укуса про файл — стенд читает свой текст без
# комментариев: каждое упоминание интерпретатора в списке (`sys.executable`,
# `"python3"`) ведёт сразу на H либо на опцию — программа не из файла ("-", "-c").
# Сравнить H с его же определением — тавтология: вызов мимо переменной оставил
# бы живую половину зелёной, а первая строка называла бы «свой» файл. Пределы:
# строковая форма запуска и список, собранный раньше вызова, не видны; текст
# внутри строк читается как код — ложное красное громкое.
def bypass():
    with open(os.path.realpath(__file__), encoding="utf-8") as f:
        code = "\n".join(line.split("#", 1)[0] for line in f)
    for m in re.finditer(r'''(sys\.executable|["']python3?["'])(\s*,\s*([^\s,\]\)]+))?''', code):
        arg = m.group(3)
        if arg is None or (arg != "H" and not arg.startswith("-")):
            return f"запуск мимо переменной пути: {m.group(0).strip()}"
    return ""
byp = bypass()

# Первая строка прогона: по одному логу видно, какой файл и в каком чекауте
# проверен. Без METER= это файл того же чекаута, что и стенд, с METER= — копия.
print(f"испытываемый файл: {H} — {'по METER=' if NAMED else 'тот же чекаут, что и стенд'}\n")

ok = True; good_n = 0; bad_n = 0
def judge(name, good):
    global ok, good_n, bad_n
    if not good: ok = False
    good_n += good; bad_n += not good
    print(f"  {'✅' if good else '❌'} {name}")

def turn(text=None, usage=None, sidechain=False, role="assistant"):
    rec = {"type": role, "isSidechain": sidechain,
           "message": {"model": "claude-opus-5", "content": [], "usage": usage or {}}}
    if text: rec["message"]["content"] = [{"type": "text", "text": text}]
    return json.dumps(rec, ensure_ascii=False)

def run(records, sid):
    fd, path = tempfile.mkstemp(suffix=".jsonl"); os.close(fd)
    open(path, "w", encoding="utf-8").write("\n".join(records) + "\n")
    # ZCODE_SESSION_ID снимается при каждом запуске: по нему хук переходит на
    # контракт ZCode — JSON и пороги 130k/170k. Для хука правильно, для стенда —
    # чужой приказ: проба про порог написана про контракт Claude Code (300k).
    env = dict(os.environ); env.pop("ZCODE_SESSION_ID", None)
    p = subprocess.run([sys.executable, H, "--tool"], input=json.dumps(
        {"session_id": sid, "transcript_path": path, "cwd": "/tmp"}),
        capture_output=True, text=True, env=env)
    os.unlink(path)
    return p.stdout.strip()

def unhook(sid):   # защёлки пробы — в живом ~/.claude/state, снимаются до и после
    for suf in (".loud", ".lane2"):
        f = os.path.join(SD, sid + suf)
        if os.path.exists(f): os.unlink(f)

U = {"input_tokens": 10, "cache_read_input_tokens": 50_000}
LOUD = {"input_tokens": 10, "cache_read_input_tokens": 400_000}   # выше 300k обоих контрактов
SPEAK = "вторая полоса"
cases = [
 ("две полосы, вторая B — стреляет",
  [turn("Lane Dx → debugging — потому что", U), turn("Lane B → сам — потому что", U)], True),
 ("две полосы, вторая A — молчит",
  [turn("Lane Dx → debugging — потому что", U), turn("Lane A → сам — потому что", U)], False),
 ("две полосы, вторая D · консультация — молчит",
  [turn("Lane Dx → x — потому что", U), turn("Lane D · консультация → system-architect — потому что", U)], False),
 ("две полосы, вторая Dx — СТРЕЛЯЕТ (не путать с D)",
  [turn("Lane B → сам — потому что", U), turn("Lane Dx · диагностика → x — потому что", U)], True),
 ("одна полоса — молчит",
  [turn("Lane C → openspec — потому что", U)], False),
 ("вторая полоса у САБАГЕНТА — молчит",
  [turn("Lane C → openspec — потому что", U),
   turn("Lane B → сам — потому что", U, sidechain=True)], False),
 ("шаблон из tool_result не считается",
  [turn("Lane C → openspec — потому что", U),
   json.dumps({"type":"user","message":{"content":[{"type":"tool_result",
     "content":"> **Lane `<id>` → `<agent/skill>` — потому что**"}]}}, ensure_ascii=False)], False),
 # 🔴 Два анонса в ОДНОМ ответе (28.11.2026, DF-36): составная задача
 # анонсируется строкой на часть, а поиск с `break` брал с записи первый —
 # вторая полоса не видна была никогда. Тот же код — в контракте ZCode, №4–5.
 ("два анонса в одном ответе, второй B — стреляет",
  [turn("Lane C → openspec — потому что\n\nLane B → сам — потому что", U)], True),
 ("те же два анонса, вторая A — молчит",
  [turn("Lane C → openspec — потому что\n\nLane A → сам — потому что", U)], False),
]
sids = []
for n, (name, recs, expect) in enumerate(cases):
    sid = "t-" + name[:8].replace(" ", ""); sids.append(sid)
    unhook(sid)
    # «Молчит» — с положительной половиной: тот же прогон говорит о пороге.
    out = run(recs if expect else recs + [turn("что-то", LOUD)], sid)
    got = SPEAK in out
    judge(name, got == expect and (expect or "‼ расщепи сессию САМ" in out))
    if n == 0: first = got

# 🔴 Какой файл здесь проверяется. Из ворктри стенд гонял живой хук КОРНЯ и был
# зелёным на любой правке ворктри (25.11.2026, DF-22). Живая половина: путь —
# файл своего чекаута либо назван METER=, и он же дал первый выстрел — заглушке
# здесь зеленеть нечего. Статическая — у определения H: вызов мимо переменной
# виден только по тексту стенда.
if first and not byp and (NAMED or H == OWN):
    judge("🔴 испытываемый файл — тот же чекаут, что и стенд (или назван METER=), и он же дал первый выстрел", True)
else:
    print(f"  ❌ 🔴 испытываемый файл: {H} — вне своего чекаута, запуск мимо переменной пути или первый выстрел не получен"
          f"{'; ' + byp if byp else ''}")
    ok = False; bad_n += 1

# защёлка: второй вызов молчит
sid = "t-latch"; unhook(sid)
recs = [turn("Lane Dx → x — потому что", U), turn("Lane C → openspec — потому что", U)]
a, b = run(recs, sid), run(recs, sid)
judge("защёлка: печатает один раз за сессию", SPEAK in a and b == "")

# громкий порог по-прежнему работает — и в контракте Claude Code: вывод зовёт
# ~/.claude/scripts/hand.sh, и ни одна строка не начинается с «{» (JSON —
# контракт ZCode, в него хук переходит по ZCODE_SESSION_ID).
sid = "t-loud"; unhook(sid)
out = run([turn("что-то", LOUD)], sid)
judge("порог 300k не сломан, вывод — контракт Claude Code",
      "‼ расщепи сессию САМ" in out and ".claude/scripts/hand.sh" in out
      and not any(line.startswith("{") for line in out.splitlines()))

# 🔴 Матрица «вторая полоса × контракт» (28.11.2026, DF-37). Исключение Ops —
# решение владельца: деплой едет следом за сборкой, и контекст сборки нужен.
# Каждое «молчит» стоит рядом с парным «B — печатает» и с ходом контекстом 400k.
# До правки хук гонялся только в контракте Claude Code: run() снимает
# ZCODE_SESSION_ID, а в контракте ZCode хук читает не transcript_path, а
# ~/.zcode/cli/rollout/model-io-<session_id>.jsonl. Подложить свой файл в живой
# rollout — засорить чужие замеры, поэтому дочернему процессу подменяется HOME:
# и rollout, и защёлки ложатся во временную папку. Запись — формата ZCode:
# querySource main_turn, текст хода в response.text, контекст в
# response.usage.inputTokens.
def zturn(text=None, usage=None):
    rec = {"querySource": "main_turn",
           "response": {"text": text or "", "usage": usage or {}}}
    return json.dumps(rec, ensure_ascii=False)

def run_z(records, sid):
    d = os.path.join(ZHOME, ".zcode", "cli", "rollout"); os.makedirs(d, exist_ok=True)
    if records is not None:     # None — файла сессии в rollout нет: его удалила ротация
        open(os.path.join(d, f"model-io-{sid}.jsonl"), "w", encoding="utf-8").write(
            "\n".join(records) + "\n")
    env = dict(os.environ, HOME=ZHOME, ZCODE_SESSION_ID=sid)
    p = subprocess.run([sys.executable, H, "--tool"], input=json.dumps(
        {"session_id": sid, "cwd": "/tmp"}), capture_output=True, text=True, env=env)
    return p.stdout.strip()

def zctx(out):
    """Текст из JSON-строки контракта ZCode; не JSON — пусто, и проба краснеет."""
    try:
        return json.loads(out)["additionalContext"]
    except (ValueError, KeyError, TypeError):
        return ""

# Исключение смотрит только на ВТОРУЮ полосу, поэтому первая в матрице — Ops
# всюду, кроме строки самой Ops: «Ops, затем B» обязано печатать.
# Строка Ops — формой шаблона канона, в бэктиках (`SKILL.md`: «Lane `<id>` → …»):
# хук снимает бэктики отдельным replace, а голое слово эту ветку не проверяет —
# мутант без replace проходил ✅ 24 ❌ 0. Остальные строки — голым словом, как
# пишет большинство сессий. Элементы строки: написание в анонсе, полоса,
# которую называет печать, печатает ли.
LANES = (("`Ops`", "Ops", False), ("B", "B", True), ("A", "A", False),
         ("D · консультация", "D", False), ("Dx", "Dx", True), ("C", "C", True),
         ("F", "F", True))
UZ, LOUDZ = {"inputTokens": 50_010}, {"inputTokens": 400_000}
ZHOME = tempfile.mkdtemp(prefix="ctxmeter-zcode-")
mx_sids = []

def want(lane, hand):
    """Полный текст lane2_msg() — по памяти стенда, не из хука: сокращённый или
    переписанный текст печати обязан покраснеть, иначе «текст тот же» не держит
    ни одна проба."""
    return (f"‼ {SPEAK} в сессии ({lane}) — она открывается НОВОЙ сессией: "
            f"допиши хендофф до «здесь и сейчас» и позови ~/{hand} <каталог> [файл] "
            f"(derflow/SKILL.md)")

try:
    for contract in ("Claude Code", "ZCode"):
        hand = ".zcode/scripts/hand.sh" if contract == "ZCode" else ".claude/scripts/hand.sh"
        for form, lane, speak in LANES:
            first = "Dx" if lane == "Ops" else "Ops"
            sid = "t-mx-" + lane.lower()
            if contract == "ZCode":
                recs = [zturn(f"Lane {first} → x — потому что", UZ),
                        zturn(f"Lane {form} → x — потому что", UZ)]
                out = zctx(run_z(recs + ([] if speak else [zturn("что-то", LOUDZ)]), sid + "-z"))
            else:
                recs = [turn(f"Lane {first} → x — потому что", U),
                        turn(f"Lane {form} → x — потому что", U)]
                mx_sids.append(sid); unhook(sid)
                out = run(recs + ([] if speak else [turn("что-то", LOUD)]), sid)
            # «Печатает» — полный текст lane2_msg(). «Молчит» — подстроки
            # «вторая полоса» в выводе нет целиком, а не только с этой полосой
            # в скобках: печать с другой полосой в скобках — тоже печать.
            got = want(lane, hand) in out
            judge(f"{contract}: вторая полоса {form} — "
                  f"{'печатает' if speak else 'молчит, о пороге сказано'}",
                  (got if speak else SPEAK not in out) and hand in out
                  and (speak or "‼ расщепи сессию САМ" in out))

    # 🔴 ZCode: анонсы из базы CLI, хвост rollout — запасной путь (28.11.2026,
    # DF-36). Причина редких печатей: каталог rollout — не журнал. Писатель держит
    # три файла на все сессии сразу, файл живой сессии удаляют чужие (медианная
    # жизнь 22 с), и окно детектора — записи с последнего заведения файла. База
    # здесь поддельная, по живой схеме: роль — в `message.data`, тип части и
    # текст — в `part.data`; живую читать нельзя — чужие замеры. До правки
    # красны ровно №1 (хвост), №3 (ротация), №4 (два анонса в одном отклике).
    GARBAGE, EMPTY = object(), object()      # файл не база; база без таблиц
    DB_SCHEMA = """create table session (id text primary key, parent_id text);
create table message (id text primary key,
  session_id text not null references session(id) on delete cascade,
  time_created integer not null, time_updated integer not null,
  data text not null, sequence integer);
create table part (id text primary key,
  message_id text not null references message(id) on delete cascade,
  session_id text not null, time_created integer not null,
  time_updated integer not null, data text not null, sequence integer);
create index part_session_idx on part(session_id);
create index message_session_sequence_idx on message(session_id, sequence, time_created, id);
"""

    def run_db(rows, records, sid):
        """rows — (сессия, роль, тип части, текст[, № сообщения]): «s» — сама
        сессия, пятый элемент прилепляет часть к чужому сообщению. Запуск —
        тот же, что в матрице: HOME подменён, база ложится в ZHOME."""
        d = os.path.join(ZHOME, ".zcode", "cli", "db"); os.makedirs(d, exist_ok=True)
        path = os.path.join(d, "db.sqlite")
        if os.path.exists(path): os.unlink(path)
        if rows is GARBAGE:
            open(path, "wb").write(b"not a database\n" * 64)
        else:
            db = sqlite3.connect(path)
            if rows is not EMPTY:
                db.executescript(DB_SCHEMA)
                made = set()
                for i, (who, role, kind, text, *at) in enumerate(rows):
                    ses = sid if who == "s" else who             # «s» — сама сессия
                    key = at[0] if at else i                     # № сообщения
                    if key not in made:
                        made.add(key)
                        db.execute("insert or ignore into session values (?, ?)",
                                   (ses, None if who == "s" else sid))
                        db.execute("insert into message values (?, ?, ?, ?, ?, ?)",
                                   (f"m{key}", ses, key, key, json.dumps({"role": role}), 0))
                    data = ({"type": "tool", "tool": "Read", "callID": f"call{i}",
                             "state": {"status": "completed", "output": text}}
                            if kind == "tool" else {"type": kind, "text": text})
                    db.execute("insert into part values (?, ?, ?, ?, ?, ?, ?)", (
                        f"p{i}", f"m{key}", ses, key, key,
                        json.dumps(data, ensure_ascii=False), i))
            db.commit(); db.close()
        return run_z(records, sid)

    PAD = zturn("набивка" * 60_000, UZ)      # тяжёлая базовая запись, как в автономном прогоне
    def row(text, *more): return ("s", "assistant", "text", text, *more)
    both = [zturn("Lane B → сам — потому что", UZ), zturn("Lane C → openspec — потому что", UZ)]
    # Элементы строки: что случилось, ряды базы, записи rollout (None — файла
    # нет), полоса печати, печатает ли.
    db_cases = [
     ("хвост 4 МБ срезал первый анонс — база видит оба, вторая B — печатает",
      [row("Lane Dx → x — потому что"), row("Lane B → сам — потому что")],
      [zturn("Lane Dx → x — потому что", UZ)] + [PAD] * 6 + [zturn("Lane B → сам — потому что", UZ)],
      "B", True),
     ("то же, вторая Ops — молчит, о пороге сказано",
      [row("Lane B → сам — потому что"), row("Lane Ops → x — потому что")],
      [zturn("Lane B → сам — потому что", UZ)] + [PAD] * 6
      + [zturn("Lane Ops → x — потому что", UZ), zturn("что-то", LOUDZ)], "Ops", False),
     ("ротация: файла сессии в rollout нет — база видит оба, вторая C — печатает",
      [row("Lane B → сам — потому что"), row("Lane C → openspec — потому что")], None, "C", True),
     ("два анонса в одном отклике, вторая F — печатает",
      [row("Lane B → сам — потому что\n\nLane F → x — потому что")], None, "F", True),
     ("то же, вторая A — молчит, о пороге сказано",
      [row("Lane B → сам — потому что\n\nLane A → x — потому что")], [zturn("что-то", LOUDZ)],
      "A", False),
     ("рассуждение и часть инструмента при том же сообщении — не анонс: молчит, о пороге сказано",
      [row("Lane B → сам — потому что"),
       ("s", "assistant", "reasoning", "Lane C → openspec — потому что", 0),
       ("s", "assistant", "tool", "> **Lane `<id>` → `<agent/skill>` — потому что**", 0)],
      [zturn("что-то", LOUDZ)], None, False),
     ("анонс САБАГЕНТА — другая сессия в базе: молчит, о пороге сказано",
      [row("Lane B → сам — потому что"),
       ("sub", "assistant", "text", "Lane C → openspec — потому что")],
      [zturn("что-то", LOUDZ)], None, False),
     ("запасной путь: файл базы — не база, анонсы из хвоста — печатает", GARBAGE, both, "C", True),
     ("запасной путь: этой сессии в базе нет, анонсы из хвоста — печатает",
      [("other", "assistant", "text", "Lane Z → x — потому что")], both, "C", True),
     ("запасной путь: в базе нет таблиц, анонсы из хвоста — печатает", EMPTY, both, "C", True),
    ]
    for n, (name, rows, records, lane, speak) in enumerate(db_cases, 1):
        out = zctx(run_db(rows, records, f"t-db{n}"))
        judge(f"ZCode, база: {name}",
              (want(lane, ".zcode/scripts/hand.sh") in out if speak else SPEAK not in out)
              and (speak or "‼ расщепи сессию САМ" in out))
finally:
    shutil.rmtree(ZHOME, ignore_errors=True)

for sid in sids + ["t-latch", "t-loud"] + mx_sids: unhook(sid)
print(f"\nитог: ✅ {good_n} ❌ {bad_n}")
sys.exit(0 if ok else 1)
