#!/bin/sh
# Стенд хуков Ponytail в ZCode (DF-74): команды трёх записей эталона
# hosts/zcode/hooks.json, прогнанные дословно (sh -c) с входом события — как их
# зовёт ZCode. Обёртки и адаптер — hosts/zcode/hooks/, скрипты режима — клон
# маркетплейса Ponytail: без плагина стенд красный.
#
#   core/scripts/ponytail-bite.sh
#   PONYTAIL_HOOKS=<каталог> core/scripts/ponytail-bite.sh   подмена скриптов (мутант)
#   PONYTAIL_REF=<hooks.json> core/scripts/ponytail-bite.sh  подмена эталона (мутант)
#
# Состояние уровня — во временном каталоге: CLAUDE_CONFIG_DIR подменяет
# $HOME/.claude внутри самой команды, реальные флаги уровня не трогает.
# $HOME/.zcode/hooks/ в командах заменяется на хуки репозитория: до install.sh
# живых симлинков ещё нет. Запись ищется в её слоте: подмешать хук SessionStart
# в слот derflow — команда не найдётся, все её пробы красные.#
# 🔴 ЗАМЕРЫ 10.12.2026 (25 проверок). Каждая строка — отдельный прогон:
#
#   хуки репозитория ................................ ✅ 25 ❌  0
#   пустые скрипты (PONYTAIL_HOOKS) .................. ✅ 10 ❌ 15   — зелёные — «код 0, пусто»
#   эталон с записью SessionStart в слоте derflow .... ✅ 15 ❌ 10   — PONYTAIL_REF
#   адаптер пишет process.stdout, не fs.writeSync .... ✅ 25 ❌  0   — НЕ ловит: гонка записи в
#   канал (#1043 Ponytail) в стенде не проявилась; fs.writeSync держит запрет, не стенд

set -u
HERE="$(cd -P "$(dirname "$0")" && pwd)"
ZHOST="$(cd -P "$HERE/../../hosts/zcode" && pwd)"
REF="${PONYTAIL_REF:-$ZHOST/hooks.json}"
HOOKS="${PONYTAIL_HOOKS:-$ZHOST/hooks}"
T=$(mktemp -d)
CLAUDE_PROJECT_DIR="$T/project"
export CLAUDE_PROJECT_DIR CLAUDE_CONFIG_DIR="$T"
trap 'rm -rf "$T"' EXIT
OUT=""; CODE=0; bad=0; total=0
UPD='.hookSpecificOutput.updatedInput'
P='{"tool_name":"Agent","agent_type":"zcode-main","tool_input":{"description":"проверка","prompt":"сделай X","subagent_type":"python-pro"}}'
PS='{"tool_name":"Task","tool_input":"{\"description\":\"d\",\"prompt\":\"p\",\"subagent_type\":\"Explore\"}"}'

cmd() {  # cmd <событие> <matcher слота, пусто — без matcher>: команда записи Ponytail из эталона
  jq -r --arg e "$1" --arg w "$2" \
    '.hooks.events[$e][] | select((.matcher // "") == $w) | .hooks[] | select(.command | test("ponytail")) | .command' \
    "$REF" | sed "s#\\\$HOME/.zcode/hooks/#$HOOKS/#"
}
ACT=$(cmd SessionStart 'startup|resume|clear|compact')
TRK=$(cmd UserPromptSubmit '')
AGT=$(cmd PreToolUse 'Agent|Task')

probe() {  # probe <stdin> <команда...>: stdout → OUT, код → CODE
  _in="$1"; shift
  OUT=$(printf '%s' "$_in" | "$@"); CODE=$?
}
has() { printf '%s' "$OUT" | jq -e "$1" >/dev/null 2>&1; }
show() {  # что вышло из последнего probe
  if [ -z "$OUT" ]; then echo "        stdout: пусто"
  elif printf '%s' "$OUT" | jq -e . >/dev/null 2>&1; then
    echo "        stdout: JSON, $(printf '%s' "$OUT" | wc -c | tr -d ' ') байт — $(printf '%s' "$OUT" | jq -c . | cut -c1-170)"
  else echo "        stdout: $OUT"; fi
}
judge() {  # judge <0 — прошло | 1 — провал> <что проверяли>
  total=$((total + 1))
  if [ "$1" = 0 ]; then echo "  ✅ $2 — код $CODE"; else echo "  ❌ $2 — код $CODE"; bad=$((bad + 1)); fi
  show
}
quiet() {  # ожидание «код 0, пустой stdout»
  if [ "$CODE" = 0 ] && [ -z "$OUT" ]; then r=0; else r=1; fi
  judge $r "$1"
}
found() {  # found <событие> <команда>: запись эталона в своём слоте и ведёт в хуки пробы
  total=$((total + 1))
  case "$2" in *"$HOOKS/"*) echo "  ✅ команда $1 в своём слоте эталона" ;;
    *) echo "  ❌ команда $1 не найдена в своём слоте эталона"; bad=$((bad + 1)) ;; esac
}
tail_prompt() {  # конец дописанного промпта — видно, что правила в хвосте
  printf '        хвост промпта: …%s\n' "$(printf '%s' "$OUT" | jq -r "$UPD.prompt" 2>/dev/null | tail -c 140 | tr '\n' ' ')"
}
rules() {  # в OUT JSON SessionStart с правилами
  [ "$CODE" = 0 ] && has '.hookSpecificOutput.hookEventName == "SessionStart" and (.hookSpecificOutput.additionalContext | test("PONYTAIL MODE ACTIVE"))'
}
to_sub() {  # в OUT JSON PreToolUse, правила дописаны в prompt
  [ "$CODE" = 0 ] && has ".hookSpecificOutput.hookEventName == \"PreToolUse\" and ($UPD.prompt | test(\"Ponytail: родительская сессия\"))"
}

echo "временное состояние: $T · хуки: $HOOKS"
found SessionStart "$ACT"; found UserPromptSubmit "$TRK"; found PreToolUse "$AGT"

echo "== 1. SessionStart: всегда включён, четыре источника"
for src in startup resume clear compact; do
  probe "{\"source\":\"$src\"}" sh -c "$ACT"
  if rules; then r=0; else r=1; fi
  judge $r "source=$src: JSON SessionStart с правилами"
done

echo "== 2. UserPromptSubmit: смена уровня"
for level in lite full ultra; do
  probe "{\"prompt\":\"/ponytail $level\"}" sh -c "$TRK"
  if [ "$CODE" = 0 ] && has ".hookSpecificOutput.hookEventName == \"UserPromptSubmit\" and (.hookSpecificOutput.additionalContext | test(\"level: $level\"))"; then r=0; else r=1; fi
  judge $r "/ponytail $level: JSON с уровнем"
done
probe '{"prompt":"покажи статус ветки"}' sh -c "$TRK"
if [ "$CODE" = 0 ] && { [ -z "$OUT" ] || has 'type == "object"'; }; then r=0; else r=1; fi
judge $r "обычный промпт: код 0, пусто или JSON"

echo "== 3. PreToolUse Agent: правила уходят сабагенту"
for level in lite full ultra; do
  probe "{\"prompt\":\"/ponytail $level\"}" sh -c "$TRK"
  probe "$P" sh -c "$AGT"
  if to_sub && has "($UPD.prompt | test(\"^сделай X\")) and ($UPD.prompt | test(\"level: $level\")) and $UPD.subagent_type == \"python-pro\" and $UPD.description == \"проверка\""; then r=0; else r=1; fi
  judge $r "уровень $level: правила дописаны в prompt, прочие поля целы"
  tail_prompt
done
{ time probe "$P" sh -c "$AGT"; } 2>&1 | grep real | sed 's/^/        время адаптера: /'

probe '{"prompt":"/ponytail off"}' sh -c "$TRK"
echo "  /ponytail off: код трекера $CODE"; show
probe "$P" sh -c "$AGT"
quiet "после /ponytail off адаптер молчит"
probe '{"source":"startup"}' sh -c "$ACT"
if rules; then r=0; else r=1; fi
judge $r "после off новый старт включает снова — «всегда включён»"

echo "== прочее"
probe 'not json' sh -c "$AGT"
quiet "битый stdin: код 0, пусто"
probe '' sh -c "$AGT"
quiet "пустой stdin: код 0, пусто"
probe '{"tool_name":"Bash","tool_input":{"command":"ls"}}' sh -c "$AGT"
quiet "вход без prompt: код 0, пусто"
probe "$PS" sh -c "$AGT"
if to_sub && has "($UPD.prompt | test(\"^p\")) and $UPD.subagent_type == \"Explore\""; then r=0; else r=1; fi
judge $r "tool_input строкой: разобран, правила дописаны"
probe "$PS" env PONYTAIL_SUBAGENT_MATCHER='^python-pro$' sh -c "$AGT"
quiet "PONYTAIL_SUBAGENT_MATCHER не пускает тип: код 0, пусто"
probe "$P" env PONYTAIL_SUBAGENT_MATCHER='^python-pro$' sh -c "$AGT"
if to_sub; then r=0; else r=1; fi
judge $r "PONYTAIL_SUBAGENT_MATCHER пускает python-pro: правила дописаны"
echo "        файлы состояния: $(ls -A "$T" | tr '\n' ' ') $(ls -A "$T/ponytail-modes" 2>/dev/null | tr '\n' ' ')"

echo "== 4. без CLAUDE_PROJECT_DIR: общий флаг .ponytail-active"
rm -rf "$T"; mkdir "$T"; unset CLAUDE_PROJECT_DIR
probe '{"source":"startup"}' sh -c "$ACT"
if rules; then r=0; else r=1; fi
judge $r "старт включает по общему флагу"
probe "$P" sh -c "$AGT"
if to_sub; then r=0; else r=1; fi
judge $r "адаптер читает общий флаг: правила дописаны"
probe '{"prompt":"/ponytail off"}' sh -c "$TRK"
probe "$P" sh -c "$AGT"
quiet "после /ponytail off адаптер молчит"
echo "        файлы состояния: $(ls -A "$T" | tr '\n' ' ')"

echo "итог: проверок $total, провалов — $bad"
exit $((bad > 0))
