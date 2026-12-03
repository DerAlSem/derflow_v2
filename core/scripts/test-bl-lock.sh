#!/usr/bin/env bash
# Тесты bl-lock.sh на временном git-окружении (DK-11, RFC agent-sessions
# v2 §3.1/§18A). Живые сессии не нужны: ZCODE_SESSION_ID подставляется env.
# ID любой формы (AC#7–AC#9): стаб backlog отвечает на task view --json полным ID.
#   ./test-bl-lock.sh
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fail=0
ok()  { echo "✅ $*"; }
bad() { echo "❌ $*"; fail=1; }

# Временное окружение: git-репо + стаб backlog впереди PATH.
env_dir="$(mktemp -d)"
trap 'rm -rf "$env_dir"' EXIT
bin="$env_dir/bin"; mkdir "$bin"
# Стаб: task view <ID> --json — как CLI, короткий (T1) приходит полным (DF-T1),
# полный — как есть; ID со словом GONE, а также «.» и «..» — задачи нет.
cat > "$bin/backlog" <<'STUB'
#!/usr/bin/env bash
echo "stub: backlog $*" >> "${STUB_LOG:-/dev/null}"
if [ "$1 $2" = "task view" ]; then
  case "$3" in *GONE*|.|..) echo "task not found" >&2; exit 1 ;; esac
  case "$3" in
    *DONE*) printf '{"task":{"id":"DF-%s","status":"Done","archived":false}}\n' "${3#DF-}" ;;
    *ARCH*) printf '{"task":{"id":"DF-%s","status":"To Do","archived":true}}\n' "${3#DF-}" ;;
    *) printf '{"task":{"id":"DF-%s","status":"In Progress","archived":false}}\n' "${3#DF-}" ;;
  esac
else
  echo "ok"
fi
STUB
chmod +x "$bin/backlog"
repo="$env_dir/repo"
git init -q -b main "$repo"
git -C "$repo" -c user.email=t@t -c user.name=t commit -q --allow-empty -m init
# macOS: mktemp отдаёт /var/..., git — физический /private/var/...
repo_real="$(cd "$repo" && pwd -P)"

# run <cwd> [присвоения/env-флаги...] -- <аргументы bl-lock.sh>
run() {
  local wd="$1"; shift
  local -a pre=()
  while [ "$1" != -- ]; do pre+=("$1"); shift; done
  shift
  ( cd "$wd" && env ${pre[@]+"${pre[@]}"} PATH="$bin:$PATH" \
      "$here/bl-lock.sh" "$@" )
}
locks="$repo/.git/bl-locks"
# owner_of <ID любой формы>: замок лежит под полным ID (DF-T1)
owner_of() { cat "$locks/DF-${1#DF-}/owner"; }
# no_lock <ID>: замка нет ни под полным, ни под коротким именем
no_lock() { [ ! -e "$locks/DF-$1" ] && [ ! -e "$locks/$1" ]; }

# AC#1: переменная есть → owner содержит session: + прежние поля
run "$repo" ZCODE_SESSION_ID=sess_1111 -- take T1 alice >/dev/null
o="$(owner_of T1)"
for line in 'who: alice' 'branch: main' "tree: $repo_real" 'session: sess_1111'; do
  grep -qx "$line" <<<"$o" && ok "T1 owner: $line" || bad "T1 owner нет: $line"
done
grep -Eq '^since: [0-9]+$' <<<"$o" && ok "T1 owner: since — число" \
  || bad "T1 owner: since не число"

# AC#2: переменной нет / пуста → строки session: нет, take не меняется
run "$repo" -u ZCODE_SESSION_ID -- take T2u bob >/dev/null
o="$(owner_of T2u)"
grep -q '^session:' <<<"$o" && bad "T2u: session: появился без переменной" \
  || ok "T2u: переменной нет — session: нет"
run "$repo" ZCODE_SESSION_ID= -- take T2e carol >/dev/null
o="$(owner_of T2e)"
grep -q '^session:' <<<"$o" && bad "T2e: session: появился при пустой" \
  || ok "T2e: переменная пуста — session: нет"

# AC#3: старый формат owner без session: валиден, who и drop без миграции
mkdir -p "$locks/DF-T3"
printf 'who: dave\nbranch: main\ntree: %s\nsince: 100\n' "$repo" > "$locks/DF-T3/owner"
# вывод — сначала в переменную: grep -q закрывает трубу на первой строке, а who под pipefail
# читает это как аварию, как только T3 не последний замок
o="$(run "$repo" -u ZCODE_SESSION_ID -- who)"
grep -q '^DF-T3 · dave ·' <<<"$o" \
  && ok "T3: who видит старый замок" || bad "T3: who сломался на старом формате"
o="$(owner_of T3)"
run "$repo" -u ZCODE_SESSION_ID -- drop T3 >/dev/null
[ ! -e "$locks/T3" ] && ok "T3: drop старого замка без миграции" \
  || bad "T3: drop старого замка не сработал"

# AC#4: конфликт — код 3, чужой owner (и его session:) не перезаписан
run "$repo" ZCODE_SESSION_ID=sess_a -- take T4 eve >/dev/null
if run "$repo" ZCODE_SESSION_ID=sess_b -- take T4 mallory >/dev/null 2>&1; then
  bad "T4: второй take прошёл вместо конфликта"
else
  rc=$?
  [ "$rc" -eq 3 ] && ok "T4: конфликт с кодом 3" || bad "T4: код $rc вместо 3"
fi
o="$(owner_of T4)"
grep -qx 'session: sess_a' <<<"$o" && ok "T4: чужой session: цел" \
  || bad "T4: чужой session: перезаписан"
grep -qx 'who: eve' <<<"$o" && ok "T4: чужой who цел" || bad "T4: чужой who перезаписан"

# AC#5: два take в одной сессии → одинаковый ID, состояние раздельно
run "$repo" ZCODE_SESSION_ID=sess_same -- take T5a frank >/dev/null
run "$repo" ZCODE_SESSION_ID=sess_same -- take T5b grace >/dev/null
grep -qx 'session: sess_same' <<<"$(owner_of T5a)" \
  && grep -qx 'session: sess_same' <<<"$(owner_of T5b)" \
  && ok "T5: один ID в обоих замках" || bad "T5: ID разошёлся по замкам"
grep -qx 'who: grace' <<<"$(owner_of T5b)" && ok "T5: владельцы независимы" \
  || bad "T5: замки слились"

# AC#6: release удаляет замок целиком, исторической записи нет
run "$repo" -- release T5a
[ ! -e "$locks/T5a" ] && ok "T5a: release — замка нет" \
  || bad "T5a: release оставил след"
[ -e "$locks/T5a/session" ] && bad "T5a: история сессии сохранилась"

# AC#1 (хвост): who не ломается на замке с session:
run "$repo" ZCODE_SESSION_ID=sess_1111 -- who >/dev/null \
  && ok "who: замки с session: читаются" || bad "who: упал на session:"

# AC#7: ID любой формы — один замок: второй take (в обе стороны) — код 3, владелец цел
run "$repo" ZCODE_SESSION_ID=sess_7 -- take T7 alice >/dev/null
[ -e "$locks/T7" ] && bad "T7: take коротким назвал замок коротким ID" \
  || ok "T7: take T7 — замок под полным ID"
if run "$repo" -- take DF-T7 mallory >/dev/null 2>&1; then
  bad "T7: второй take полным ID прошёл вместо конфликта"
else
  rc=$?; [ "$rc" -eq 3 ] && ok "T7: конфликт короткий → полный с кодом 3" || bad "T7: код $rc вместо 3"
fi
grep -qx 'who: alice' <<<"$(owner_of T7)" && ok "T7: первый владелец цел" \
  || bad "T7: первый владелец перезаписан"
run "$repo" -- take DF-T7b dan >/dev/null
if run "$repo" -- take T7b mallory >/dev/null 2>&1; then
  bad "T7b: второй take коротким прошёл вместо конфликта"
else
  rc=$?; [ "$rc" -eq 3 ] && ok "T7b: конфликт полный → короткий с кодом 3" || bad "T7b: код $rc вместо 3"
fi

# AC#8: drop и release любой формой снимают замок, взятый любой формой
run "$repo" -- take DF-T8 alice >/dev/null
run "$repo" -- drop T8 >/dev/null
no_lock T8 && ok "T8: drop коротким снял замок, взятый полным" \
  || bad "T8: drop коротким не снял замок"
run "$repo" -- take T9 bob >/dev/null
run "$repo" -- drop DF-T9 >/dev/null
no_lock T9 && ok "T9: drop полным снял замок, взятый коротким" \
  || bad "T9: drop полным не снял замок"
run "$repo" -- take DF-T10 carol >/dev/null
run "$repo" -- release T10
no_lock T10 && ok "T10: release коротким снял замок, взятый полным" \
  || bad "T10: release коротким не снял замок"

# AC#9: ID, которого CLI не нашёл, — отказ до mkdir: замка нет
if run "$repo" -- take GONE1 dave >/dev/null 2>&1; then
  bad "GONE1: take без задачи прошёл"
else
  ok "GONE1: take без задачи отказал"
fi
[ ! -e "$locks"/*GONE* ] 2>/dev/null && ok "GONE1: замка нет" || bad "GONE1: остался замок"
# без ID — отказ: проверка ${2:?} переехала в подстановку и оттуда обязана ронять скрипт
if run "$repo" -- take >/dev/null 2>&1; then bad "без ID: take прошёл"; else ok "без ID: take отказал"; fi

# AC#10: release замка, задачи которого уже нет (сирота даша; замок пережил архив), — CLI не
# ответил JSON, замок снимается литералом, код 0. Регрессия 872b1e4: release требовал задачу
# и оставлял замок — 5 падений TakeDropTests даша, 28.11.2026. take и drop такой ID не берут.
# release_gone <ID любой формы> <метка>: код 0 и замка нет ни под полным, ни под коротким
release_gone() {
  if run "$repo" -- release "$1"; then
    no_lock "$1" && ok "$2: release без задачи снял замок ($1)" \
      || bad "$2: release вернул 0, а замок ($1) на месте"
  else
    bad "$2: release без задачи упал, код $? ($1)"
  fi
}
mkdir -p "$locks/DF-GONE9"; printf 'who: old\n' > "$locks/DF-GONE9/owner"
release_gone DF-GONE9 GONE9
mkdir -p "$locks/GONE8"; printf 'who: old\n' > "$locks/GONE8/owner"   # каталог назван литералом
release_gone GONE8 GONE8
if run "$repo" -- release GONE8; then ok "GONE8: повторный release — код 0"; \
  else bad "GONE8: повторный release упал, код $?"; fi
mkdir -p "$locks/DF-GONE11"; printf 'who: keep\n' > "$locks/DF-GONE11/owner"
if run "$repo" -- release "GONE/../x" >/dev/null 2>&1; then
  bad "GONE11: release со странным ID прошёл"
else
  ok "GONE11: release со странным ID отказал"
fi
[ -f "$locks/DF-GONE11/owner" ] && ok "GONE11: соседний замок цел" || bad "GONE11: замок потерян"

# AC#11 (DF-52): подзадача — номер с точкой (DF-30.1). take и drop точку принимали всегда:
# их ID — ответ CLI. Отказывал один release: белый список пути к rm пропускал буквы, цифры и
# дефис, и bl-done.sh подзадачи ставил Done и падал на «странный ID» с живым замком
# (29.11.2026). Замок родителя T11 здесь же — контроль: действия над T11.N его не трогают.
run "$repo" -- take T11 alice >/dev/null
run "$repo" -- take T11.1 bob >/dev/null
[ -f "$locks/DF-T11.1/owner" ] && ok "T11.1: take коротким — замок под полным ID с точкой" \
  || bad "T11.1: take коротким не поставил замок"
if run "$repo" -- take DF-T11.1 mallory >/dev/null 2>&1; then
  bad "T11.1: второй take полным ID прошёл вместо конфликта"
else
  rc=$?; [ "$rc" -eq 3 ] && ok "T11.1: конфликт короткий → полный с кодом 3" || bad "T11.1: код $rc вместо 3"
fi
grep -qx 'who: bob' <<<"$(owner_of T11.1)" && ok "T11.1: первый владелец цел" \
  || bad "T11.1: первый владелец перезаписан"
if run "$repo" -- release T11.1; then
  ok "T11.1: release коротким — код 0"
else
  bad "T11.1: release коротким упал, код $?"
fi
no_lock T11.1 && ok "T11.1: release коротким снял замок подзадачи" \
  || bad "T11.1: release коротким не снял замок"
run "$repo" -- take DF-T11.2 carol >/dev/null
if run "$repo" -- take T11.2 mallory >/dev/null 2>&1; then
  bad "T11.2: второй take коротким прошёл вместо конфликта"
else
  rc=$?; [ "$rc" -eq 3 ] && ok "T11.2: конфликт полный → короткий с кодом 3" || bad "T11.2: код $rc вместо 3"
fi
if run "$repo" -- release DF-T11.2; then
  ok "T11.2: release полным — код 0"
else
  bad "T11.2: release полным упал, код $?"
fi
no_lock T11.2 && ok "T11.2: release полным снял замок подзадачи" \
  || bad "T11.2: release полным не снял замок"
run "$repo" -- take T11.3 dan >/dev/null
run "$repo" -- drop DF-T11.3 >/dev/null
no_lock T11.3 && ok "T11.3: drop полным снял замок подзадачи, взятый коротким" \
  || bad "T11.3: drop полным не снял замок"
run "$repo" -- take DF-T11.4 eve >/dev/null
run "$repo" -- drop T11.4 >/dev/null
no_lock T11.4 && ok "T11.4: drop коротким снял замок подзадачи, взятый полным" \
  || bad "T11.4: drop коротким не снял замок"
[ -f "$locks/DF-T11/owner" ] && ok "T11: замок родителя цел" || bad "T11: замок родителя потерян"
run "$repo" -- release T11 >/dev/null

# подзадача-сирота: CLI не ответил, замок назван литералом с точкой
mkdir -p "$locks/DF-GONE12.1"; printf 'who: old\n' > "$locks/DF-GONE12.1/owner"
release_gone DF-GONE12.1 GONE12.1

# точка в списке открыла дорогу «.» и «..» — это сам bl-locks и его родитель; оба режутся
# до rm и по-своему («странный ID»), а не отказом самого rm
mkdir -p "$locks/DF-KEEP13"; printf 'who: keep\n' > "$locks/DF-KEEP13/owner"
for odd in . ..; do
  if odd_out="$(run "$repo" -- release "$odd" 2>&1)"; then
    bad "release $odd: прошёл"
  else
    grep -q "странный ID" <<<"$odd_out" && ok "release $odd: отказан списком до rm" \
      || bad "release $odd: отказал не списком: $odd_out"
  fi
done
[ -d "$locks" ] && [ -d "$repo/.git" ] && ok "«.» и «..»: bl-locks и его родитель целы" \
  || bad "«.» и «..»: bl-locks или его родитель потерян"
[ -f "$locks/DF-KEEP13/owner" ] && ok "KEEP13: соседний замок цел" || bad "KEEP13: замок потерян"

# две точки — внук (DF-30.1.1): списку всё равно, сколько точек
run "$repo" -- take T14.1.1 alice >/dev/null
[ -f "$locks/DF-T14.1.1/owner" ] && ok "T14.1.1: take — замок под полным ID с двумя точками" \
  || bad "T14.1.1: take не поставил замок"
if run "$repo" -- take DF-T14.1.1 mallory >/dev/null 2>&1; then
  bad "T14.1.1: второй take прошёл вместо конфликта"
else
  rc=$?; [ "$rc" -eq 3 ] && ok "T14.1.1: конфликт с кодом 3" || bad "T14.1.1: код $rc вместо 3"
fi
if run "$repo" -- release DF-T14.1.1; then
  ok "T14.1.1: release — код 0"
else
  bad "T14.1.1: release упал, код $?"
fi
no_lock T14.1.1 && ok "T14.1.1: release снял замок внука" || bad "T14.1.1: release не снял замок"

# drop задачи, которой нет, — как take: отказ до правки задачи и замка (AC#9 гонял один take)
if run "$repo" -- drop GONE14 dave >/dev/null 2>&1; then
  bad "GONE14: drop без задачи прошёл"
else
  ok "GONE14: drop без задачи отказал"
fi
[ ! -e "$locks"/*GONE14* ] 2>/dev/null && ok "GONE14: замка нет" || bad "GONE14: остался замок"

# AC DF-68: осиротевший замок (задача Done или в архиве) виден в who и снимается sweep;
# живой замок, замок без ответа CLI и сосед не тронуты. Закрытие мимо bl-done.sh (DF-61).
run "$repo" -- take DF-LIVE68 alice >/dev/null
run "$repo" -- take DF-DONE68 bob >/dev/null
run "$repo" -- take DF-ARCH68 carol >/dev/null
mkdir -p "$locks/DF-GONE68"; printf 'who: old\nsince: 1\n' > "$locks/DF-GONE68/owner"
w68="$(run "$repo" -- who)"
grep -q "DF-DONE68 .*осиротел" <<<"$w68" && ok "who: Done-замок помечен" || bad "who: Done-замок не помечен"
grep -q "DF-ARCH68 .*осиротел" <<<"$w68" && ok "who: замок архивной помечен" || bad "who: архивный не помечен"
grep -q "DF-LIVE68 .*осиротел" <<<"$w68" && bad "who: живой помечен сиротой" || ok "who: живой не помечен"
grep -q "DF-GONE68 .*осиротел" <<<"$w68" && bad "who: замок без задачи помечен" || ok "who: замок без задачи не помечен"
if run "$repo" -- sweep LIVE68 >/dev/null 2>&1; then bad "sweep ID живой: прошёл"; else ok "sweep ID живой: отказ"; fi
[ -f "$locks/DF-LIVE68/owner" ] && ok "sweep ID живой: замок цел" || bad "sweep ID живой: замок снят"
run "$repo" -- sweep DONE68 >/dev/null && [ ! -e "$locks/DF-DONE68" ] && [ -f "$locks/DF-ARCH68/owner" ] \
  && ok "sweep ID: снят один названный" || bad "sweep ID: снят не тот или не снят"
run "$repo" -- sweep >/dev/null
[ ! -e "$locks/DF-ARCH68" ] && [ -f "$locks/DF-LIVE68/owner" ] && [ -f "$locks/DF-GONE68/owner" ] \
  && ok "sweep: сирота снят, живой и без задачи целы" || bad "sweep: набор замков не тот"
sw="$(run "$repo" -- sweep)"; rc=$?
[ "$rc" -eq 0 ] && [ -z "$sw" ] && ok "sweep без сирот: тихо, код 0" || bad "sweep без сирот: «$sw» код $rc"
run "$repo" -- release LIVE68; rm -rf "${locks:?}/DF-GONE68"

[ "$fail" -eq 0 ] && echo "все тесты зелёные" || { echo "есть красные"; exit 1; }
