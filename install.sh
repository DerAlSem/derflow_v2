#!/usr/bin/env bash
# Раскладка derflow по средам: Claude Code, ZCode/ztui, opencode,
# Kimi Code CLI (kimi-code), Kimi Work desktop (kimi-work), Codex CLI (codex).
#
#   ./install.sh                 # собрать hosts/*/generated и разложить симлинки
#   ./install.sh --check         # ничего не менять: дрейф сборки и живых путей, код 1 при дрейфе
#   ./install.sh --claude-dir D  # раскладывать claude-часть в D (стенд RED: CLAUDE_CONFIG_DIR)
#   ./install.sh --zcode-dir D   # zcode-часть в D, записи хуков — в D/cli/config.json (стенд)
#   ./install.sh --codex-dir D   # codex-часть в D (стенд)
#   ./install.sh --only claude   # одна среда: claude | zcode | opencode | kimi-code | kimi-work | codex
#
# Правило: живой путь среды — симлинк в ЭТОТ чекаут. Реальный файл/каталог на
# месте симлинка не затирается, а уезжает в ~/backups/derflow-install-<время>/.
# settings.json Claude Code НЕ линкуется: Claude Code сам пишет в него
# (разрешения, /config), и запись по симлинку не гарантирована. Эталон —
# hosts/claude/settings.json; --check показывает расхождение, правишь руками.
# config.json ztui (~/.zcode/cli/config.json) тоже не линкуется: его пишет
# целиком сам CLI. Эталон записей derflow — hosts/zcode/hooks.json: install
# приводит к нему только эти записи, текстом; прочие байты не трогает.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_DIR="$HOME/.claude"
ZCODE_DIR="$HOME/.zcode"
OPENCODE_DIR="$HOME/.config/opencode"
CODEX_DIR="$HOME/.codex"
CHECK=0
ONLY=""
while [ $# -gt 0 ]; do
  case "$1" in
    --check) CHECK=1 ;;
    --claude-dir) CLAUDE_DIR="$2"; shift ;;
    --zcode-dir) ZCODE_DIR="$2"; shift ;;
    --codex-dir) CODEX_DIR="$2"; shift ;;
    --only) ONLY="$2"; shift ;;
    -h|--help) sed -n '2,/^set -euo pipefail$/p' "$0" | sed '$d'; exit 0 ;;
    *) echo "❌ неизвестный аргумент: $1" >&2; exit 2 ;;
  esac
  shift
done
want() { [ -z "$ONLY" ] || [ "$ONLY" = "$1" ]; }

# showdiff <аргументы diff>: напечатать расхождение, до 20 строк. Только печать:
# непустой diff выходит не нулём, и под pipefail печать обрывала сценарий на
# первом же расхождении (найдено 24.11.2026, DF-17) — в --check не проверялись
# живые пути, копии и висячие, в install-режиме не раскладывались среды после
# Claude Code. Расхождение фиксирует вызывающий (drift=1), статус печати погашен.
showdiff() { diff "$@" | head -20 || true; }

BACKUP="$HOME/backups/derflow-install-$(date +%Y%m%d-%H%M%S)"
drift=0
# Каталоги, куда link() кладёт симлинки. В --check по ним ищутся висячие (п. 8).
# Список не пишется руками: ручной отстал бы так же, как отстал сам link().
link_dirs=()

# link <цель в репо> <живой путь>
link() {
  local target="$1" live="$2" dir
  dir="$(dirname "$live")"
  case " ${link_dirs[*]-} " in *" $dir "*) ;; *) link_dirs+=("$dir") ;; esac
  [ -e "$target" ] || { echo "❌ нет цели $target" >&2; exit 3; }
  if [ -L "$live" ] && [ "$(readlink "$live")" = "$target" ]; then
    return 0
  fi
  if [ "$CHECK" = 1 ]; then
    if [ -L "$live" ]; then echo "⚠️  $live → $(readlink "$live") (ждём $target)"
    elif [ -e "$live" ]; then echo "⚠️  $live — реальный файл, не симлинк"
    else echo "⚠️  $live — нет"; fi
    drift=1; return 0
  fi
  mkdir -p "$(dirname "$live")"
  if [ -e "$live" ] || [ -L "$live" ]; then
    if [ -L "$live" ]; then
      rm "$live"
    else
      local rel="${live#$HOME/}"
      mkdir -p "$BACKUP/$(dirname "$rel")"
      mv "$live" "$BACKUP/$rel"
      echo "📦 $live → $BACKUP/$rel"
    fi
  fi
  ln -s "$target" "$live"
  echo "🔗 $live → $target"
}

# 1. Сборка. В --check — во временный каталог и сравнение с generated/.
if [ "$CHECK" = 1 ]; then
  tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
  python3 "$REPO/tools/build.py" --out "$tmp"
  for h in claude zcode kimi-code kimi-work; do
    if ! diff -rq "$tmp/$h" "$REPO/hosts/$h/generated" >/dev/null; then
      echo "⚠️  hosts/$h/generated отстал от core/ + hosts/$h/ — прогони ./install.sh"
      showdiff -r "$tmp/$h" "$REPO/hosts/$h/generated"
      drift=1
    fi
  done
else
  python3 "$REPO/tools/build.py"
fi

# 2. Claude Code
if want claude; then
  for d in "$REPO"/core/skills/* "$REPO"/skills/*; do
    link "$d" "$CLAUDE_DIR/skills/$(basename "$d")"
  done
  for d in scripts hooks agents; do
    link "$REPO/core/$d" "$CLAUDE_DIR/$d"
  done
  link "$REPO/hosts/claude/generated/CLAUDE.md" "$CLAUDE_DIR/CLAUDE.md"
  # Сверяется ТОЛЬКО hooks: derflow владеет проводкой хуков, остальное в живом
  # settings.json пишет сам Claude Code (autoMode-окружение, extraKnownMarketplaces
  # — замер 09.11.2026: формулировки сменились дважды за 10 минут без людей,
  # целый diff — вечный ложный дрейф).
  if ! python3 - "$CLAUDE_DIR/settings.json" "$REPO/hosts/claude/settings.json" <<'PY'
import json, sys
try:
    live = json.load(open(sys.argv[1])).get("hooks")
    canon = json.load(open(sys.argv[2])).get("hooks")
except (OSError, ValueError) as e:
    print(f"⚠️  settings.json не читается: {e}")
    sys.exit(1)
sys.exit(0 if live == canon else 2)
PY
  then
    echo "⚠️  hooks в settings.json расходятся с hosts/claude/settings.json (не линкуется — сверь руками):"
    showdiff <(python3 -c "import json,sys;print(json.dumps(json.load(open(sys.argv[1]))['hooks'],indent=1,sort_keys=True))" "$REPO/hosts/claude/settings.json") \
            <(python3 -c "import json,sys;print(json.dumps(json.load(open(sys.argv[1]))['hooks'],indent=1,sort_keys=True))" "$CLAUDE_DIR/settings.json")
    [ "$CHECK" = 1 ] && drift=1
  fi
fi

# 3. ZCode / ztui
if want zcode && [ -d "$ZCODE_DIR" ]; then
  for d in "$REPO"/core/skills/* "$REPO"/skills/*; do
    # рыхлый файл-симлинк в skills/ валит сканер ZCode целиком (ENOTDIR, DF-2)
    [ -d "$d" ] || continue
    link "$d" "$ZCODE_DIR/skills/$(basename "$d")"
  done
  for f in "$REPO"/hosts/zcode/generated/agents/*.md; do
    link "$f" "$ZCODE_DIR/agents/$(basename "$f")"
  done
  link "$REPO/hosts/zcode/generated/AGENTS.md" "$ZCODE_DIR/AGENTS.md"
  for f in "$REPO"/hosts/zcode/scripts/*; do
    link "$f" "$ZCODE_DIR/scripts/$(basename "$f")"
  done
  for f in "$REPO"/hosts/zcode/hooks/*; do
    link "$f" "$ZCODE_DIR/hooks/$(basename "$f")"
  done
  # Записи derflow в config.json — эталон hosts/zcode/hooks.json. Файл живой
  # для всех ztui-сессий и CLI пишет его целиком, поэтому не линкуется: его
  # правят текстом и только в наших записях (core/scripts/zcode-hooks.py).
  # --check сверяет разбором JSON и не пишет; отказ хелпера — ненулевой код.
  zhooks=("$ZCODE_DIR/cli/config.json" "$REPO/hosts/zcode/hooks.json")
  [ "$CHECK" = 1 ] && zhooks+=(--check)
  python3 "${ZCODE_HOOKS:-$REPO/core/scripts/zcode-hooks.py}" "${zhooks[@]}" || drift=1
fi

# 4. opencode
if want opencode && [ -d "$OPENCODE_DIR" ]; then
  link "$REPO/hosts/opencode/AGENTS.md" "$OPENCODE_DIR/AGENTS.md"
  for sub in plugins scripts commands; do
    for f in "$REPO"/hosts/opencode/$sub/*; do
      link "$f" "$OPENCODE_DIR/$sub/$(basename "$f")"
    done
  done
fi

# 5. Kimi Code CLI (~/.kimi-code; бинарь ставит code.kimi.com/kimi-code/install.sh).
# Ядро по симлинкам ходит (замер 09.11.2026, kimi 2.5.2: скиллы-каталоги,
# каталог agents/, AGENTS.md — всё по симлинкам видно). Живой config.toml НЕ
# трогаем: там ключ провайдера (эталон хуков — hosts/kimi-code/config.toml).
KIMI_CODE_DIR="$HOME/.kimi-code"
if want kimi-code && [ -d "$KIMI_CODE_DIR" ]; then
  for d in "$REPO"/core/skills/* "$REPO"/skills/*; do
    # Только каталоги: плоские _*.md в skills/ — служебные, kimi зарегистрировал
    # бы их как скиллы (плоская форма .md у него поддерживается).
    [ -d "$d" ] && link "$d" "$KIMI_CODE_DIR/skills/$(basename "$d")"
  done
  for f in "$REPO"/hosts/kimi-code/generated/agents/*.md; do
    # VENDOR.md — без фронтмэттера: kimi пропустил бы его с варнингом на
    # каждом старте; это служебная памятка, а не агент.
    [ "$(basename "$f")" = "VENDOR.md" ] && continue
    link "$f" "$KIMI_CODE_DIR/agents/$(basename "$f")"
  done
  link "$REPO/hosts/kimi-code/generated/AGENTS.md" "$KIMI_CODE_DIR/AGENTS.md"
  for f in "$REPO"/hosts/kimi-code/scripts/*; do
    link "$f" "$KIMI_CODE_DIR/scripts/$(basename "$f")"
  done
fi

# 6. Kimi Work desktop: daimon НЕ ходит по симлинкам каталогов скиллов
# (замер 09.11.2026: симлинк в daimon/skills невидим для `kimi-daimon skill
# list`, настоящая копия видна) — только копии, дрейф ловит --check.
KIMI_WORK_DIR="$HOME/Library/Application Support/kimi-desktop/daimon-share/daimon"
if want kimi-work && [ -d "$KIMI_WORK_DIR/skills" ]; then
  for s in derflow docflow; do
    if [ "$CHECK" = 1 ]; then
      diff -rq "$REPO/core/skills/$s" "$KIMI_WORK_DIR/skills/$s" >/dev/null 2>&1 \
        || { echo "⚠️  kimi-work: skills/$s отстал от core — прогони ./install.sh"; drift=1; }
    else
      rsync -a --delete "$REPO/core/skills/$s/" "$KIMI_WORK_DIR/skills/$s/"
      echo "📋 $KIMI_WORK_DIR/skills/$s ← core/skills/$s (копия)"
    fi
  done
  # Глобальные инструкции ядра десктопа — KIMI_CODE_HOME/AGENTS.md. Симлинк
  # для файла ядром, скорее всего, читается (в CLI — проверено), но daimon
  # собирает индекс сам, и рисковать здесь незачем — копия.
  kw_agents="$KIMI_WORK_DIR/runtime/kimi-code/home/AGENTS.md"
  if [ "$CHECK" = 1 ]; then
    diff -q "$REPO/hosts/kimi-work/generated/AGENTS.md" "$kw_agents" >/dev/null 2>&1 \
      || { echo "⚠️  kimi-work: home/AGENTS.md отстал/отсутствует — прогони ./install.sh"; drift=1; }
  else
    cp "$REPO/hosts/kimi-work/generated/AGENTS.md" "$kw_agents"
    echo "📋 $kw_agents ← hosts/kimi-work/generated/AGENTS.md (копия)"
  fi
fi

# 7. Codex CLI (~/.codex): один хук — метр контекста на UserPromptSubmit.
# Регистрация пользовательских хуков Codex 0.180.0 — файл $CODEX_HOME/hooks.json,
# других записей derflow в ~/.codex нет, поэтому он линкуется целиком. config.toml
# не трогаем: там [hooks.state] — доверие хукам; новый или изменённый хук Codex
# пропускает, пока владелец не даст ему разрешение командой /hooks в TUI.
if want codex && [ -d "$CODEX_DIR" ]; then
  link "$REPO/hosts/codex/hooks/context-meter.py" "$CODEX_DIR/hooks/context-meter.py"
  link "$REPO/hosts/codex/hooks.json" "$CODEX_DIR/hooks.json"
fi

# 8. Висячие симлинки на исчезнувшее из репо (DF-16). link() идёт по целям,
# которые в репо ЕСТЬ, поэтому симлинк на удалённый файл не встречает никто:
# 23.11.2026 трижды за день --check отвечал «дрейфа нет» рядом с мёртвой
# ссылкой. Наш — цель под $REPO: чужие висячие (например, debug/latest в
# ~/.claude) иначе были бы вечным дрейфом. Только отчёт: снимает человек,
# командой из вывода — отдельной строкой, чтобы копировалась целиком.
rm_path() {  # rm_path <живой путь> → аргумент команды rm: ~ вместо $HOME
  local p="$1"
  case "$p" in "$HOME"/*) p="~/${p#"$HOME"/}" ;; esac
  case "$p" in
    *[![:alnum:]_./~-]*) printf '%q' "${p/#\~/$HOME}" ;;  # пробел и прочее — экранировано
    *) printf '%s' "$p" ;;
  esac
}
if [ "$CHECK" = 1 ]; then
  # `${a[@]+…}`: пустой массив под set -u в bash 3.2 — unbound variable
  for dir in ${link_dirs[@]+"${link_dirs[@]}"}; do
    [ -d "$dir" ] && [ ! -L "$dir" ] || continue
    for live in "$dir"/*; do
      [ -L "$live" ] && [ ! -e "$live" ] || continue
      target="$(readlink "$live")"
      case "$target" in "$REPO"/*) ;; *) continue ;; esac
      echo "⚠️  $live → $target (цели в репо нет; снять — команда ниже)"
      echo "    rm $(rm_path "$live")"
      drift=1
    done
  done
fi

if [ "$CHECK" = 1 ]; then
  [ "$drift" = 0 ] && echo "✅ дрейфа нет" || { echo "⚠️  дрейф найден"; exit 1; }
elif [ "$drift" = 1 ]; then
  echo "❌ install завершён с отказом — причина строкой выше"; exit 1
fi
