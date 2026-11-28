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
📏 Числа блока выше сняты стендом на правиле строк (36 проб): составной анонс
на старте считался второй полосой и печатал. Нынешние — в следующем блоке.

🔴 Правило ответов (28.11.2026, DF-36, решение владельца; 37 проб). Составной
анонс — «строка на часть» — одно событие: сессия, начатая составным анонсом, о
второй полосе молчит; печать — первая не из `STAY` строка ВТОРОГО события.
Пробы «два анонса в одном ответе» перевёрнуты (№8, №9, №30, №31), добавлена
№37 — первая не из `STAY` строка составного ответа. №32 перестроена:
рассуждение и часть инструмента — при сообщении без анонса; прежде они лежали
при сообщении с анонсом, и правилом строк снятые фильтры читали рассуждение
вторым анонсом — правилом ответов строки одного сообщения событие одно, и
проба перестала бы краснеть. Хук ветки на правиле строк против этого стенда —
✅ 33 ❌ 4 (№8, №9, №30, №31); этот стенд до переворота против нового хука —
✅ 34 ❌ 2 (№8, №30). После — ✅ 37 ❌ 0 в шелле ztui, в чистой среде и с
подложенным ZCODE_SESSION_ID, выводы равны. METER= заглушка — ✅ 0 ❌ 37.
Хук до правки чтения (копия d96ea0b) — ✅ 32 ❌ 5 (№9, №27, №29, №31, №37).
Мутации копии, красны ровно свои строки: события → строки — ✅ 33 ❌ 4 (№8,
№9, №30, №31); последняя не из STAY строка вместо первой — ✅ 36 ❌ 1 (№37);
только первая строка события — ✅ 35 ❌ 2 (№9, №31); группировка по сообщению
снята — ✅ 36 ❌ 1 (№30). Прежние восемь на этом стенде: db_lanes всегда None
— ✅ 33 ❌ 4 (№27, №29, №31, №37); finditer → первый анонс — ✅ 35 ❌ 2 (№9,
№31); сняты оба фильтра типа — ✅ 36 ❌ 1 (№32); ошибка базы → [] вместо None
— ✅ 31 ❌ 6 (№21, №24–№26, №34, №36); пустой ответ → [] — ✅ 36 ❌ 1 (№35);
фильтр сессии снят — ✅ 35 ❌ 2 (№33, №35); Ops выведена из STAY — ✅ 34 ❌ 3
(№13, №20, №28); A выведена из STAY — ✅ 34 ❌ 3 (№2, №15, №22).

🔴 Закалка по шести мутациям критика DF-37 (28.11.2026, DF-40; 49 проб). Шесть
мутаций из блока «Закалка матрицы» проходили стенд на 37 проб, каждая
✅ 37 ❌ 0; теперь каждая ✅ 47 ❌ 2, красны ровно свои строки: делитель только
пробел — №40, №43; последний анонс вместо второго — №38, №39; сравнение без
регистра — №41, №44; снятый strip звёздочек — №42, №45; защёлка до проверки
полосы — №46, №47; порог и вторая полоса не в одном вызове — №48, №49.
№1–№37 не сдвинуты. Новые пробы: №38, №39 — третий анонс не считается (обе
воронки, вторая A — молчит); №40–№45 — три строки матрицы в обоих контрактах:
`Ops·деплой` — молчит, `ops` — печатает, `**Ops**` — молчит; №46, №47 — защёлка
только с печатью: вызов до второго анонса молчит и не защёлкивает, следующий
печатает; №48, №49 — вторая полоса B и порог в одном вызове — печатаются оба.
METER= заглушка — ✅ 0 ❌ 49. Живой из ворктри — ✅ 49 ❌ 0 в шелле ztui, в чистой
среде и с подложенным ZCODE_SESSION_ID, выводы равны.

🔴 Обрыв прогона (28.11.2026, DF-40). Прежде `run()` и финальный unhook стояли
вне try/finally, SIGTERM убивал процесс без уборки. Шестнадцать обрывов — SIGINT
и SIGTERM, задержка 0,15–1,5 с, на каждый прогон свой HOME и TMPDIR: было 16 из
16 с остатком (138 защёлок, 16 временных файлов), стало 0 из 16. С настоящим
HOME — тоже 0 из 16, t-* в живом state до и после — ноль. Повтор в доме обрыва
(оба сигнала, 0,5 и 1,0 с) — ✅ 49 ❌ 0. Теперь весь прогон — в одном
`try/finally`: `cleanup()` снимает защёлки имён `sids + FIXED + mx_sids` и всё
заведённое под тегом `ctxmeter-<pid>-` во временном каталоге (в нём и
подменённый дом ZCode); SIGTERM переведён в SystemExit — уходит в тот же
finally (rc 143, а не −15).

🔴 Второй сигнал обрывает уборку (28.11.2026, DF-40). Два SIGTERM подряд, второй
через 1,0–2,0 мс после первого, оставляли защёлки: обработчик второго исполнялся
на пороге `cleanup()` — до её первой строки — и пропускал её целиком.
Тот же разворот, 48 обрывов (задержка 0,3–1,3 с, на каждый свой HOME и TMPDIR):
было 15 из 48 с остатком (46 защёлок, 14 временных файлов); игнорирование
SIGTERM внутри `cleanup()` дало 2 из 48 (18 защёлок, 1 временный) — сигнал,
пришедший раньше её первой строки, всё равно исполнял обработчик. Теперь
обработчик первым действием игнорирует оба сигнала: 0 из 48 — промежуток здесь
шире, 0,6–2,0 мс, — второй сигнал послан во всех 48. Там же: промежуток 0,4–2,4
мс — 0 из 36; двойной SIGINT (0,8–2,0 мс) — 0 из 16; SIGTERM, затем SIGINT, и
наоборот (0,6–1,6 мс) — по 0 из 15; промежуток 2–10 мс — по 0 из 16. Контроль
тем же инструментом на стенде до правки — 16 из 48. Сигнал, приходящий внутрь
обработчика, до игнорирования, уборку не рвёт: копия стенда с сигналом самому
себе на входе обработчика, между `signal.signal` и после них — 0 из 560. Теперь
SIGINT стоит на том же обработчике, что и SIGTERM: оба уходят в SystemExit(128 +
номер) — rc 130 и 143; прежде SIGINT выходил с rc −2, а SIGTERM, пришедший после
уборки, во время финализации интерпретатора, убивал процесс (rc −15, 5 из 16 при
промежутке 2–10 мс).
"""
import glob, json, os, re, shutil, signal, sqlite3, subprocess, sys, tempfile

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

# 🔴 Всё, что прогон заводит во временном каталоге, — под тегом этого процесса:
# уборка в finally находит файлы по тегу, даже если сигнал пришёл между созданием
# файла и первым вызовом хука. Имена сессий — под ними стенд подаёт хуку
# фиктивные сессии; их защёлки уборка снимает.
TAG = f"ctxmeter-{os.getpid()}-"
sids, mx_sids = [], []
FIXED = ["t-latch", "t-loud", "t-third", "t-claim", "t-both"]
ZHOME = None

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
    fd, path = tempfile.mkstemp(prefix=TAG, suffix=".jsonl"); os.close(fd)
    try:
        open(path, "w", encoding="utf-8").write("\n".join(records) + "\n")
        # ZCODE_SESSION_ID снимается при каждом запуске: по нему хук переходит на
        # контракт ZCode — JSON и пороги 130k/170k. Для хука правильно, для стенда —
        # чужой приказ: проба про порог написана про контракт Claude Code (300k).
        env = dict(os.environ); env.pop("ZCODE_SESSION_ID", None)
        p = subprocess.run([sys.executable, H, "--tool"], input=json.dumps(
            {"session_id": sid, "transcript_path": path, "cwd": "/tmp"}),
            capture_output=True, text=True, env=env)
    finally:
        os.unlink(path)
    return p.stdout.strip()

def unhook(sid):   # защёлки пробы — в живом ~/.claude/state, снимаются до и после
    # Ошибка снятия — файл уже снял параллельный прогон с тем же именем, отказ
    # файловой системы — не обрывает уборку: остальные защёлки и временные файлы
    # снимаются всё равно (ревью DF-40: прежде первый же OSError оставлял их).
    for suf in (".loud", ".lane2"):
        try: os.unlink(os.path.join(SD, sid + suf))
        except OSError: pass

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
 # 🔴 Составной анонс — ОДНО событие (28.11.2026, DF-36; решение владельца о
 # составном анонсе): задача анонсируется строкой на часть, и на старте сессии
 # это не вторая полоса. Печать — первая не-STAY строка ВТОРОГО события: во
 # втором ответе `D` пропускается, печатается `B`. До правки чтения поиск с
 # `break` брал с записи первый анонс. Тот же код — в контракте ZCode, №30,
 # №31, №37.
 ("два анонса в одном ответе на старте, второй B — молчит",
  [turn("Lane C → openspec — потому что\n\nLane B → сам — потому что", U)], False),
 ("позже один ответ объявляет D и B — стреляет",
  [turn("Lane Dx → debugging — потому что", U),
   turn("Lane D · консультация → system-architect — потому что\n\nLane B → сам — потому что", U)], True),
]

# 🔴 Обрыв прогона (28.11.2026, DF-40). Прежде `run()` и финальный `unhook` стояли
# вне `try/finally`: SIGINT через 0,55 с оставлял в живом ~/.claude/state 14
# защёлок, SIGTERM — то же и каталог временного дома. Теперь весь прогон — в
# одном `try/finally`. SIGTERM по умолчанию убивает процесс без finally, SIGINT
# бросал KeyboardInterrupt: оба стоят на `terminate` и уходят в SystemExit.
def cleanup():
    """Снимает защёлки имён, которые стенд подаёт хуку (контракт Claude Code
    пишет их в живой ~/.claude/state), и всё заведённое этим процессом во
    временном каталоге — по тегу с pid. Оба сигнала здесь игнорируются, чтобы
    сигнал, пришедший во время уборки, не прервал её."""
    for sig in (signal.SIGINT, signal.SIGTERM):   # после сигнала их игнорирует terminate;
        signal.signal(sig, signal.SIG_IGN)        # здесь — для любого иного исключения
    for sid in sids + FIXED + mx_sids:
        unhook(sid)
    for p in glob.glob(os.path.join(tempfile.gettempdir(), TAG + "*")):
        if os.path.isdir(p):
            shutil.rmtree(p, ignore_errors=True)
        else:
            try: os.unlink(p)
            except OSError: pass


def terminate(signum, frame):
    """SIGINT и SIGTERM: оба сигнала с этого мгновения проигнорированы — это
    первое действие, — затем SystemExit с кодом 128 + номер сигнала.
    Игнорировать из уборки поздно: второй сигнал, уже ждущий к её порогу,
    исполняет обработчик до первой строки уборки и пропускает её целиком."""
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, signal.SIG_IGN)
    raise SystemExit(128 + signum)


signal.signal(signal.SIGTERM, terminate)
signal.signal(signal.SIGINT, terminate)
try:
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
    ZHOME = tempfile.mkdtemp(prefix=TAG + "zcode-")

    def want(lane, hand):
        """Полный текст lane2_msg() — по памяти стенда, не из хука: сокращённый или
        переписанный текст печати обязан покраснеть, иначе «текст тот же» не держит
        ни одна проба."""
        return (f"‼ {SPEAK} в сессии ({lane}) — она открывается НОВОЙ сессией: "
                f"допиши хендофф до «здесь и сейчас» и позови ~/{hand} <каталог> [файл] "
                f"(derflow/SKILL.md)")

    def matrix(rows, tag):
        """Строки «вторая полоса × контракт»: обе воронки, печатает или молчит.
        tag — в имени сессии: у строк закалки (DF-40) своё, защёлки не пересекаются."""
        for contract in ("Claude Code", "ZCode"):
            hand = ".zcode/scripts/hand.sh" if contract == "ZCode" else ".claude/scripts/hand.sh"
            for n, (form, lane, speak) in enumerate(rows):
                first = "Dx" if lane == "Ops" else "Ops"
                sid = f"t-mx{tag}-{n}{lane.lower()}"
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

    matrix(LANES, "")

    # 🔴 ZCode: анонсы из базы CLI, хвост rollout — запасной путь (28.11.2026,
    # DF-36). Причина редких печатей: каталог rollout — не журнал. Писатель держит
    # три файла на все сессии сразу, файл живой сессии удаляют чужие (медианная
    # жизнь 22 с), и окно детектора — записи с последнего заведения файла. База
    # здесь поддельная, по живой схеме: роль — в `message.data`, тип части и
    # текст — в `part.data`; живую читать нельзя — чужие замеры. До правки
    # чтения (копия d96ea0b) красны №1 (хвост), №3 (ротация), №5 и №11 —
    # составной ответ позже: хвоста нет; хук на правиле строк — №4 и №5.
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
     # 🔴 Составной анонс — одно событие (решение владельца 28.11.2026): на
     # старте молчит, даже когда вторая строка не из STAY; позже печатает первую
     # не из STAY строку. Обе строки №4 — две текстовые части одного сообщения:
     # группировку по сообщению держит эта проба.
     ("два анонса в одном сообщении на старте, вторая F — молчит, о пороге сказано",
      [row("Lane B → сам — потому что"),
       ("s", "assistant", "text", "Lane F → x — потому что", 0)],
      [zturn("что-то", LOUDZ)], None, False),
     ("позже одно сообщение объявляет D и B — печатает B",
      [row("Lane C → openspec — потому что"),
       row("Lane D · консультация → x — потому что\n\nLane B → сам — потому что")], None, "B", True),
     ("рассуждение и часть инструмента при сообщении без анонса — не анонс: молчит, о пороге сказано",
      [row("Lane B → сам — потому что"),
       ("s", "assistant", "reasoning", "Lane C → openspec — потому что"),
       ("s", "assistant", "tool", "> **Lane `<id>` → `<agent/skill>` — потому что**", 1)],
      [zturn("что-то", LOUDZ)], None, False),
     ("анонс САБАГЕНТА — другая сессия в базе: молчит, о пороге сказано",
      [row("Lane B → сам — потому что"),
       ("sub", "assistant", "text", "Lane C → openspec — потому что")],
      [zturn("что-то", LOUDZ)], None, False),
     ("запасной путь: файл базы — не база, анонсы из хвоста — печатает", GARBAGE, both, "C", True),
     ("запасной путь: этой сессии в базе нет, анонсы из хвоста — печатает",
      [("other", "assistant", "text", "Lane Z → x — потому что")], both, "C", True),
     ("запасной путь: в базе нет таблиц, анонсы из хвоста — печатает", EMPTY, both, "C", True),
     ("позже одно сообщение объявляет C и F — печатает C, первую не из STAY",
      [row("Lane B → сам — потому что"), row("Lane C → openspec — потому что"),
       ("s", "assistant", "text", "Lane F → x — потому что", 1)], None, "C", True),
    ]
    for n, (name, rows, records, lane, speak) in enumerate(db_cases, 1):
        out = zctx(run_db(rows, records, f"t-db{n}"))
        judge(f"ZCode, база: {name}",
              (want(lane, ".zcode/scripts/hand.sh") in out if speak else SPEAK not in out)
              and (speak or "‼ расщепи сессию САМ" in out))


    # 🔴 Закалка по шести мутациям критика DF-37 (28.11.2026, DF-40; №38–№49).
    # На стенде 37 проб каждая проходила ✅ 37 ❌ 0; прежние пробы не тронуты.
    # Одиночному вызову не видны две: хук звался раз на сессию, с историей
    # целиком, а в живой сессии он зовётся на каждом ходу, и второй анонс
    # приходит позже (№46–№49). Остальные четыре — третий анонс и написания,
    # которых в матрице не было.
    # Третий анонс — не вторая полоса: детектор смотрит на второе событие, предел
    # правила описан в doc-10 (решение DF-37, Н4). Мутант «последний анонс вместо
    # второго» печатал B.
    sid = "t-third"; unhook(sid)
    out = run([turn("Lane Dx → x — потому что", U), turn("Lane A → сам — потому что", U),
               turn("Lane B → сам — потому что", U), turn("что-то", LOUD)], sid)
    judge("третий анонс не считается: вторая A — молчит, о пороге сказано",
          SPEAK not in out and "‼ расщепи сессию САМ" in out)
    out = zctx(run_db([row("Lane Dx → x — потому что"), row("Lane A → сам — потому что"),
                       row("Lane B → сам — потому что")], [zturn("что-то", LOUDZ)], "t-db-third"))
    judge("ZCode, база: третий анонс не считается: вторая A — молчит, о пороге сказано",
          SPEAK not in out and "‼ расщепи сессию САМ" in out)
    # Строки матрицы: делитель — `·` слитно с полосой, первый токен `Ops`, молчит
    # (мутант «делитель только пробел» печатал `Ops·деплой`); регистр — сравнение
    # точное, строчные `ops` печатаются (мутант «без регистра» молчал); звёзды —
    # `**Ops**` без бэктиков, молчит (мутант «снят strip звёздочек» печатал).
    matrix((("Ops·деплой", "Ops", False), ("ops", "ops", True), ("**Ops**", "Ops", False)), "40")
    # Защёлка — только с печатью: мутант «защёлка до проверки полосы» ставил её и
    # без печати, и позднейший второй анонс уже не печатался.
    sid = "t-claim"; unhook(sid)
    before = run([turn("Lane Dx → x — потому что", U)], sid)
    latched = os.path.exists(os.path.join(SD, sid + ".lane2"))
    after = run([turn("Lane Dx → x — потому что", U), turn("Lane B → сам — потому что", U)], sid)
    judge("защёлка — только с печатью: вызов до второго анонса молчит и не защёлкивает, следующий печатает",
          before == "" and not latched and want("B", ".claude/scripts/hand.sh") in after)
    sid = "t-claim-z"
    before = zctx(run_z([zturn("Lane Dx → x — потому что", UZ)], sid))
    latched = os.path.exists(os.path.join(ZHOME, ".claude", "state", sid + ".lane2"))
    after = zctx(run_z([zturn("Lane Dx → x — потому что", UZ), zturn("Lane B → сам — потому что", UZ)], sid))
    judge("ZCode: защёлка — только с печатью: вызов до второго анонса молчит и не защёлкивает, следующий печатает",
          before == "" and not latched and want("B", ".zcode/scripts/hand.sh") in after)
    # Оба события в одном вызове: мутант «порог и вторая полоса не в одном
    # вызове» оставлял только полосу; в стенде порог ходил лишь с «молчит».
    sid = "t-both"; unhook(sid)
    out = run([turn("Lane Dx → x — потому что", U), turn("Lane B → сам — потому что", LOUD)], sid)
    judge("в одном вызове: вторая полоса B и порог 300k — печатаются оба",
          want("B", ".claude/scripts/hand.sh") in out and "ctx: 400k ‼ расщепи сессию САМ" in out)
    out = zctx(run_z([zturn("Lane Dx → x — потому что", UZ), zturn("Lane B → сам — потому что", LOUDZ)], "t-both-z"))
    judge("ZCode: в одном вызове: вторая полоса B и порог 170k — печатаются оба",
          want("B", ".zcode/scripts/hand.sh") in out and "ctx: 400k ‼ расщепи сессию САМ" in out)

    # 🔴 Заглушка шаблона — не анонс (28.11.2026, DF-46; №50–№67). `lane_ids` кормит
    # оба пути — хвост (`lanes`) и базу (`db_lanes`), — поэтому «настоящий анонс,
    # затем только заглушка» стоит в обоих контрактах и по четырём формам. Прежний
    # предохранитель знал только <id> в угловых скобках: {lane}, многоточие и <id>
    # в бэктиках, экранированных слэшами, считались событием — хук печатал «вторая
    # полоса» и ставил защёлку (в живой базе 28.11.2026, 18:17 МСК — 2 печати из
    # 114). До предохранителя в позиции текста ассистента не доходила ни одна
    # прежняя проба: №7 держит шаблон в tool_result, №32 — в рассуждении и в части
    # инструмента, оба отсеиваются раньше. Формы — как в живой базе (перечень всех
    # полос корпуса двумя источниками: база CLI и транскрипты Claude Code).
    STUBS = (("`<id>`", "<id>"), ("`{lane}`", "{lane}"), ("`…`", "…"),
             ("\\`<id>\\`", "\\<id\\>"))

    def stub_text(form):
        return f"Пересказ канона: Lane {form} → исполнитель — потому что причина"

    for n, (form, lane) in enumerate(STUBS, 1):
        sid = f"t-stub{n}"; sids.append(sid); unhook(sid)
        out = run([turn("Lane B → сам — потому что", U), turn(stub_text(form), U),
                   turn("что-то", LOUD)], sid)
        judge(f"Claude Code: настоящий анонс, затем только заглушка {lane} — молчит, о пороге сказано",
              SPEAK not in out and "‼ расщепи сессию САМ" in out)
        out = zctx(run_db([row("Lane B → сам — потому что"), row(stub_text(form))],
                          [zturn("что-то", LOUDZ)], f"t-db-stub{n}"))
        judge(f"ZCode, база: настоящий анонс, затем только заглушка {lane} — молчит, о пороге сказано",
              SPEAK not in out and "‼ расщепи сессию САМ" in out)
    # Заглушка не занимает места второго события: ответ с одной заглушкой события
    # не создаёт, и вторым событием становится следующий настоящий анонс. Отдельная
    # проба: с предохранителем живыми стали обе проверки «событие без анонса не
    # создаётся» — `if event:` в lanes() и `if not got: continue` в db_lanes().
    stub = stub_text("`{lane}`")
    sid = "t-slot"; sids.append(sid); unhook(sid)
    out = run([turn("Lane B → сам — потому что", U), turn(stub, U),
               turn("Lane C → openspec — потому что", U)], sid)
    judge("заглушка не занимает второго события: B, заглушка, C — печатает C",
          want("C", ".claude/scripts/hand.sh") in out)
    out = zctx(run_db([row("Lane B → сам — потому что"), row(stub),
                       row("Lane C → openspec — потому что")], None, "t-db-slot"))
    judge("ZCode, база: заглушка не занимает второго события: B, заглушка, C — печатает C",
          want("C", ".zcode/scripts/hand.sh") in out)
    # Вторая половина предохранителя — настоящая полоса начинается с буквы, и
    # буква любая: составные полосы и полоса с кириллической буквы («Разведка»)
    # вторым анонсом печатаются, как печатали. Узкий предохранитель — только
    # латиница или только однобуквенные полосы — краснит ровно эти строки.
    matrix((("E", "E", True), ("C-drain", "C-drain", True), ("Spike", "Spike", True),
            ("Разведка", "Разведка", True)), "46")
finally:
    cleanup()
print(f"\nитог: ✅ {good_n} ❌ {bad_n}")
sys.exit(0 if ok else 1)
