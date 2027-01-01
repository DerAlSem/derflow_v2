#!/usr/bin/env bash
# Закрыть задачу одной командой: bl-done → коммит названного → влитие.
# Останавливается на первом отказе, называя сделанное и оставшееся; повторный
# запуск после отказа не дублирует коммит, PR и заметку.
#
#   bl-close.sh <ID> -m "<сообщение коммита>" [--no-doc "<причина>"]
#                  [--ff | --pr] [--push] -- <путь>...
#
# Коммитит только названные пути и файл задачи: правки чужих сессий в дереве
# не трогает и называет. --ff и --pr — по CLAUDE.md проекта; без них есть
# scripts/land.sh — идёт он. Ворктри, ветку и прод не трогает.
# Не запушено — не закрыто: есть origin — push идёт без флага, а корень, который
# читает доска, догоняет ствол; не вышло — ❌ и код 1.
set -euo pipefail

id="${1:?нужен ID задачи}"; shift
here="$(cd "$(dirname "$0")" && pwd)"
top="$(git rev-parse --show-toplevel)"
root="$(git worktree list --porcelain | sed -n '1s/^worktree //p')"
msg=""; no_doc=(); land=""; push=""
while [ $# -gt 0 ] && [ "$1" != -- ]; do
  case "$1" in
    -m) msg="${2:?нужен -m с сообщением коммита}"; shift 2 ;;
    --no-doc) no_doc=(--no-doc "${2:?--no-doc требует причину}"); shift 2 ;;
    --ff|--pr)
      [ -z "$land" ] || { echo "bl-close.sh: влитие одно — --ff или --pr" >&2; exit 2; }
      land="${1#--}"; shift ;;
    --push) push=push; shift ;;
    *) echo "bl-close.sh: не понял «$1» — пути идут после --" >&2; exit 2 ;;
  esac
done
[ "${1:-}" = -- ] && shift
if [ $# -eq 0 ] || [ -z "$msg" ]; then
  echo 'bl-close.sh: нужно -m "<сообщение коммита>" -- <путь>...' >&2; exit 2
fi
if [ -n "$push" ] && [ "$land" = pr ]; then
  echo "bl-close.sh: --push — только с --ff или без влития" >&2; exit 2
fi

# Ствол — main, master или то, на что смотрит origin/HEAD.
trunk() { [[ "$1" = main || "$1" = master || "origin/$1" = "$(git rev-parse --abbrev-ref origin/HEAD 2>/dev/null)" ]]; }
if [ "$land" = pr ] && trunk "$(git branch --show-current)"; then
  echo "bl-close.sh: --pr со ствола запушил бы мимо PR — нужна ветка задачи" >&2; exit 2
fi
if [ "$land" = ff ] && ! trunk "$(git -C "$root" branch --show-current)"; then
  echo "bl-close.sh: в корне не ствол — --ff влил бы в чужую ветку" >&2; exit 2
fi

if [ -z "$land" ] && [ "$top" != "$(git -C "$root" rev-parse --show-toplevel)" ] \
  && [ ! -f "$top/scripts/land.sh" ]; then
  echo "bl-close.sh: из ворктри без влития задача не закрыта — добавь --ff или --pr" >&2; exit 2
fi
remote=""; if git remote get-url origin >/dev/null 2>&1; then remote=origin; fi

# сам пушит, только где нет land.sh: там отправка — его дело
auto=""; if [ -n "$remote" ] && [ ! -f "$top/scripts/land.sh" ]; then auto=1; fi

did=""   # сделанные шаги, через запятую — для итоговой строки
did_() { did="${did:+$did, }$1"; }
landing() {  # шаг влития на данный момент: ff | pr | land.sh | пусто
  case "$land" in
    pr) echo pr ;;
    ff)  # из самого корня вливать некуда
      if [ "$top" != "$(git -C "$root" rev-parse --show-toplevel)" ]; then echo ff; fi ;;
    "") # shortcut: цель develop зашита — рассчитано на gmb_v2; HEAD уже влит — пропуск
      if [ -f "$top/scripts/land.sh" ] && ! git merge-base --is-ancestor HEAD origin/develop 2>/dev/null; then
        echo land.sh
      fi ;;
  esac
}
rest() {  # «, <шаги>» — влитие и push, что ещё впереди; пусто, если их нет
  local l; l="$(landing)"
  if [ -n "$push" ] || { [ -n "$auto" ] && [ "$l" != pr ]; }; then
    l="${l:+$l, }push"
  fi
  [ -z "$l" ] || printf ', %s' "$l"
}
stop() {  # stop <оставшиеся шаги>: отказ шага → «сделано; осталось», код 1
  echo "❌ сделано: ${did:-ничего}; осталось: $*" >&2; exit 1; }

# 1. bl-done — всегда, даже если задача уже Done; отказы не обходятся.
# Из корня дерева: путь к файлу задачи у него — от корня.
(cd "$top" && bash "$here/bl-done.sh" "$id" ${no_doc[@]+"${no_doc[@]}"}) \
  || stop "bl-done, коммит$(rest)"
did_ bl-done

# 2. Коммит названных путей и файла задачи; нечего коммитить — не ошибка.
# Путь задачи в task view — от корня дерева, пути в аргументах — от cwd.
task_path="$(cd "$top" && backlog task view "$id" --json | python3 -c '
import json, os, sys
p = json.load(sys.stdin)["task"]["path"]
print(os.path.relpath(p) if os.path.isabs(p) else p)')" || stop "коммит$(rest)"
task_path="$top/$task_path"
# Удалённый и уже закоммиченный путь git add и commit не знают: без отсева повтор падал бы.
add=("$task_path"); paths=("$task_path")
for p in "$@"; do
  if [ -e "$p" ] || [ -n "$(git ls-files -- "$p")" ]; then add+=("$p"); paths+=("$p")
  elif [ -n "$(git ls-tree --name-only HEAD -- "$p")" ]; then paths+=("$p")  # удаление уже в индексе
  else echo "пути нет — пропуск: $p"; fi
done
git add -- "${add[@]}" || stop "коммит$(rest)"
if git diff --cached --quiet -- "${paths[@]}"; then
  echo "нечего коммитить — пропуск"
else
  git commit -m "$msg" -- "${paths[@]}" || stop "коммит$(rest)"
  did_ коммит
fi
# bl-done довольствуется и грязной докой: она обязана уехать вместе с задачей.
if [ ${#no_doc[@]} -eq 0 ] && [ -n "$(git -C "$top" status --porcelain -- backlog/docs)" ] \
  && ! comm -12 <(git log -n 300 --format=%H -- "$task_path" | sort) \
       <(git -C "$top" log -n 300 --format=%H -- backlog/docs | sort) | grep . >/dev/null; then
  stop "коммит доки (назови её после --)$(rest)"
fi
if [ -n "$(git status --porcelain)" ]; then
  echo "в дереве осталась грязь — не тронута:"; git status --porcelain | sed 's/^/   /'
fi

# 3. Влитие — ровно одно; решается после коммита: новый коммит тоже вливать
sha="$(git rev-parse HEAD)"
case "$(landing)" in
  pr)
    git push -u origin HEAD || stop pr
    # gh pr view отдаёт и прежний PR ветки: годится открытый или влитый ровно этим HEAD
    state="$(gh pr view --json state,headRefOid --jq '.state+" "+.headRefOid' 2>/dev/null || true)"
    if [ "$state" != "MERGED $sha" ]; then
      [[ "$state" = OPEN* ]] || gh pr create --fill || stop pr
      gh pr merge --merge || stop pr
    fi
    did_ pr
    trunk_now="$(git -C "$root" branch --show-current)"
    if trunk "$trunk_now"; then
      { git -C "$root" fetch -q origin && git -C "$root" merge -q --ff-only "origin/$trunk_now" \
        && git -C "$root" merge-base --is-ancestor "$sha" HEAD; } || stop "обновить корень $root"
    fi ;;
  land.sh)
    (cd "$top" && ./scripts/land.sh) || stop "land.sh${push:+, push}"
    did_ land.sh
    if [ -n "$push" ]; then git -C "$top" push ${remote:+origin HEAD} || stop push; did_ push; fi ;;
  ff)
    # разошедшийся корень — отказ ДО push, иначе origin уедет мимо него
    git -C "$root" merge-base --is-ancestor HEAD "$sha" || stop "ff${remote:+, push}"
    if [ -n "$remote" ]; then
      git -C "$root" push origin "$sha:refs/heads/$(git -C "$root" branch --show-current)" || stop "ff, push"
    fi
    git -C "$root" merge --ff-only "$sha" || stop "ff"
    did_ ff
    [ -z "$remote" ] || did_ push ;;
  *)
    if [ -n "$auto$push" ]; then
      git -C "$top" push ${remote:+origin HEAD} || stop push
      did_ push
    fi ;;
esac
echo "✅ сделано: $did"
