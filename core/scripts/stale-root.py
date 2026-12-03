#!/usr/bin/env python3
"""Сторож отставшего корня: отцепленный HEAD основного чекаута, который никто не двигает.

Корень держат отцепленным нарочно (ветки заняты ворктри, waiting/MIGRATION.md),
и он молча отстаёт: сессия в корне отвечает по старому коду и не видит
backlog/config.yml. Замер 25.09.2026: gmb_v2 отстал от origin/develop на 1514.

Зовётся хуком SessionStart. Молчит, если: не git, ворктри (не основной чекаут),
HEAD на ветке, отставания нет. Иначе — checkout --detach вперёд (без -f: правки
он переносит или отказывает, не губит); свои коммиты на корне или отказ — 🔴.

База — ref, к которому корень отцепили в последний раз (рефлог «checkout: moving
from X to origin/Y»), иначе origin/HEAD. fetch НЕ зовётся (таймаут хука): сравнение
идёт с тем origin, что уже на диске, и строка называет его возраст.
"""
import json, os, re, subprocess, sys, time

def git(*a, cwd):
    r = subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout.strip(), r.stderr.strip()

LOCK_STALE_H = 24


def emit(text):
    """Вывод по контракту среды: Claude Code читает plain stdout, ZCode —
    только JSON с additionalContext, plain она молча выбрасывает (канон
    паттерна — hooks/context-meter.py:emit, замер 09.11.2026)."""
    if os.environ.get("ZCODE_SESSION_ID"):
        print(json.dumps({"additionalContext": text}, ensure_ascii=False))
    else:
        print(text)


def task_done(root, tid):
    """Задача замка закрыта мимо bl-done.sh: в файле Done, а замок жив (DF-68). Файла нет —
    не сирота: статуса не знаем."""
    import glob
    for f in glob.glob(os.path.join(root, "backlog", "tasks", tid.lower() + " - *.md")):
        try:
            head = open(f, encoding="utf-8").read(600)
        except OSError:
            continue
        if re.search(r"^status: Done\s*$", head, re.M):
            return True
    return False


def root_dirt(root, common):
    """Грязь основного чекаута — то, что уборка GM-432 нашла руками (14.10.2026):
    корень на ветке с непушенными коммитами и отставанием, правки, задачи Backlog
    неотслеживаемыми файлами, замки по 200–465 ч. Видна с ЛЮБОГО старта, в том
    числе из ворктри: туда сессии и открываются."""
    out = []
    if git("symbolic-ref", "-q", "HEAD", cwd=root)[0] == 0:
        b = git("rev-parse", "--abbrev-ref", "HEAD", cwd=root)[1]
        # без upstream (репозиторий без remote — derharness, 02.12.2026) счёта нет:
        # «?» здесь давал ложную строку при чистом дереве (DF-65), строка не пишется
        rc, lr, _ = git("rev-list", "--left-right", "--count", "@{u}...HEAD", cwd=root)
        if rc == 0:
            behind, ahead = (lr.split() + ["0", "0"])[:2]
            if ahead != "0" or behind != "0":
                out.append(f"на ветке {b}: непушенных {ahead}, отстаёт на {behind}")
    _, mod, _ = git("status", "--porcelain", "--untracked-files=no", cwd=root)
    if mod:
        out.append(f"правок {len(mod.splitlines())}")
    _, tasks, _ = git("ls-files", "--others", "--exclude-standard", "backlog", cwd=root)
    if tasks:
        ids = [re.match(r"[\w.-]+", os.path.basename(t)).group(0).upper()
               for t in tasks.splitlines()]
        out.append(f"неотслеживаемые файлы Backlog: {', '.join(ids[:6])}"
                   + (f" и ещё {len(ids) - 6}" if len(ids) > 6 else ""))
    locks = os.path.join(common, "bl-locks")
    stale = []
    orphans = []
    for d in sorted(os.listdir(locks)) if os.path.isdir(locks) else []:
        try:
            own = open(os.path.join(locks, d, "owner")).read()
            since = int(re.search(r"^since: (\d+)", own, re.M).group(1))
            who = re.search(r"^who: (.*)", own, re.M).group(1)
        except Exception:
            continue
        if task_done(root, d):
            orphans.append(d)
            continue
        h = (time.time() - since) / 3600
        if h >= LOCK_STALE_H:
            stale.append(f"{d} ({who}, {h:.0f} ч)")
    if orphans:
        out.append(f"осиротевшие замки (задача Done): {', '.join(orphans[:6])} — bl-lock.sh sweep")
    if stale:
        out.append(f"замки старше {LOCK_STALE_H} ч: {', '.join(stale[:5])}")
    return out


def main():
    # Сообщения собираются и печатаются ОДНИМ куском в конце: у ZCode весь
    # stdout хука — один JSON-документ, две печати там не дошли бы вовсе.
    out = []
    cwd = os.getcwd()
    try:
        cwd = json.load(sys.stdin).get("cwd") or cwd
    except Exception:
        pass
    rc, top, _ = git("rev-parse", "--show-toplevel", cwd=cwd)
    if rc:
        return out
    _, gd, _ = git("rev-parse", "--absolute-git-dir", cwd=top)
    _, cd, _ = git("rev-parse", "--git-common-dir", cwd=top)
    common = os.path.realpath(os.path.join(top, cd))
    if os.path.basename(common) == ".git":
        root = os.path.dirname(common)
        dirt = root_dirt(root, common)
        if dirt:
            if os.path.isfile(os.path.join(root, ".claude", "readonly-root")):
                tail = (". Корень только для чтения: разобрать или сказать "
                        "владельцу; свою работу — в ворктри.")
            else:  # репо не объявил маркер: корень правят вживую (DF-62)
                tail = (". Корень этого репо не объявлен только для чтения: "
                        "проверь, не правит ли его параллельная сессия, "
                        "прежде чем счесть грязь чужой.")
            out.append(f"🔴 основной чекаут {os.path.basename(root)} грязный — "
                       + "; ".join(dirt) + tail)
    if os.path.realpath(gd) != common:
        return out  # ворктри: его HEAD — чужая работа
    if git("symbolic-ref", "-q", "HEAD", cwd=top)[0] == 0:
        return out  # на ветке: отставание ветки — не наша забота

    base = None
    _, log, _ = git("reflog", "-200", "--format=%gs", cwd=top)
    for line in log.splitlines():
        m = re.match(r"checkout: moving from \S+ to (origin/\S+)$", line)
        if m:
            base = m.group(1); break
    if not base:
        rc, ref, _ = git("symbolic-ref", "-q", "--short",
                         "refs/remotes/origin/HEAD", cwd=top)
        base = ref if rc == 0 else None
    if not base or git("rev-parse", "-q", "--verify", base, cwd=top)[0]:
        return out

    _, behind, _ = git("rev-list", "--count", f"HEAD..{base}", cwd=top)
    _, ahead, _ = git("rev-list", "--count", f"{base}..HEAD", cwd=top)
    behind, ahead = int(behind or 0), int(ahead or 0)
    if behind == 0:
        return out
    fh = os.path.join(gd, "FETCH_HEAD")
    age = (f"fetch {time.strftime('%d.%m %H:%M', time.localtime(os.path.getmtime(fh)))}"
           if os.path.exists(fh) else "fetch не делался")
    name = os.path.basename(top)
    head = git("rev-parse", "--short", "HEAD", cwd=top)[1]
    red = (f"🔴 корень {name}: отцеплен на {head}, отстаёт от {base} на {behind} "
           f"(база — {age}; сети на старте нет). ")

    if ahead:
        out.append(red + f"Сдвиг не делаю: на корне {ahead} своих коммитов вне {base}. "
                   "Ответы по коду из корня — по старому коду.")
        return out
    # грязное дерево не мешает само: checkout без -f правок не губит — переносит
    # их или отказывает (замер gmb_v2: 10 застейдженных миграций = develop)
    # checkout 1500 коммитов может не влезть в таймаут хука; отдельная сессия
    # процесса переживёт убийство хука и не оставит index.lock посреди работы
    p = subprocess.Popen(["git", "checkout", "-q", "--detach", base], cwd=top,
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                         text=True, start_new_session=True)
    try:
        _, err = p.communicate(timeout=3)
    except subprocess.TimeoutExpired:
        out.append(f"↻ корень {name}: сдвигаю {head} → {base} (+{behind}), checkout идёт "
                   "в фоне; до его конца файлы корня — вперемешку.")
        return out
    if p.returncode:
        files = [l.strip() for l in err.splitlines() if l.startswith(("\t", "    "))]
        why = f"мешают неотслеживаемые: {', '.join(files[:4])}" if files else err[:160]
        out.append(red + f"checkout отказал — {why}.")
        return out
    _, dirty, _ = git("status", "--porcelain", "--untracked-files=no", cwd=top)
    kept = f"; перенесено локальных правок: {len(dirty.splitlines())}" if dirty else ""
    out.append(f"↻ корень {name}: сдвинут {head} → {base} (+{behind}, база — {age}{kept}).")
    return out

if __name__ == "__main__":
    try:
        out = main()
    except Exception as e:
        out = [f"🔴 stale-root: сторож упал ({e.__class__.__name__}: {e})"]
    if out:
        emit("\n".join(out))
