#!/usr/bin/env bash
# bl-lock.sh и bl-done.sh на настоящем backlog: подзадача с точкой в номере (DF-52).
# test-bl-lock.sh гоняет bl-lock.sh один, через стаб CLI; здесь CLI настоящий, и путь жалобы
# целиком: bl-done.sh <подзадача> ставит Done и снимает замок. Фикстура — временное репо с
# backlog init; живые сессии не нужны.
#   ./test-bl-lock-live.sh [каталог скриптов]   по умолчанию — каталог этого стенда
# Строка на событие (✅ или ❌), последняя строка — итог; код 1, если есть красные.
set -uo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scripts="${1:-$here}"
fail=0
ok()  { echo "✅ $*"; }
bad() { echo "❌ $*"; fail=1; }
status() {  # статус задачи из CLI
  backlog task view "$1" --json | python3 -c 'import json, sys; print(json.load(sys.stdin)["task"]["status"])'
}

fx="$(mktemp -d)"
trap 'rm -rf "$fx"' EXIT
cd "$fx" || exit 9
git init -q -b main
git -c user.email=t@t -c user.name=t commit -q --allow-empty -m init
# флаги — как в bl-wake-bite.sh: --integration-mode none с --agent-instructions несовместим
backlog init "Стенд" --defaults --integration-mode cli --agent-instructions claude \
  --task-prefix FX >init.log 2>&1 \
  || { bad "фикстура: backlog init отказал: $(head -c 200 init.log)"; echo "есть красные"; exit 1; }
backlog task create "родитель" -a "" --plain >/dev/null
backlog task create -p FX-1 "подзадача" -a "" --ac "критерий подзадачи" --plain >/dev/null
backlog task create -p FX-1 "вторая подзадача" -a "" --plain >/dev/null
backlog task create -p FX-1.1 "внук" -a "" --plain >/dev/null
sub="FX-1.1"; sub2="FX-1.2"; grand="FX-1.1.1"
[ -n "$(backlog task view "$sub" --json 2>/dev/null)" ] && ok "фикстура: CLI знает $sub" \
  || { bad "фикстура: нет $sub"; echo "есть красные"; exit 1; }

# take подзадачи коротким номером
bash "$scripts/bl-lock.sh" take 1.1 e2e >/dev/null 2>&1
[ -d ".git/bl-locks/$sub" ] && ok "take 1.1: замок стоит под bl-locks/$sub" || bad "take 1.1: замка нет"
st="$(status "$sub")"
[ "$st" = "In Progress" ] && ok "take 1.1: статус In Progress" || bad "take 1.1: статус $st"

# путь жалобы: bl-done.sh <подзадача>
backlog task edit "$sub" --check-ac 1 --final-summary "Ждёт тебя: нет. Сделано: фикстура." \
  --plain >/dev/null
if out="$(bash "$scripts/bl-done.sh" "$sub" --no-doc "фикстура" 2>&1)"; then
  ok "bl-done.sh $sub: код 0"
else
  bad "bl-done.sh $sub: код $?"
fi
printf '%s\n' "$out" | tail -3 | sed 's/^/     /'
st="$(status "$sub")"
[ "$st" = "Done" ] && ok "bl-done.sh: задача в Done" || bad "bl-done.sh: статус $st"
printf '%s\n' "$out" | grep -q "закрыта, замок снят" && ok "bl-done.sh: печатает «закрыта, замок снят»" \
  || bad "bl-done.sh: строки «закрыта, замок снят» нет"
[ ! -e ".git/bl-locks/$sub" ] && ok "bl-done.sh: замок снят" || bad "bl-done.sh: bl-locks/$sub на месте"

# drop подзадачи; drop задачи, которой нет
bash "$scripts/bl-lock.sh" take "$sub2" e2e >/dev/null 2>&1
bash "$scripts/bl-lock.sh" drop "$sub2" >/dev/null 2>&1; rc=$?
[ "$rc" -eq 0 ] && ok "drop $sub2: код 0" || bad "drop $sub2: код $rc"
st="$(status "$sub2")"
[ "$st" = "To Do" ] && ok "drop: статус To Do" || bad "drop: статус $st"
[ ! -e ".git/bl-locks/$sub2" ] && ok "drop: замок снят" || bad "drop: bl-locks/$sub2 на месте"
if bash "$scripts/bl-lock.sh" drop FX-99.1 >/dev/null 2>&1; then
  bad "drop FX-99.1 (задачи нет): прошёл"
else
  ok "drop FX-99.1 (задачи нет): отказал, код $?"
fi
[ ! -e ".git/bl-locks/FX-99.1" ] && ok "drop без задачи: замка нет" || bad "drop без задачи: замок появился"

# сирота с точкой: CLI не отвечает, снимается литерал
mkdir -p ".git/bl-locks/FX-99.1"; printf 'who: old\n' > ".git/bl-locks/FX-99.1/owner"
bash "$scripts/bl-lock.sh" release FX-99.1; rc=$?
[ "$rc" -eq 0 ] && ok "release FX-99.1 (сирота): код 0" || bad "release FX-99.1 (сирота): код $rc"
[ ! -e ".git/bl-locks/FX-99.1" ] && ok "release сироты: замок снят" || bad "release сироты: замок на месте"

# внук — две точки
bash "$scripts/bl-lock.sh" take "$grand" e2e >/dev/null 2>&1
[ -d ".git/bl-locks/$grand" ] && ok "take $grand: замок под полным ID с двумя точками" \
  || bad "take $grand: замка нет"
bash "$scripts/bl-lock.sh" release "$grand"; rc=$?
[ "$rc" -eq 0 ] && ok "release $grand: код 0" || bad "release $grand: код $rc"
[ ! -e ".git/bl-locks/$grand" ] && ok "release внука: замок снят" || bad "release внука: замок на месте"

# «.» и «..»: отказ списком, фикстура цела
for odd in . ..; do
  if o="$(bash "$scripts/bl-lock.sh" release "$odd" 2>&1)"; then
    bad "release $odd: прошёл"
  else
    grep -q "странный ID" <<<"$o" && ok "release $odd: отказан списком" \
      || bad "release $odd: отказал не списком: $o"
  fi
done
[ -f .git/HEAD ] && [ -d .git/bl-locks ] && ok "«.» и «..»: репозиторий фикстуры цел" \
  || bad "«.» и «..»: фикстура потеряна"

[ "$fail" -eq 0 ] && echo "все тесты зелёные" || { echo "есть красные"; exit 1; }
