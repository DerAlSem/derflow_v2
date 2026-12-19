#!/usr/bin/env bash
# Замок задачи Backlog.md для параллельных сессий.
#
#   bl-lock.sh take <ID> [кто]   взять: замок + In Progress + исполнитель
#   bl-lock.sh who               кто что держит (и сколько)
#   bl-lock.sh drop <ID>         бросить недоделанное: To Do + снять замок
#   bl-lock.sh sweep [ID]        снять осиротевшие замки (задача Done или в архиве)
#
# Замок — каталог в ОБЩЕМ git-каталоге (`git rev-parse --git-common-dir`).
# Его видят все ворктри репозитория сразу, он не коммитится и не едет с
# веткой, а `mkdir` атомарен: из двух одновременных сессий возьмёт одна.
# Статус In Progress пишется в своей ветке — остальным его показывает
# `check_active_branches` Backlog.md, но решает всегда замок.
set -euo pipefail

common="$(git rev-parse --path-format=absolute --git-common-dir)"
locks="$common/bl-locks"
mkdir -p "$locks"
branch="$(git rev-parse --abbrev-ref HEAD)"

# ID приводится к полному (DF-12) — так назван каталог замка. Аргументом приходит и короткий
# (12): CLI понимает обе формы, каталог — только одну. 28.11.2026 «bl-done.sh 35» печатал
# «замок снят», снимая несуществующий bl-locks/35 при живом bl-locks/DF-35; «take 12» рядом
# с «take DF-12» пускал второго держателя. Один раз, для всякой подкоманды с ID — кроме
# release: задачу замок переживает, и CLI там может не ответить.
full_id() {  # полный ID из CLI (DF-12 из 12); задачи нет или CLI не ответил — код ненулевой
  backlog task view "$1" --json | python3 -c '
import json, sys
print(json.load(sys.stdin)["task"]["id"])'
}
case "${1:-who}" in
  take|drop)
    id="$(full_id "${2:?нужен ID задачи}")" ;;
  release)
    # Даш снимает замок задачи, которой уже нет (сирота); с 872b1e4 release падал на
    # «Task not found» и оставлял замок — 5 падений TakeDropTests даша (28.11.2026).
    # CLI не ответил JSON — снимается литерал, как до 872b1e4; в путь для rm годятся
    # только буквы, цифры, дефис и точка. Точка — номер подзадачи (DF-30.1): до 29.11.2026
    # список её не пускал, и bl-done.sh подзадачи ставил Done и падал на «странный ID»
    # с живым замком (DF-52). Точка открыла дорогу «.» и «..» — это сам bl-locks и его
    # родитель; их режет та же строка, своим шаблоном, не полагаясь на отказ rm.
    arg="${2:?нужен ID задачи}"
    id="$(full_id "$arg" 2>/dev/null || printf '%s' "$arg")"
    case "$id" in
      .|..|*[!A-Za-z0-9.-]*)
        echo "bl-lock.sh release: странный ID: $id" >&2; exit 1 ;;
    esac ;;
esac

# orphan <полный ID>: код 0, если задача закрыта (Done) или в архиве, а замок жив.
# Закрытие мимо bl-done.sh (backlog task edit -s Done) замок не снимает — даш держит
# такую задачу в In Progress (DF-61, 03.12.2026). Нет ответа CLI или задачи нет — не
# сирота: статуса не знаем, замок не трогаем.
orphan() {
  backlog task view "$1" --json 2>/dev/null | python3 -c '
import json, sys
t = json.load(sys.stdin)["task"]
sys.exit(0 if t.get("status") == "Done" or t.get("archived") else 1)' 2>/dev/null
}

age() {  # секунды → «3ч 12м»
  local s=$(( $(date +%s) - $1 ))
  printf '%dч %02dм' $((s / 3600)) $((s % 3600 / 60))
}

case "${1:-who}" in
  take)
    who="${3:-$branch}"
    if ! mkdir "$locks/$id" 2>/dev/null; then
      echo "🔒 $id уже взята:" >&2
      sed 's/^/   /' "$locks/$id/owner" >&2
      t="$(sed -n 's/^since: //p' "$locks/$id/owner")"
      [ -n "$t" ] && echo "   держит $(age "$t")" >&2
      echo "   чужая и брошена? — bl-lock.sh drop $id" >&2
      exit 3
    fi
    {
      echo "who: $who"
      echo "branch: $branch"
      echo "tree: $(git rev-parse --show-toplevel)"
      echo "since: $(date +%s)"
      # Нативная ZCode-сессия замка (RFC agent-sessions v2 §3.1, DK-11):
      # пустая/отсутствующая переменная — строки session: нет, старые
      # замки без поля остаются валидными. Единственный источник —
      # ZCODE_SESSION_ID, ничего больше не читается.
      if [ -n "${ZCODE_SESSION_ID:-}" ]; then
        echo "session: $ZCODE_SESSION_ID"
      fi
    } > "$locks/$id/owner"
    # 2.0.0: правка, заменяющая исполнителя, без --take-over отказывает. Замок уже наш,
    # но молча чужого исполнителя не сбиваем: откат замка и отказ с причиной.
    if ! out="$(backlog task edit "$id" -s "In Progress" -a "@$who" --plain 2>&1)"; then
      rm -rf "${locks:?}/$id"
      printf '%s\n' "$out" | head -3 >&2
      echo "❌ $id: замок откатан. Исполнитель уже назначен — разберись и bl-lock.sh drop $id" >&2
      exit 4
    fi
    printf '%s\n' "$out" | head -3
    echo "✅ $id взята ($who, ветка $branch)"
    ;;
  who)
    n=0
    for d in "$locks"/*/; do
      [ -f "$d/owner" ] || continue
      id="$(basename "$d")"
      w="$(sed -n 's/^who: //p' "$d/owner")"
      b="$(sed -n 's/^branch: //p' "$d/owner")"
      t="$(sed -n 's/^since: //p' "$d/owner")"
      line="$id · $w · $b · $([ -n "$t" ] && age "$t" || echo "?")"
      if orphan "$id"; then line="$line · осиротел: задача закрыта — bl-lock.sh sweep $id"; fi
      echo "$line"
      n=$((n + 1))
    done
    # if-форма: [ ... ] && echo при n>0 возвращала 1 — who с замками
    # выходил кодом 1 под set -e
    if [ "$n" -eq 0 ]; then echo "замков нет"; fi
    ;;
  drop)
    # 2.0.0: снятие исполнителя просит подтверждения — «--take-over <ревизия>» в отказе.
    # drop — явная команда владельца замка, так что подтверждаем сами и повторяем.
    out="$(backlog task edit "$id" -s "To Do" --clear-assignees --plain 2>&1)" || {
      rev="$(printf '%s\n' "$out" | sed -n 's/.*--take-over \([A-Za-z0-9]*\).*/\1/p' | head -1)"
      [ -n "$rev" ] || { printf '%s\n' "$out" >&2; exit 1; }
      out="$(backlog task edit "$id" -s "To Do" --clear-assignees --take-over "$rev" --plain)"
    }
    printf '%s\n' "$out" | head -1
    rm -rf "${locks:?}/$id"
    echo "↩ $id возвращена в To Do, замок снят"
    ;;
  sweep)
    if [ -n "${2:-}" ]; then
      want="$(full_id "$2" 2>/dev/null || printf '%s' "$2")"
      [ -f "$locks/$want/owner" ] || { echo "замка $want нет" >&2; exit 1; }
      orphan "$want" || { echo "$want не осиротел: задача не закрыта — bl-lock.sh drop $want" >&2; exit 1; }
    else
      want=""
    fi
    for d in "$locks"/*/; do
      [ -f "$d/owner" ] || continue
      id="$(basename "$d")"
      [ -z "$want" ] || [ "$id" = "$want" ] || continue
      if orphan "$id"; then
        rm -rf "${locks:?}/${id:?}"
        echo "снят осиротевший замок $id"
      fi
    done
    ;;
  release)  # только для bl-done.sh
    rm -rf "${locks:?}/${id:?}"
    ;;
  *) echo "bl-lock.sh take|who|drop|sweep" >&2; exit 1 ;;
esac
