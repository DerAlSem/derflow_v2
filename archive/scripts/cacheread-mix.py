#!/usr/bin/env python3
r"""Из ЧЕГО состоит чтение кэша: содержимое файлов, разговор, вывод инструментов, канон.

Сосед `context-spend.py` отвечает «сколько» (77% расхода — cache-read). Этот
отвечает «чего именно», потому что от ответа зависит, стоит ли резать большие
файлы: если файлы в переотправке — единицы процентов, рефакторинг ради токенов
затевать не за чем.

Метод. Префикс запроса — это ровно цепочка предков по `parentUuid`. Обходим
дерево в глубину, на входе в узел прибавляем его размер к бегущей сумме по
категориям, на выходе вычитаем. В узле, открывающем новый `requestId`,
бегущая сумма И ЕСТЬ состав префикса этого запроса — складываем её в итог.
Сумма по всем запросам тогда сходится с Σ(input + cache_write + cache_read),
и расхождение — это статический префикс (системный промпт, определения
инструментов, CLAUDE.md, память) плюс ошибка оценки.

⚠️ Дедупликация обязательна: на один `requestId` в транскрипте ~1,88 записи
(блок мышления, блок текста, блок вызова — каждый своей строкой, `usage`
продублирована). Складывать построчно — завысить вдвое.

Размер в токенах оценивается по письменности (латиница ~3,7 знака на токен,
кириллица ~2,3) и потом нормируется на измеренный итог, так что абсолютные
числа честные, а относительные не врут в пользу прозы.

Канон. Канон — тексты скиллов и плагинов: файл внутри каталога `skills` или
`plugins` (`CANON_PATH`) и всякий вызов инструмента `Skill`. Слово репозитория
в пути само по себе каноном не делает: сессия внутри своего репозитория читает
его код и сборку, а по слову она целиком падала в канон. Команда Bash — канон,
если первый путь-подобный кусок команды (тот же, что в её тонкой метке) лежит
в скиллах. Сессии делятся по полю `cwd`: «свой репозиторий» (`--own-repo`, по
умолчанию `~/dev/derflow`, вместе с ворктри) и «потребители»; отчёт печатает
канон обеих групп, общий итог — их сумма.

Вывод хуков. Вложение `hook_success` получает тонкую метку
`hook_success/<hookName> · <чем печатается>`: хук и файл первого скрипта в
команде, без скрипта — начало команды. Отчёт складывает метки в таблицу «хук —
токены — доля входа — записей — записей на сессию». Мера — весь словарь
вложения: в неё входят `content` (то, что видит модель), его дубль `stdout`,
команда и служебные поля, так что доля хуков завышена.
"""
import argparse, collections, glob, json, os, re, sys, datetime as dt

ROOT = os.path.expanduser("~/.claude/projects")

READ_BASH = re.compile(r'(?:^|[|;&(]\s*)(cat|head|tail|bat|less|more)\s|sed\s+-n', re.M)
WRITE_BASH = re.compile(r'<<\s*[\'"]?\w*EOF|<<\s*[\'"]?PY|>\s*[~/.\w]|>>\s*[~/.\w]')
CODE_PATH = re.compile(r'[\w./~-]*[\w-]+\.(?:py|ts|tsx|js|vue|md|json|sh|css|html|yml|yaml|sql|txt)\b')
# Канон — тексты скиллов и плагинов: каталог skills или plugins в пути, будь то среда
# (~/.claude/skills, ~/.claude/plugins) или исходник (~/dev/derflow/core/skills).
# Слова репозитория здесь больше нет: с ним сессия внутри ~/dev/derflow целиком
# падала в канон — любое чтение core/hooks/*.py считалось правилами. Имена
# плагинов — тоже: superpowers держал рабочие продукты потребителей.
CANON_PATH = re.compile(r"/(?:skills|plugins)/")
SCRIPT = re.compile(r"[\w./~$-]+\.(?:py|sh|cmd|js|mjs|ts|rb|pl)\b")

def sizes(s):
    """(знаков, токенов-оценка) для строки."""
    n = len(s)
    b = len(s.encode("utf-8", "replace"))
    cyr = max(0, b - n)          # двухбайтные ~ кириллица
    asc = max(0, n - cyr)
    return n, asc / 3.7 + cyr / 2.3

# Картинка стоит ~(ш×в)/750 токенов, обычно 1–2 тыс. В транскрипте она лежит
# base64-строкой на сотни килобайт. Считать её знаками — завысить в 300 раз;
# именно на этом первый прогон выдал «браузер съел 10% лимитов».
IMG_TOKENS = 1500.0

def _walk(x, acc):
    """acc = [знаков, токенов]; base64-картинки снимаются с посимвольного счёта."""
    if isinstance(x, str):
        a, b = sizes(x); acc[0] += a; acc[1] += b
    elif isinstance(x, dict):
        src = x.get("source")
        if isinstance(src, dict) and src.get("data"):
            acc[1] += IMG_TOKENS; acc[2] += 1
            for k, v in x.items():
                if k != "source": _walk(v, acc)
            return
        if x.get("type") == "base64" and x.get("data"):
            acc[1] += IMG_TOKENS; acc[2] += 1
            return
        for v in x.values(): _walk(v, acc)
    elif isinstance(x, list):
        for v in x: _walk(v, acc)

def measure(x):
    acc = [0, 0.0, 0]; _walk(x, acc)
    return acc[0], acc[1]

# Записей и сессий на тонкую метку — для таблицы хуков. Счётчики уровня модуля:
# walk пишет, main читает.
N_REC = collections.Counter(); N_SESS = collections.Counter(); N_SESS_HOOK = collections.Counter()
ATT = "хуки/вложения:"
HOOK = ATT + "hook_success/"

def hook_by(cmd):
    """Чем печатается вывод хука: файл первого скрипта в команде, иначе её начало."""
    for w in str(cmd or "").split():
        m = SCRIPT.search(w)
        if m: return os.path.basename(m.group(0))
    return re.sub(r"\s+", " ", str(cmd or "").strip())[:40]

def att_fine(a):
    """Тонкая метка вложения: тип; у hook_success — ещё хук и чем он печатается."""
    t = str(a.get("type"))
    if t != "hook_success": return ATT + t
    return f"{HOOK}{a.get('hookName')} · {hook_by(a.get('command'))}"

def inside(cwd, root):
    """cwd — сам root или подкаталог; без cwd — нет."""
    if not cwd: return False
    rc = os.path.realpath(cwd)
    return rc == root or rc.startswith(root + os.sep)

def calibrate(tk, acc, fcat):
    """Статика, калибровка ×k и суммы по категориям для одного набора счётчиков."""
    nreq, actual, firsts = acc
    est = sum(tk.values())
    # статический префикс: у первого запроса сессии префикс = статика + первый промпт
    stat = sorted(max(0, x - y) for x, y in firsts) if firsts else [0]
    static = stat[len(stat)//2] if stat else 0
    static_total = static * nreq
    dyn_actual = max(1, actual - static_total)
    k = dyn_actual / est if est else 1.0
    bycat = collections.Counter()
    for fine, v in tk.items(): bycat[fcat.get(fine, "?")] += v
    return nreq, actual, static, static_total, dyn_actual, k, bycat

def fine_of(name, inp, cat):
    n = name or "?"
    if cat in ("файлы", "файлы(bash)", "bash", "канон", "правки"):
        if n == "Bash":
            cmd = str((inp or {}).get("command", "")) if isinstance(inp, dict) else ""
            m = CODE_PATH.search(cmd)
            if m: return f"{cat}:{m.group(0)[-60:]}"
            head = re.sub(r"\s+", " ", cmd.strip())[:40]
            return f"{cat}:{head}"
        fp = ""
        if isinstance(inp, dict):
            fp = str(inp.get("file_path") or inp.get("path") or inp.get("notebook_path") or "")
        return f"{cat}:{fp[-60:]}" if fp else f"{cat}:{n}"
    return f"{cat}:{n}"


def tool_cat(name, inp):
    n = name or "?"
    fp = ""
    if isinstance(inp, dict):
        fp = str(inp.get("file_path") or inp.get("path") or inp.get("notebook_path") or "")
    if n in ("Read", "NotebookRead"):
        return "канон" if CANON_PATH.search(fp) else "файлы"
    if n == "Skill": return "канон"
    if n in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        return "канон" if CANON_PATH.search(fp) else "правки"
    if n in ("Grep", "Glob", "LS"): return "поиск"
    if n in ("Task", "Agent"): return "субагенты"
    if n in ("WebFetch", "WebSearch"): return "веб"
    if n == "Bash":
        cmd = str((inp or {}).get("command", "")) if isinstance(inp, dict) else ""
        # канон — если файл тонкой метки (первый путь-подобный кусок команды) в скиллах
        m = CODE_PATH.search(cmd)
        if m and CANON_PATH.search(m.group(0)): return "канон"
        # гетеродок и перенаправление — это ЗАПИСЬ: текст файла едет во входе вызова
        if WRITE_BASH.search(cmd): return "правки"
        return "файлы(bash)" if READ_BASH.search(cmd) else "bash"
    if n.startswith("mcp__"): return "mcp"
    if n in ("TodoWrite", "ExitPlanMode", "EnterPlanMode"): return "служебное"
    return "прочие-инструменты"

CATS = ["файлы", "файлы(bash)", "bash", "канон", "поиск", "субагенты", "веб",
        "mcp", "правки", "служебное", "прочие-инструменты",
        "мышление", "ответы", "человек", "хуки/вложения", "картинки"]

def node_payload(r, id2name, id2inp):
    """[(категория, знаков, токенов)] для одной записи транскрипта."""
    out = []
    t = r.get("type")
    a = r.get("attachment")
    if isinstance(a, dict):
        c, tk = measure(a)
        fine = att_fine(a); N_REC[fine] += 1
        out.append(("хуки/вложения", fine, c, tk))
    msg = r.get("message") or {}
    ct = msg.get("content")
    if isinstance(ct, str):
        c, tk = sizes(ct)
        k = "человек" if t == "user" else "ответы"
        out.append((k, k, c, tk))
    elif isinstance(ct, list):
        for b in ct:
            if not isinstance(b, dict): continue
            bt = b.get("type")
            if bt == "thinking":
                c, tk = measure(b.get("thinking") or "")
                out.append(("мышление", "мышление", c, tk))
            elif bt == "text":
                c, tk = measure(b.get("text") or "")
                k = "человек" if t == "user" else "ответы"
                out.append((k, k, c, tk))
            elif bt == "tool_use":
                cat = tool_cat(b.get("name"), b.get("input"))
                c, tk = measure(b.get("input"))
                # вход вызова: у Edit/Write это и есть новый текст файла
                out.append((cat, fine_of(b.get("name"), b.get("input"), cat), c, tk))
            elif bt == "tool_result":
                nm = id2name.get(b.get("tool_use_id"))
                ip = id2inp.get(b.get("tool_use_id"))
                cat = tool_cat(nm, ip)
                c, tk = measure(b.get("content"))
                out.append((cat, fine_of(nm, ip, cat), c, tk))
            elif bt == "image":
                c, tk = measure(b)
                out.append(("картинки", "картинки", c, tk))   # грубая оценка
    return out

def walk(path, tot_ch, tot_tk, acc, fcat):
    """acc: [запросов, Σ(in+cw+cr), список статических оценок].
    Возвращает cwd файла — первую запись с полем `cwd` (None, если её нет)."""
    nodes, kids, roots = {}, collections.defaultdict(list), []
    id2name, id2inp = {}, {}
    orphan_att = collections.defaultdict(list)
    raw = []
    cwd = None
    for line in open(path, encoding="utf-8", errors="replace"):
        try: r = json.loads(line)
        except Exception: continue
        if cwd is None and r.get("cwd"): cwd = r["cwd"]
        raw.append(r)
        msg = r.get("message") or {}
        ct = msg.get("content")
        if isinstance(ct, list):
            for b in ct:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    id2name[b.get("id")] = b.get("name")
                    id2inp[b.get("id")] = b.get("input")
    for r in raw:
        u = r.get("uuid")
        if not u:
            if isinstance(r.get("attachment"), dict):
                orphan_att[r.get("parentUuid")].append(r)
            continue
        nodes[u] = r
    for u, r in nodes.items():
        p = r.get("parentUuid")
        (kids[p] if p in nodes else roots).append(u)
    payload = {}
    for u, r in nodes.items():
        pl = node_payload(r, id2name, id2inp)
        for extra in orphan_att.get(u, []):
            pl += node_payload(extra, id2name, id2inp)
        payload[u] = pl
    # сессий на метку — по множеству меток файла; на хук — по множеству его меток,
    # у хука в одной сессии бывает до пяти команд
    labels = {fine for pl in payload.values() for _, fine, _, _ in pl}
    for fine in labels: N_SESS[fine] += 1
    for hook in {fine[len(HOOK):].partition(" · ")[0] for fine in labels if fine.startswith(HOOK)}:
        N_SESS_HOOK[hook] += 1

    running_ch = collections.Counter(); running_tk = collections.Counter()
    for root in roots:
        stack = [(root, False, None)]
        rid_path = []          # requestId предков, чтобы не считать себя
        while stack:
            u, done, _ = stack.pop()
            r = nodes[u]
            if done:
                for cat, fine, c, t in payload[u]:
                    running_ch[fine] -= c; running_tk[fine] -= t; fcat[fine] = cat
                if rid_path and rid_path[-1][0] == u: rid_path.pop()
                continue
            rid = r.get("requestId") if r.get("type") == "assistant" else None
            new_req = bool(rid) and (not rid_path or rid_path[-1][1] != rid)
            if new_req:
                acc[0] += 1
                usg = (r.get("message") or {}).get("usage") or {}
                acc[1] += ((usg.get("input_tokens") or 0)
                           + (usg.get("cache_creation_input_tokens") or 0)
                           + (usg.get("cache_read_input_tokens") or 0))
                for cat in running_ch:
                    tot_ch[cat] += running_ch[cat]; tot_tk[cat] += running_tk[cat]
                if len(rid_path) == 0:
                    acc[2].append(((usg.get("input_tokens") or 0)
                                   + (usg.get("cache_creation_input_tokens") or 0)
                                   + (usg.get("cache_read_input_tokens") or 0),
                                   sum(running_tk.values())))
            for cat, fine, c, t in payload[u]:
                running_ch[fine] += c; running_tk[fine] += t; fcat[fine] = cat
            if rid: rid_path.append((u, rid))
            stack.append((u, True, None))
            for k in kids.get(u, []): stack.append((k, False, None))
    return cwd

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--project", default=None, help="подстрока каталога проекта")
    ap.add_argument("--dump", default=None, help="выгрузить все тонкие метки в CSV")
    ap.add_argument("--top", type=int, default=0, help="показать N крупнейших источников поимённо")
    ap.add_argument("--own-repo", default="~/dev/derflow",
                    help="свой репозиторий: сессия с cwd внутри него — «свой», прочие — «потребители»")
    a = ap.parse_args()
    cut = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=a.days)).timestamp()
    own = os.path.realpath(os.path.expanduser(a.own_repo))
    groups = {"свой": [collections.Counter(), collections.Counter(), [0, 0, []], {}],
              "потребители": [collections.Counter(), collections.Counter(), [0, 0, []], {}]}
    nsess = collections.Counter(); nsub = collections.Counter(); no_cwd = 0
    files = 0
    for p in glob.glob(os.path.join(ROOT, "**", "*.jsonl"), recursive=True):
        try:
            if os.path.getmtime(p) < cut: continue
        except OSError: continue
        if a.project and a.project not in p: continue
        files += 1
        # файл читается один раз и целиком попадает в одну группу: cwd узнаёт сам walk
        ch, tk, facc, fcat = collections.Counter(), collections.Counter(), [0, 0, []], {}
        try: cwd = walk(p, ch, tk, facc, fcat)
        except Exception as e: print(f"! {p}: {e}", file=sys.stderr); continue
        g = "свой" if inside(cwd, own) else "потребители"
        if not cwd: no_cwd += 1
        (nsub if len(os.path.relpath(p, ROOT).split(os.sep)) > 2 else nsess)[g] += 1
        ch_g, tk_g, acc_g, fcat_g = groups[g]
        ch_g.update(ch); tk_g.update(tk); fcat_g.update(fcat)
        acc_g[0] += facc[0]; acc_g[1] += facc[1]; acc_g[2].extend(facc[2])

    # общий итог — сумма групп: тот же, что давал инструмент до развязки
    tot_ch = collections.Counter(); tot_tk = collections.Counter()
    acc = [0, 0, []]
    fcat = {}
    for ch, tk, acc_g, fcat_g in groups.values():
        tot_ch.update(ch); tot_tk.update(tk); fcat.update(fcat_g)
        acc[0] += acc_g[0]; acc[1] += acc_g[1]; acc[2].extend(acc_g[2])
    nreq, actual, static, static_total, dyn_actual, k, bycat = calibrate(tot_tk, acc, fcat)

    print(f"файлов транскриптов: {files}   запросов (дедуп): {nreq:,}   дней: {a.days}")
    print(f"Σ(input+cache_write+cache_read) = {actual/1e6:,.0f} M токенов — это и есть весь префиксный расход")
    print(f"статический префикс на запрос ≈ {static:,} токенов (медиана по первым запросам сессий)"
          f" → {static_total/1e6:,.0f} M ({static_total/max(1,actual)*100:.1f}%)")
    print(f"динамика (история сессии): {dyn_actual/1e6:,.0f} M ({dyn_actual/max(1,actual)*100:.1f}%)"
          f"   калибровка оценки ×{k:.2f}")
    print()
    print(f"{'категория':22} {'M токенов':>11} {'% динамики':>11} {'% всего':>9}")
    print("-" * 58)
    rows = sorted(bycat.items(), key=lambda kv: -kv[1])
    for cat, tk in rows:
        v = tk * k
        if v / 1e6 < 0.5: continue
        print(f"{cat:22} {v/1e6:11,.0f} {v/dyn_actual*100:10.1f}% {v/actual*100:8.1f}%")
    if a.top:
        print()
        print(f"КРУПНЕЙШИЕ ИСТОЧНИКИ ПОИМЁННО (top {a.top}):")
        for fine, v in sorted(tot_tk.items(), key=lambda kv: -kv[1])[:a.top]:
            print(f"  {v*k/1e6:8,.1f} M {v*k/actual*100:5.2f}%  {fine[:96]}")
    if a.dump:
        with open(a.dump, "w", encoding="utf-8") as fh:
            fh.write("cat\tfine\tMtok\tpct_all\n")
            for fine, v in sorted(tot_tk.items(), key=lambda kv: -kv[1]):
                fh.write(f"{fcat.get(fine,'?')}\t{fine}\t{v*k/1e6:.3f}\t{v*k/actual*100:.4f}\n")
        print(f"\nвыгружено метками: {len(tot_tk)} → {a.dump}")
    fam = {"файлы": ["файлы", "файлы(bash)"], "канон": ["канон"],
           "разговор": ["человек", "ответы", "мышление"],
           "инструменты-прочее": ["bash", "поиск", "субагенты", "веб", "mcp",
                                  "правки", "служебное", "прочие-инструменты",
                                  "хуки/вложения", "картинки"]}
    print()
    print("СВОДКА ПО СЕМЕЙСТВАМ (доля всего префиксного расхода):")
    for name, cs in fam.items():
        v = sum(bycat[c] for c in cs) * k
        print(f"  {name:20} {v/1e6:8,.0f} M   {v/actual*100:5.1f}%")
    print(f"  {'статический префикс':20} {static_total/1e6:8,.0f} M   {static_total/actual*100:5.1f}%")

    print()
    print(f"КАНОН: свой репозиторий (cwd внутри {own}) против потребителей")
    allc = 0.0
    for g, (ch, tk, acc_g, fcat_g) in groups.items():
        nr, act, st, st_tot, dyn, kg, bycat_g = calibrate(tk, acc_g, fcat_g)
        canon = bycat_g["канон"] * kg; allc += canon
        print(f"  {g:12} {nsess[g]:>4} сесс., {nsub[g]:>4} субаг., {nr:>6} запросов | вход {act/1e6:>5.0f}M"
              f" | статика {st/1000:.1f}k | ×{kg:.2f}"
              f" | канон {canon/1e6:>5.1f}M = {100*canon/max(1,act):.2f}% входа, {100*canon/dyn:.2f}% динамики")
    print(f"  {'итого':12} {sum(nsess.values()):>4} сесс., {sum(nsub.values()):>4} субаг., {nreq:>6} запросов"
          f" | канон {allc/1e6:.1f}M = {100*allc/max(1,actual):.2f}% входа")
    print(f"  без cwd: {no_cwd} файлов — отнесены к потребителям")

    hk = collections.Counter(); hk_rec = collections.Counter(); rows_by = {}
    for fine, v in tot_tk.items():
        if not fine.startswith(HOOK): continue
        hook, _, what = fine[len(HOOK):].partition(" · ")
        hk[hook] += v; hk_rec[hook] += N_REC[fine]
        rows_by[(hook, what)] = (v, N_REC[fine])
    if hk:
        print()
        print("ВЫВОД ХУКОВ — hook_success по attachment.hookName и команде:")
        for hook, v in hk.most_common():
            ns = N_SESS_HOOK[hook]
            print(f"  {hook:28} {v*k/1e6:8,.1f} M {v*k/actual*100:6.2f}% {hk_rec[hook]:>7} зап."
                  f" {hk_rec[hook]/max(1,ns):>5.1f} зап./сессию")
            for (h, what), (w, nr) in sorted(rows_by.items(), key=lambda kv: -kv[1][0]):
                if h == hook:
                    print(f"      {what[:64]:64} {w*k/1e6:8,.1f} M {w*k/actual*100:6.2f}% {nr:>7} зап.")
        print(f"  {'сумма':28} {sum(hk.values())*k/1e6:8,.1f} M {sum(hk.values())*k/actual*100:6.2f}%"
              f" {sum(hk_rec.values()):>7} зап.")
        print("  мера — весь словарь вложения; модель видит только content")

main()
