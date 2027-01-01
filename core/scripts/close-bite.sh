#!/usr/bin/env bash
# Стенд укуса bl-close.sh (DF-73): закрытие задачи одной командой на настоящем
# backlog во временном git-репо.
#
#   bash core/scripts/close-bite.sh
#
# Границы задачи — границы стенда: настоящего gh и git push здесь нет, сети нет.
# В PATH лежат заглушки: gh ведёт PR файлами состояния в git-каталоге репо,
# git перехватывает ровно push и обновляет на месте ссылки origin (bare-репо
# стенда); остальное — настоящий git, backlog и bl-done.sh — настоящие.
# Отказы нарочитые: gh не сливает, пока стоит merge-blocked; заглушка
# scripts/land.sh не вливает, пока стоит land-fails.
#
# Правило укуса (skills/derflow/archive/bite-rule.md) действует: каждое «нет» спаяно с «есть»,
# которое даёт только работающий инструмент; сводки сверяются целой строкой.
set -u

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
command -v backlog >/dev/null || { echo "close-bite: нужен настоящий backlog в PATH" >&2; exit 1; }
ok=0; bad=0
pass() { ok=$((ok+1)); printf '✅ %s\n' "$*"; }
fail() { bad=$((bad+1)); printf '❌ %s\n' "$*"; }
out=""; rc=0
is() {  # is <ярлык> <0 если утверждение верно>
  if [ "${2:-1}" = 0 ]; then pass "$1"
  else
    fail "$1 — rc=$rc"
    printf '%s\n' "$out" | sed 's/^/       /' | head -30
  fi
}
line() { printf '%s\n' "$out" | grep -qxF -- "$1"; }   # сводка — целой строкой
has()  { printf '%s\n' "$out" | grep -qF -- "$1"; }
re()   { printf '%s\n' "$out" | grep -qE -- "$1"; }

T="$(cd "$(mktemp -d)" && pwd -P)"; trap 'rm -rf "$T"' EXIT   # физический: git отдаёт его же
bin="$T/stubs"; mkdir "$bin"
export CLOSE_BITE_GIT="$(command -v git)"

# Заглушка git: вызовы push пишет в push.log и отдаёт настоящему git — origin
# это bare-репо стенда, сети нет.
cat > "$bin/git" <<'STUB'
#!/usr/bin/env bash
dir=.; cmd="${1:-}"
if [ "$cmd" = -C ]; then dir="$2"; cmd="${3:-}"; fi
if [ "$cmd" = push ]; then
  src="$(cd "$dir" && pwd -P)"
  s="$("$CLOSE_BITE_GIT" -C "$src" rev-parse --path-format=absolute --git-common-dir)/close-bite"; mkdir -p "$s"
  echo "push dir=$src branch=$("$CLOSE_BITE_GIT" -C "$src" rev-parse --abbrev-ref HEAD)" >> "$s/push.log"
fi
exec "$CLOSE_BITE_GIT" "$@"
STUB
# Заглушка gh: PR один на репо; view без PR — ошибка, как у настоящего.
cat > "$bin/gh" <<'STUB'
#!/usr/bin/env bash
s="$("$CLOSE_BITE_GIT" rev-parse --path-format=absolute --git-common-dir)/close-bite"; mkdir -p "$s"
echo "gh $*" >> "$s/gh.log"
case "$1 $2" in
  "pr view")
    [ -f "$s/pr-created" ] || { echo "no pull requests found for branch" >&2; exit 1; }
    if [ -f "$s/pr-merged" ]; then echo "MERGED $(cat "$s/pr-merged")"
    else echo "OPEN $("$CLOSE_BITE_GIT" rev-parse HEAD)"; fi ;;
  "pr create") : > "$s/pr-created"; rm -f "$s/pr-merged"; echo "https://stub.invalid/owner/repo/pull/1" ;;
  "pr merge")
    if [ -f "$s/merge-blocked" ]; then echo "X merges are temporarily disabled" >&2; exit 1; fi
    "$CLOSE_BITE_GIT" rev-parse HEAD > "$s/pr-merged"
    "$CLOSE_BITE_GIT" push -q origin HEAD:main 2>/dev/null || true; echo "✓ Merged pull request #1" ;;
  *) echo "gh-заглушка: не умею: $*" >&2; exit 1 ;;
esac
STUB
chmod +x "$bin/git" "$bin/gh"

run() {  # run <cwd> -- <аргументы bl-close.sh> → $out, $rc
  local wd="$1"; shift 2
  out="$(cd "$wd" && PATH="$bin:$PATH" "$here/bl-close.sh" "$@" 2>&1)"; rc=$?
}
# mkrepo <имя> → путь: репо с origin → bare-репо стенда, кодом, чужим файлом,
# подкаталогом, backlog и задачей TASK-1 (AC не отмечен, итог пуст)
mkrepo() {
  local r="$T/$1"
  git init -q --bare "$r.git"
  git init -q -b main "$r"
  git -C "$r" config user.email bite@t; git -C "$r" config user.name bite
  git -C "$r" remote add origin "$r.git"
  echo было > "$r/code.txt"; echo чужое > "$r/foreign.txt"; mkdir "$r/sub"; echo было > "$r/sub/b.txt"
  git -C "$r" add -A; git -C "$r" commit -q -m init
  (cd "$r" && backlog init "Стенд" --defaults --include-remote false >/dev/null 2>&1) \
    || { echo "close-bite: backlog init не удался в $r" >&2; exit 1; }
  git -C "$r" add -A; git -C "$r" commit -q -m backlog
  (cd "$r" && backlog task create "Стенд" -d "задача стенда" --ac "критерий" --plain >/dev/null) || exit 1
  git -C "$r" add -A; git -C "$r" commit -q -m task
  echo "$r"
}
ready() { (cd "$1" && backlog task edit TASK-1 --check-ac 1 --final-summary "Итог стенда: проверено" --plain >/dev/null); }
json()  { (cd "$1" && backlog task view TASK-1 --json) | python3 -c 'import json, sys; print(json.load(sys.stdin)["task"]["'"$2"'"])'; }
commits() { git -C "$1" rev-list --count HEAD; }
files_of() { git -C "$1" -c core.quotePath=false diff-tree --no-commit-id --name-only -r "$2" | sort; }
st() { echo "$1/.git/close-bite/$2"; }
gh_log() { [ -f "$(st "$1" gh.log)" ] && tr '\n' '|' < "$(st "$1" gh.log)"; }
land_log() { [ -f "$(st "$1" land.log)" ] && cat "$(st "$1" land.log)"; }
push_n() { [ -f "$(st "$1" push.log)" ] && { grep -c '^push ' "$(st "$1" push.log)" || true; } || echo 0; }
push_dir() { [ -f "$(st "$1" push.log)" ] && sed -n 's/^push dir=\(.*\) branch=.*/\1/p' "$(st "$1" push.log)"; }
why="доке нечего добавить: только скрипт"

# ── A. Успех: отказ bl-done → готова → --pr; чужая грязь; повтор; подкаталог ──
A="$(mkrepo a)"; git -C "$A" checkout -q -b br; task="$(json "$A" path)"; n="$(commits "$A")"
echo стало > "$A/code.txt"; echo чужая правка > "$A/foreign.txt"; echo лишний > "$A/untracked.txt"
run "$A" -- TASK-1 -m "TASK-1: код" --pr -- code.txt
[ "$rc" -ne 0 ]; is "A1 bl-done отказал: код ≠ 0" $?
line '❌ сделано: ничего; осталось: bl-done, коммит, pr'; is "A1 названо оставшееся" $?
has 'не отмечен'; is "A1 причина — от настоящего bl-done (AC не отмечен)" $?
[ "$(commits "$A")" = "$n" ]; is "A1 коммита нет" $?
[ "$(json "$A" status)" = "To Do" ]; is "A1 задача не закрыта" $?
{ [ ! -e "$(st "$A" gh.log)" ] && [ ! -e "$(st "$A" push.log)" ]; }; is "A1 ни PR, ни push: заглушки не звали" $?

ready "$A"
(cd "$A" && backlog doc create "сшивка" --plain >/dev/null && backlog doc edit doc-1 --content "как устроено: стало" >/dev/null) \
  || fail "A2 фикстура: дока не завелась"
doc="backlog/docs/сшивка.md"
run "$A" -- TASK-1 -m "TASK-1: код" --pr -- code.txt "$doc"
[ "$rc" -eq 0 ]; is "A2 успех: код 0" $?
line '✅ сделано: bl-done, коммит, pr'; is "A2 сделано названо" $?
[ "$(files_of "$A" HEAD)" = "$(printf '%s\n' code.txt "$doc" "$task" | sort)" ]
is "A2 коммит — ровно названные пути и файл задачи" $?
[ "$(git -C "$A" status --porcelain -- foreign.txt)" = " M foreign.txt" ]
is "A2 чужая правка осталась грязной в дереве" $?
re '^ +M foreign\.txt$'; is "A2 чужая правка названа в выводе" $?
{ git -C "$A" diff --quiet HEAD -- "$task" && grep -qx 'status: Done' "$A/$task"; }
is "A2 закоммичен файл задачи, уже Done" $?
[ "$(gh_log "$A")" = 'gh pr view --json state,headRefOid --jq .state+" "+.headRefOid|gh pr create --fill|gh pr merge --merge|' ]
is "A2 PR: не нашёл → создал → влил, ровно по разу" $?
[ "$(git -C "$A.git" rev-parse br)" = "$(git -C "$A" rev-parse HEAD)" ]; is "A2 push дошёл до origin" $?

run "$A" -- TASK-1 -m "TASK-1: код" --pr -- code.txt "$doc"
[ "$rc" -eq 0 ]; is "A3 повтор на закрытой: код 0" $?
line '✅ сделано: bl-done, pr'; is "A3 повтор: коммит пропущен, PR учтён" $?
has 'нечего коммитить — пропуск'; is "A3 нечего коммитить — не ошибка" $?
[ "$(commits "$A")" = "$((n + 1))" ]; is "A3 второго коммита нет" $?
[ "$(gh_log "$A")" = 'gh pr view --json state,headRefOid --jq .state+" "+.headRefOid|gh pr create --fill|gh pr merge --merge|gh pr view --json state,headRefOid --jq .state+" "+.headRefOid|' ]
is "A3 второго PR и второго слияния нет" $?

echo ещё > "$A/sub/b.txt"
run "$A/sub" -- TASK-1 -m "TASK-1: подкаталог" -- b.txt
[ "$rc" -eq 0 ]; is "A4 из подкаталога: код 0" $?
line '✅ сделано: bl-done, коммит, push'; is "A4 без флагов при origin — push всё равно" $?
[ "$(files_of "$A" HEAD)" = "sub/b.txt" ]; is "A4 путь от cwd закоммичен" $?

n2="$(commits "$A")"
run "$A" -- TASK-1 -m "TASK-1: код"
{ [ "$rc" -eq 2 ] && has 'нужно -m'; }; is "A5 без «--»: код 2 и подсказка" $?
run "$A" -- TASK-1 -- code.txt
{ [ "$rc" -eq 2 ] && has 'нужно -m'; }; is "A5 без -m: код 2" $?
run "$A" -- TASK-1 -m "TASK-1: код" --pr --push -- code.txt
{ [ "$rc" -eq 2 ] && has 'только с --ff'; }; is "A5 --pr --push: код 2" $?
run "$A" -- TASK-1 -m "TASK-1: код" --ff --pr -- code.txt
{ [ "$rc" -eq 2 ] && has 'влитие одно'; }; is "A5 --ff и --pr разом: код 2" $?
run "$A" -- TASK-1 -m "TASK-1: код" --no-doc -- code.txt
[ "$rc" -ne 0 ]; is "A5 --no-doc без причины: код ≠ 0" $?
run "$A" -- TASK-1 -m "TASK-1: код" code.txt
{ [ "$rc" -eq 2 ] && has 'пути идут после --'; }; is "A5 путь без «--»: код 2" $?
[ "$(commits "$A")" = "$n2" ]; is "A5 ошибки синтаксиса ничего не коммитят" $?

# ── B. Отказ влития → повторный запуск без второго коммита и второго PR ──
B="$(mkrepo b)"; git -C "$B" checkout -q -b br; task_b="$(json "$B" path)"; ready "$B"; n="$(commits "$B")"
echo стало > "$B/code.txt"; mkdir -p "$(dirname "$(st "$B" x)")"; : > "$(st "$B" merge-blocked)"
run "$B" -- TASK-1 -m "TASK-1: код" --no-doc "$why" --pr -- code.txt
[ "$rc" -ne 0 ]; is "B1 слияние отказало: код ≠ 0" $?
line '❌ сделано: bl-done, коммит; осталось: pr'; is "B1 названо оставшееся" $?
[ "$(commits "$B")" = "$((n + 1))" ]; is "B1 коммит остался" $?
{ [ -e "$(st "$B" pr-created)" ] && [ ! -e "$(st "$B" pr-merged)" ]; }; is "B1 PR создан и не влит" $?
rm "$(st "$B" merge-blocked)"
run "$B" -- TASK-1 -m "TASK-1: код" --no-doc "$why" --pr -- code.txt
[ "$rc" -eq 0 ]; is "B2 повтор: код 0" $?
line '✅ сделано: bl-done, pr'; is "B2 повтор: без второго коммита, PR довлит" $?
has 'нечего коммитить — пропуск'; is "B2 нечего коммитить — пропуск" $?
[ "$(commits "$B")" = "$((n + 1))" ]; is "B2 второго коммита нет" $?
{ [ -e "$(st "$B" pr-merged)" ] && [ "$(grep -c '^gh pr create' "$(st "$B" gh.log)")" = 1 ] \
  && [ "$(grep -c '^gh pr merge' "$(st "$B" gh.log)")" = 2 ]; }
is "B2 второй PR не создан, прежний влит" $?
[ "$(grep -cxF "Дока не менялась: $why" "$B/$task_b")" = 1 ]; is "B2 заметка «Дока не менялась» одна на два запуска" $?

# ── C. --ff: из ворктри, из корня, не fast-forward, с --push ──
C="$(mkrepo c)"; W="$C-wt"; task_c="$(json "$C" path)"
git -C "$C" worktree add -q -b feat "$W" main || fail "C фикстура: ворктри не добавилась"
ready "$W"; echo стало > "$W/code.txt"
run "$W" -- TASK-1 -m "TASK-1: код" --no-doc "$why" --ff -- code.txt
[ "$rc" -eq 0 ]; is "C1 --ff из ворктри: код 0" $?
line '✅ сделано: bl-done, коммит, ff, push'; is "C1 сделано названо, push без флага" $?
[ "$(git -C "$C.git" rev-parse main)" = "$(git -C "$W" rev-parse HEAD)" ]; is "C1 коммит в origin" $?
[ "$(git -C "$C" rev-parse main)" = "$(git -C "$W" rev-parse HEAD)" ]; is "C1 корень продвинут до HEAD ворктри" $?
git -C "$C" worktree list --porcelain | grep -qx "worktree $W"; is "C1 ворктри на месте" $?
git -C "$C" show-ref --verify -q refs/heads/feat; is "C1 ветка на месте" $?
[ -z "$(git -C "$C" status --porcelain)" ]; is "C1 фикстура: корень чист после ff" $?

run "$C" -- TASK-1 -m "TASK-1: код" --no-doc "$why" --ff -- code.txt
[ "$rc" -eq 0 ]; is "C2 из самого корня: код 0" $?
line '✅ сделано: bl-done, push'; is "C2 из корня: нечего коммитить, ff пропущен" $?
[ "$(grep -cxF "Дока не менялась: $why" "$C/$task_c")" = 1 ]; is "C2 заметка одна на два запуска" $?

root0="$(git -C "$C" rev-parse main)"; wt0="$(git -C "$W" rev-parse HEAD)"; wt_n="$(commits "$W")"
git -C "$C" commit -q --allow-empty -m "чужой коммит в корне"; echo ещё > "$W/code.txt"
run "$W" -- TASK-1 -m "TASK-1: ещё" --no-doc "$why" --ff -- code.txt
[ "$rc" -ne 0 ]; is "C3 не fast-forward: код ≠ 0" $?
line '❌ сделано: bl-done, коммит; осталось: ff, push'; is "C3 названо оставшееся" $?
[ "$(git -C "$C.git" rev-parse main)" = "$root0" ]; is "C3 разошедшийся корень: в origin ничего не ушло" $?
{ [ "$(git -C "$C" rev-parse main)" != "$(git -C "$W" rev-parse HEAD)" ] \
  && [ "$(git -C "$C" rev-parse main)" != "$root0" ]; }; is "C3 корень не тронут" $?
{ [ "$(git -C "$W" rev-parse HEAD~1)" = "$wt0" ] && [ "$(commits "$W")" = "$((wt_n + 1))" ]; }
is "C3 ворктри не перебазирован: свой коммит поверх прежнего" $?
git -C "$C" reset -q --hard "$root0"
run "$W" -- TASK-1 -m "TASK-1: ещё" --no-doc "$why" --ff -- code.txt
[ "$rc" -eq 0 ]; is "C3 после снятия помехи: код 0" $?
line '✅ сделано: bl-done, ff, push'; is "C3 повтор: без второго коммита, довлито" $?
{ [ "$(git -C "$C" rev-parse main)" = "$(git -C "$W" rev-parse HEAD)" ] \
  && [ "$(commits "$W")" = "$((wt_n + 1))" ]; }; is "C3 корень продвинут, коммит один" $?

echo ещё раз > "$W/code.txt"
run "$W" -- TASK-1 -m "TASK-1: ещё раз" --no-doc "$why" --ff --push -- code.txt
[ "$rc" -eq 0 ]; is "C4 --ff --push: код 0" $?
line '✅ сделано: bl-done, коммит, ff, push'; is "C4 сделано названо" $?
[ "$(git -C "$C.git" rev-parse main)" = "$(git -C "$C" rev-parse main)" ]; is "C4 push дошёл до origin" $?
[ "$(push_dir "$C" | tail -1)" = "$C" ]; is "C4 push — из корня" $?
git -C "$C" worktree list --porcelain | grep -qx "worktree $W"; is "C4 ворктри не снят" $?

# ── D. Без флагов и есть scripts/land.sh ──
D="$(mkrepo d)"; task_d="$(json "$D" path)"
mkdir "$D/scripts"
cat > "$D/scripts/land.sh" <<'STUB'
#!/usr/bin/env bash
# Заглушка land.sh: пишет вызов и, если не отказано, вливает HEAD в develop.
s="$(git rev-parse --path-format=absolute --git-common-dir)/close-bite"; mkdir -p "$s"
echo "land.sh cwd=$(pwd -P) args=[$*]" >> "$s/land.log"
if [ -f "$s/land-fails" ]; then echo "land: гейт красный" >&2; exit 1; fi
git update-ref refs/remotes/origin/develop "$(git rev-parse HEAD)"
echo "land-заглушка: влито в develop"
STUB
chmod +x "$D/scripts/land.sh"; git -C "$D" add scripts; git -C "$D" commit -q -m land
n="$(commits "$D")"; echo стало > "$D/code.txt"
run "$D" -- TASK-1 -m "TASK-1: код" --no-doc "$why" --push -- code.txt
line '❌ сделано: ничего; осталось: bl-done, коммит, land.sh, push'; is "D0 отказ bl-done называет и land.sh, и push" $?
ready "$D"
run "$D" -- TASK-1 -m "TASK-1: код" --no-doc "$why" --push -- code.txt
[ "$rc" -eq 0 ]; is "D1 успех: код 0" $?
line '✅ сделано: bl-done, коммит, land.sh, push'; is "D1 сделано названо" $?
has 'land-заглушка: влито в develop'; is "D1 вывод land.sh идёт напрямую, не проглатывается" $?
[ "$(land_log "$D")" = "land.sh cwd=$D args=[]" ]; is "D1 land.sh один, из корня, без аргументов" $?
[ "$(push_dir "$D")" = "$D" ]; is "D1 push — из корня" $?
run "$D" -- TASK-1 -m "TASK-1: код" --no-doc "$why" -- code.txt
[ "$rc" -eq 0 ]; is "D2 повтор, HEAD уже в develop: код 0" $?
line '✅ сделано: bl-done'; is "D2 повтор: нечего коммитить, land.sh пропущен" $?
{ [ "$(land_log "$D")" = "land.sh cwd=$D args=[]" ] && [ "$(commits "$D")" = "$((n + 1))" ] \
  && [ "$(grep -cxF "Дока не менялась: $why" "$D/$task_d")" = 1 ]; }
is "D2 land.sh второй раз не зван, коммит и заметка не задвоены" $?
echo ещё > "$D/code.txt"; : > "$(st "$D" land-fails)"
run "$D" -- TASK-1 -m "TASK-1: ещё" --no-doc "$why" --push -- code.txt
[ "$rc" -ne 0 ]; is "D3 land.sh отказал: код ≠ 0" $?
line '❌ сделано: bl-done, коммит; осталось: land.sh, push'; is "D3 названо оставшееся" $?
{ [ "$(commits "$D")" = "$((n + 2))" ] && [ "$(push_n "$D")" = 1 ]; }
is "D3 коммит остался, push не было" $?
rm "$(st "$D" land-fails)"
run "$D" -- TASK-1 -m "TASK-1: ещё" --no-doc "$why" --push -- code.txt
[ "$rc" -eq 0 ]; is "D3 повтор: код 0" $?
line '✅ сделано: bl-done, land.sh, push'; is "D3 повтор: без второго коммита, довлито и отправлено" $?
[ "$(commits "$D")" = "$((n + 2))" ]; is "D3 второго коммита нет" $?
[ "$(push_n "$D")" = 2 ]; is "D3 push ушёл — второй раз не повторяется" $?

# ── E. Находки ревью: удаление, старый PR, ствол, push, забытая дока ──
E="$(mkrepo e)"; git -C "$E" checkout -q -b br; ready "$E"; : > "$E/new.txt"
mkdir -p "$(dirname "$(st "$E" x)")"; : > "$(st "$E" merge-blocked)"
rm "$E/foreign.txt"; git -C "$E" mv code.txt moved.txt
run "$E" -- TASK-1 -m "TASK-1: удаление" --no-doc "$why" --pr -- foreign.txt code.txt moved.txt
line '❌ сделано: bl-done, коммит; осталось: pr'; is "E1 удаление и git mv коммитятся с первого раза" $?
[ -z "$(git -C "$E" ls-files foreign.txt code.txt)" ]; is "E1 удалённого в индексе нет" $?
rm "$(st "$E" merge-blocked)"
run "$E" -- TASK-1 -m "TASK-1: удаление" --no-doc "$why" --pr -- foreign.txt code.txt moved.txt
line '✅ сделано: bl-done, pr'; is "E1 повтор после отказа не падает на удалённом пути" $?
echo ещё > "$E/moved.txt"
run "$E" -- TASK-1 -m "TASK-1: после PR" --no-doc "$why" --pr -- moved.txt
{ line '✅ сделано: bl-done, коммит, pr' && [ "$(grep -c '^gh pr create' "$(st "$E" gh.log)")" = 2 ] \
  && [ "$(cat "$(st "$E" pr-merged)")" = "$(git -C "$E" rev-parse HEAD)" ]; }
is "E2 прежний PR влит — новый коммит получает новый PR" $?
n="$(commits "$E")"; git -C "$E" checkout -q main
run "$E" -- TASK-1 -m x --pr -- code.txt
{ [ "$rc" -eq 2 ] && has 'мимо PR'; }; is "E3 --pr со ствола: код 2" $?
git -C "$E" checkout -q br
run "$E" -- TASK-1 -m x --ff -- moved.txt
{ [ "$rc" -eq 2 ] && has 'не ствол'; }; is "E4 --ff при ветке в корне: код 2" $?
git -C "$E" checkout -q main; git -C "$E" worktree add -q "$E-wt" br; echo wt > "$E-wt/moved.txt"
p="$(push_n "$E")"; n="$(commits "$E-wt")"
run "$E-wt" -- TASK-1 -m "TASK-1: wt" --no-doc "$why" --push -- moved.txt
{ [ "$rc" -eq 2 ] && has 'добавь --ff или --pr' && [ "$(push_n "$E")" = "$p" ] && [ "$(commits "$E-wt")" = "$n" ]; }
is "E5 из ворктри без влития — отказ: ни коммита, ни push" $?

# ── G. Не запушено — не закрыто; PR догоняет корень ──
G="$(mkrepo g)"; ready "$G"; echo стало > "$G/code.txt"
git -C "$G" remote set-url origin "$T/нет-такого.git"
run "$G" -- TASK-1 -m "TASK-1: код" --no-doc "$why" -- code.txt
{ [ "$rc" -ne 0 ] && line '❌ сделано: bl-done, коммит; осталось: push'; }; is "G1 push не прошёл — не закрыто" $?
git -C "$G" remote set-url origin "$G.git"; git -C "$G" push -q origin main
git -C "$G" worktree add -q -b feat "$G-wt" main; echo ещё > "$G-wt/code.txt"
run "$G-wt" -- TASK-1 -m "TASK-1: pr" --no-doc "$why" --pr -- code.txt
{ [ "$rc" -eq 0 ] && [ "$(git -C "$G" rev-parse main)" = "$(git -C "$G-wt" rev-parse HEAD)" ]; }
is "G2 --pr: корень догнал ствол origin" $?

F="$(mkrepo f)"; ready "$F"; echo стало > "$F/code.txt"
(cd "$F" && backlog doc create "сшивка" --plain >/dev/null) || fail "F фикстура: дока"
run "$F" -- TASK-1 -m "TASK-1: код" -- code.txt
line '❌ сделано: bl-done, коммит; осталось: коммит доки (назови её после --), push'; is "F1 забытая дока: отказ до влития" $?
run "$F" -- TASK-1 -m "TASK-1: код" -- code.txt "backlog/docs/сшивка.md"
[ "$rc" -eq 0 ]; is "F2 с названной докой проходит" $?
run "$F" -- TASK-1 -m "TASK-1: код" --no-doc $'первое\n\nвторое' -- code.txt
grep -q 'второе' "$F/$(json "$F" path)"; is "F3 причина с пустой строкой записана" $?

printf 'close-bite: ✅ %d ❌ %d\n' "$ok" "$bad"
[ "$bad" -eq 0 ]
