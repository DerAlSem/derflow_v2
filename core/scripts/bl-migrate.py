#!/usr/bin/env python3
"""Миграция репозитория с openspec на Backlog.md (реестр отложки снят, DF-75).

    bl-migrate.py                         показать план, ничего не писать
    bl-migrate.py --apply                 выполнить

Что куда:
  openspec/specs/<cap>/spec.md     → doc «<cap>» в backlog/docs/capabilities
  openspec/changes/<id>/ (живые)   → To Do: описание = proposal.md,
                                     заметки = tasks.md, ссылка на каталог
  хендоффы всех ворктри            → To Do «Недопилено», ТОЛЬКО если ветка
    (.claude/handoff/*.md и          из его шапки жива (есть и не влита в
     openspec/changes/*/HANDOFF.md)  --base); одна задача на ветку
  заявка: все задачи отмечены или ветка её хендоффа влита → «Дозакрыть»

Запускать из корня репозитория после `backlog init`. Каталог openspec/ и
строки отложки не удаляются — это делаешь ты, когда сверишь результат.
Повторный запуск пропускает то, что уже перенесено (по заголовку).
"""
import argparse, json, pathlib, re, subprocess, sys

LABEL = "migrated"
BASE = "develop"


def run(argv):
    return subprocess.run(argv, capture_output=True, text=True, errors="replace")


def existing_titles():
    titles = set()
    p = run(["backlog", "task", "list", "--json"])
    if p.returncode == 0:
        titles |= {t["title"] for t in json.loads(p.stdout).get("tasks", [])}
    p = run(["backlog", "doc", "list", "--plain"])
    titles |= set(p.stdout.split("\n")) if p.returncode == 0 else set()
    # Перенесённое до 25.09.2026 звалось «Недопилено: G·x»; без этой строки
    # повторный прогон не узнал бы его и завёл двойника «Недопилено: x».
    return titles | {strip_letter_title(t) for t in titles}


def strip_project_letter(name):
    """«G·галка» → «галка». Буква — ПРОЕКТ в имени таба (карта в
    derflow/_capture.md), а на доске одного проекта она шум: боевое 24.09.2026 —
    сессия прочла «G·» в заголовках как приоритет. Буква остаётся в строке
    «имя:» заметок, откуда её берёт hand.sh."""
    return re.sub(r"^[^\W\d_]·", "", name)


def strip_letter_title(title):
    head = "Недопилено: "
    return head + strip_project_letter(title[len(head):]) \
        if title.startswith(head) else title


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        return {}, text
    fields, key = {}, None
    for line in m.group(1).splitlines():
        if key and (line.startswith("  ") or not line.strip()):
            fields[key] += line[2:] + "\n"
            continue
        key = None
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        if v == "|":
            key, fields[k.strip()] = k.strip(), ""
        else:
            fields[k.strip()] = v.strip('"')
    return fields, m.group(2)


def plan_specs(root):
    for spec in sorted((root / "openspec" / "specs").glob("*/spec.md")):
        cap = spec.parent.name
        yield ("doc", cap, spec.read_text(encoding="utf-8"))


def change_is_complete(tasks_text):
    return "- [x]" in tasks_text and "- [ ]" not in tasks_text


def plan_changes(root):
    ch = root / "openspec" / "changes"
    for d in sorted(p for p in ch.glob("*") if p.is_dir() and p.name != "archive"):
        prop, tasks, hand = d / "proposal.md", d / "tasks.md", d / "HANDOFF.md"
        desc = prop.read_text(encoding="utf-8") if prop.exists() else ""
        notes = tasks.read_text(encoding="utf-8") if tasks.exists() else ""
        if hand.exists():
            notes += "\n\n## Хендофф\n\n" + hand.read_text(encoding="utf-8", errors="replace")
        title = d.name
        hb = handoff_branch(hand.read_text(encoding="utf-8", errors="replace")) if hand.exists() else ""
        if change_is_complete(notes) or (hb and branch_state(hb, BASE) == "merged"):
            title = f"Дозакрыть: {d.name}"   # задачи сделаны, заявка не заархивирована
        yield ("todo", title, desc, notes, str(d.relative_to(root)))


def worktrees():
    out, cur = [], None
    for line in run(["git", "worktree", "list", "--porcelain"]).stdout.splitlines():
        if line.startswith("worktree "):
            cur = pathlib.Path(line[9:])
            out.append(cur)
    return out


def head_field(text, name):
    m = re.search(rf"^{name}:\s*(.+)$", text, re.M)
    return m.group(1).strip() if m else ""


def branch_state(branch, base, cache={}):
    """live — ветка есть и не влита в base; иначе merged/gone."""
    if branch not in cache:
        if run(["git", "rev-parse", "--verify", "-q", f"refs/heads/{branch}"]).returncode:
            cache[branch] = "gone"
        elif run(["git", "merge-base", "--is-ancestor", branch, base]).returncode == 0:
            cache[branch] = "merged"
        else:
            cache[branch] = "live"
    return cache[branch]


def handoff_branch(text):
    b = head_field(text, "ветка").split()
    return b[0] if b else ""


def plan_handoffs(root, base):
    """Недопиленные сессии: хендофф, чья `ветка:` жива (есть и не влита в base).

    Хендоффы бывают и в git, и вне его, и копия едет в каждый ворктри, так что
    сам файл ничего не значит — значит только живая ветка в его шапке. Одна
    задача на ветку: берётся копия из ворктри этой ветки, иначе самая свежая.
    """
    wt_branch = {}
    for line in run(["git", "worktree", "list", "--porcelain"]).stdout.split("\n\n"):
        w = re.search(r"^worktree (.+)$", line, re.M)
        b = re.search(r"^branch refs/heads/(.+)$", line, re.M)
        if w:
            wt_branch[pathlib.Path(w.group(1))] = b.group(1) if b else ""
    best = {}
    for wt, own in wt_branch.items():
        files = list((wt / ".claude" / "handoff").glob("*.md")) \
            + list((wt / "openspec" / "changes").glob("*/HANDOFF.md"))
        for f in files:
            text = f.read_text(encoding="utf-8", errors="replace")
            br = handoff_branch(text)
            if not br or branch_state(br, base) != "live":
                continue
            rank = (own == br, f.stat().st_mtime)
            if br not in best or rank > best[br][0]:
                best[br] = (rank, wt, f, text)
    for br, (_, wt, f, text) in sorted(best.items()):
        name = head_field(text, "имя") or br
        desc = (f"Сессия остановлена до переезда на docflow.\n\n"
                f"Ветка: `{br}` (не влита в {base}) · ворктри: `{wt}`\n"
                f"Хендофф: `{f}` (в заметках — полная копия).\n\n"
                f"Продолжать: `bl-lock.sh take` в ворктри ветки, дальше по "
                f"заметкам. Ветка мертва → `backlog task edit <id> -s Done` "
                f"с заметкой почему.")
        yield ("handoff", f"Недопилено: {strip_project_letter(name)}", desc, text, str(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--changes-to", default="To Do", choices=["To Do", "Backlog"],
                    help="куда класть живые заявки; Backlog = с меткой triage")
    ap.add_argument("--base", default="develop",
                    help="ветка, влитость в которую значит «сделано»")
    a = ap.parse_args()
    global BASE
    BASE = a.base
    root = pathlib.Path(run(["git", "rev-parse", "--show-toplevel"]).stdout.strip() or ".")
    if not (root / "backlog").exists():
        print("нет backlog/ — сначала backlog init", file=sys.stderr)
        return 1
    have = existing_titles()
    items = list(plan_specs(root)) + list(plan_changes(root)) \
        + list(plan_handoffs(root, a.base))
    n, planned = 0, []
    for it in items:
        kind, title = it[0], it[1]
        if title in have or any(title in h for h in have if kind == "doc"):
            print(f"· пропуск (уже есть) {kind}: {title}")
            continue
        print(f"+ {kind}: {title}")
        n += 1
        planned.append(it)
        if not a.apply:
            continue
        if kind == "doc":
            p = run(["backlog", "doc", "create", title, "-p", "capabilities",
                     "-t", "specification", "--plain"])
            m = re.search(r"\b(doc-\d+)\b", p.stdout, re.I)
            if not m:
                print(f"  ❌ {p.stdout}{p.stderr}", file=sys.stderr); continue
            run(["backlog", "doc", "update", m.group(1), "--content", it[2]])
        elif kind == "handoff":
            _, _, desc, notes, ref = it
            p = run(["backlog", "task", "create", title, "-s", "To Do",
                     "-l", f"{LABEL},handoff", "-d", desc, "--notes", notes,
                     "--ref", ref, "--plain"])
            if p.returncode:
                print(f"  ❌ {p.stderr}", file=sys.stderr)
        elif kind == "todo":
            _, _, desc, notes, ref = it
            status, labels = "To Do", LABEL
            if a.changes_to == "Backlog" and not title.startswith("Дозакрыть:"):
                status, labels = "Backlog", f"{LABEL},triage"
                desc = ("**Почему не сейчас:** не разобрано при переезде с openspec "
                        f"({ref}). Разбор: живое → To Do, выкачено → Дозакрыть, "
                        "мертво → Done с заметкой.\n\n" + (desc or title))
            argv = ["backlog", "task", "create", title, "-s", status,
                    "-l", labels, "-d", desc or title, "--ref", ref, "--plain"]
            if notes:
                argv += ["--notes", notes]
            p = run(argv)
            if p.returncode:
                print(f"  ❌ {p.stderr}", file=sys.stderr)
        else:
            _, _, desc, due = it
            status = "To Do" if kind == "todo-taken" else "Backlog"
            argv = ["backlog", "task", "create", title, "-s", status,
                    "-l", LABEL, "-d", desc, "--plain"]
            if due and re.match(r"\d{4}-\d{2}-\d{2}$", due):
                argv += ["--due-date", due]
            p = run(argv)
            if p.returncode:
                print(f"  ❌ {p.stderr}", file=sys.stderr)
    from collections import Counter
    # Счёт по тому же решению, что и перенос: прежний фильтр «not in have» не
    # видел пропуска доки по подстроке и показывал «doc 124» при пропуске.
    c = Counter(("todo-дозакрыть" if it[0] == "todo" and it[1].startswith("Дозакрыть:") else it[0])
                for it in planned)
    print("\nпо видам: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
    print(f"{'перенесено' if a.apply else 'к переносу'}: {n}"
          + ("" if a.apply else "  (запусти с --apply)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
