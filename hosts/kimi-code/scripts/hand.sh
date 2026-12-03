#!/usr/bin/env bash
# Расщепление сессии Kimi Code CLI: открыть свежую в нужном каталоге, накормив
# её хендоффом.
#
# Версия hand.sh для kimi-cli (канон — derflow/_capture.md в ~/.claude,
# родственные версии: ~/.claude/scripts/hand.sh для Claude Code,
# ~/.zcode/scripts/hand.sh для ZCode). Преемник — новый таб Ghostty с
# интерактивным kimi; стартовый промпт приезжает через env KIMI_TUI_PROMPT
# (патч derflow-hand в живом бинаре ~/.kimi-code/bin/kimi, сборка 10.11.2026):
#
#   KIMI_TUI_PROMPT="<имя> — прочитай <хендофф> … продолжай" exec kimi
#
# Сессия сама начинает работу по хендоффу, разрешения спрашиваются в живом
# интерактиве. Костыль «сеялка kimi -p + exec kimi -c» и кик-ритуал ушли
# (до патча у CLI не было способа посеять промпт в интерактив).
#
#   hand.sh                      # хендофф ищется в текущем каталоге
#   hand.sh <каталог>            # ищется там
#   hand.sh <каталог> <файл>     # явный путь — ОБЯЗАТЕЛЕН там, где все сессии
#                                # сидят на одной ветке: ключ по ветке там общий
#   hand.sh -n ...               # только показать команду, не открывать таб
#
# Хендофф обязан нести шапкой две строки: «ветка:» и «имя:». Первая — КЛЮЧ, по
# ней файл и находится; вторая становится заголовком таба. Конвенция —
# derflow/_capture.md. Имя ФАЙЛА ключом не является: зови файл по-человечески,
# ключ пиши в шапку.
#
# Коды отказа: 1 нет файла · 2 несвежий · 3 чужая ветка · 4 форма имени ·
#              5 автоподбор без «ветка:» · 6 несколько хендоффов на ветку ·
#              7 нет бинаря kimi.
#
# Каталог тот же — НЕ повод не звать: короткое окно двух сессий на одном дереве
# законно, пока старый таб его больше не трогает. `/clear` — только если человек
# прямо попросил «тем же табом»; сам его не предлагай.
#
# Режим родителя (yolo и т.п.) пока НЕ наследуется: у kimi нет живого чтения
# режима чужой сессии, а флагом режим сеем только жёсткий --auto. Не seем.
set -euo pipefail

# Ветка из шапки хендоффа — ПЕРВЫМ полем, а не всей строкой: хвост в строке
# ничему не мешает, а несовпадение стоит подсунутого чужого состояния.
declared_branch() {
  grep -m1 -E '^ветка:' "$1" 2>/dev/null \
    | sed 's/^ветка:[[:space:]]*//' | awk '{print $1}' || true
}

dry=0
[ "${1:-}" = "-n" ] && { dry=1; shift; }

dir="${1:-$PWD}"
[ -d "$dir" ] || { echo "нет каталога: $dir" >&2; exit 1; }
dir="$(cd "$dir" && pwd)"

auto=0
if [ "${2:-}" ]; then
  # Второй аргумент ОБЯЗАН относиться к первому: промпт строится путём от
  # каталога, и хендофф снаружи в нём не разрешится.
  case "$2" in
    /*) hand="$2" ;;
    *)  hand="$dir/$2" ;;
  esac
  [ -f "$hand" ] || { echo "нет файла хендоффа: $hand" >&2; exit 1; }
  hand="$(cd "$(dirname "$hand")" && pwd)/$(basename "$hand")"
  case "$hand" in
    "$dir"/*) : ;;
    *) echo "❌ ХЕНДОФФ ВНЕ КАТАЛОГА: $hand" >&2
       echo "   не внутри $dir — промпт с путём не разрешится." >&2
       exit 1 ;;
  esac
else
  auto=1
  # Путь ключуется ЗАДАЧЕЙ, а не репозиторием. Порядок от уникального к общему.
  hand=""
  br="$(cd "$dir" && git rev-parse --abbrev-ref HEAD 2>/dev/null || true)"
  # 1. заявка openspec — кандидат обязан сам объявить текущую ветку; объявили
  #    НЕСКОЛЬКО — отказ со списком.
  nopen=0
  if [ -z "$hand" ] && [ -n "$br" ]; then
    matches=""; nmatch=0
    while IFS= read -r c; do
      [ -f "$c" ] || continue
      nopen=$((nopen + 1))
      [ "$(declared_branch "$c")" = "$br" ] || continue
      nmatch=$((nmatch + 1)); matches="${matches}${c}
"
    done < <(find "$dir/openspec/changes" -maxdepth 2 -name HANDOFF.md 2>/dev/null | sort)
    if [ "$nmatch" -gt 1 ]; then
      echo "❌ ХЕНДОФФОВ НА ВЕТКУ «${br}» НЕСКОЛЬКО — который твой, скрипт не знает:" >&2
      printf '%s' "$matches" | sed 's|^'"$dir"'/|   |' >&2
      echo "   передай нужный вторым аргументом: hand.sh <каталог> <файл>" >&2
      exit 6
    fi
    [ "$nmatch" -eq 1 ] && hand="$(printf '%s' "$matches" | head -1)"
    if [ -z "$hand" ] && [ "$nopen" -gt 0 ]; then
      echo "ℹ️  заявочных HANDOFF.md: $nopen, ни один не объявил ветку «${br}» — ищу дальше" >&2
    fi
  fi
  # 2. по ветке, ОБЪЯВЛЕННОЙ ВНУТРИ файла, — а не по его имени.
  if [ -z "$hand" ] && [ -n "$br" ]; then
    matches=""; nmatch=0
    for c in "$dir"/.claude/handoff/*.md "$dir"/handoff/*.md; do
      [ -f "$c" ] || continue
      [ "$(declared_branch "$c")" = "$br" ] || continue
      nmatch=$((nmatch + 1)); matches="${matches}${c}
"
    done
    if [ "$nmatch" -gt 1 ]; then
      echo "❌ ХЕНДОФФОВ НА ВЕТКУ «${br}» НЕСКОЛЬКО — который твой, скрипт не знает:" >&2
      printf '%s' "$matches" | sed 's|^'"$dir"'/|   |' >&2
      echo "   передай нужный вторым аргументом: hand.sh <каталог> <файл>" >&2
      exit 6
    fi
    [ "$nmatch" -eq 1 ] && hand="$(printf '%s' "$matches" | head -1)"
  fi
  # 3. корень — совместимость со старой конвенцией, столкновению открыт
  if [ -z "$hand" ]; then
    for c in "$dir/HANDOFF.md" "$dir/ПРОДОЛЖИТЬ.md"; do
      [ -f "$c" ] && { hand="$c"
        echo "⚠️  хендофф лежит в корне — общее имя на весь репозиторий." >&2
        echo "    две сессии в одном дереве затрут его друг другу; перенеси в" >&2
        echo "    .claude/handoff/<человеческий-слаг>.md либо к артефактам заявки." >&2
        echo "    имя файла любое — ключ живёт в строке «ветка:» внутри него." >&2
        break; }
    done
  fi
fi

if [ -z "$hand" ] || [ ! -f "$hand" ]; then
  echo "хендоффа не найдено в $dir" >&2
  echo "создай HANDOFF.md — без него расщеплять нечем: состояние передаётся файлом" >&2
  exit 1
fi
hand="$(cd "$(dirname "$hand")" && pwd)/$(basename "$hand")"

# Кириллица в имени файла — предупреждение, не отказ: git печатает не-ASCII имя
# в кавычках, и `[ -f ]` на нём ложна. Дырку держит `-z` в гейте свежести
# (03.12.2026, DF-63), предупреждение остаётся подстраховкой. `backlog/`
# исключён (docflow: имя даёт Backlog.md).
case "$hand" in
  "$dir"/backlog/*) latin_check=0 ;;
  *)                latin_check=1 ;;
esac
if [ "$latin_check" = 1 ] \
   && printf '%s' "$(basename "$hand")" | LC_ALL=C grep -q '[^ -~]'; then
  echo "⚠️  имя файла хендоффа не в латинице: $(basename "$hand")" >&2
  echo "    ключ живёт в строке «ветка:», имя файла свободно —" >&2
  echo "    зови латинским слагом задачи: inbox-push-trace.md" >&2
fi

# Чужой хендофф опаснее отсутствующего: проверяем принадлежность ДО свежести.
declared="$(declared_branch "$hand")"
cur="$(cd "$dir" && git rev-parse --abbrev-ref HEAD 2>/dev/null || true)"
if [ -n "$declared" ] && [ -n "$cur" ] && [ "$declared" != "$cur" ]; then
  echo "❌ ХЕНДОФФ ОТ ДРУГОЙ ЗАДАЧИ: в нём объявлена ветка «${declared}», текущая «${cur}»." >&2
  echo "   Это чужое состояние — продолжать по нему нельзя." >&2
  exit 3
fi
if [ -z "$declared" ]; then
  if [ "$auto" = 1 ]; then
    echo "❌ ПОДОБРАННЫЙ ХЕНДОФФ НЕ ОБЪЯВЛЯЕТ ВЕТКУ — принадлежность недоказуема:" >&2
    echo "   $hand" >&2
    echo "   допиши первой строкой «ветка: ${cur:-<ветка>}» либо передай файл" >&2
    echo "   вторым аргументом: hand.sh <каталог> <файл>" >&2
    exit 5
  fi
  echo "⚠️  в хендоффе нет строки «ветка:» — принадлежность не проверяется" >&2
fi

# Несвежий хендофф хуже отсутствующего. `-uall` обязателен: без него git
# схлопывает каталоги. Вывод — только `-z`: путь без кавычек, записи через NUL;
# `core.quotePath=false` больше не спасает — git 2.54.0 печатает в кавычках путь
# с пробелами, и гейт слеп на файлах задач Backlog (03.12.2026, DF-63). Запись —
# `XY путь`; за переименованием (`R`/`C` в статусе) идёт путь-источник,
# его пропускаем. Отказ называет и саму правку. `[[ ]]`, а не `case`: bash 3.2
# внутри `$(...)` не разбирает `case … ;;` — ошибка при исполнении, `bash -n` молчит.
newest="$(cd "$dir" && git status --porcelain -uall -z 2>/dev/null \
          | while IFS= read -r -d '' f; do
              if [[ "${f:0:2}" == *[RC]* ]]; then IFS= read -r -d '' src; fi
              f="${f:3}"
              [ -f "$f" ] && stat -f '%m %N' "$f"
            done \
          | sort -rn | head -1 || true)"
if [ -n "$newest" ] && [ "${newest%% *}" -gt "$(stat -f '%m' "$hand")" ]; then
  echo "⚠️  ХЕНДОФФ СТАРШЕ ПОСЛЕДНИХ ПРАВОК — обнови его до расщепления," >&2
  echo "    иначе свежая сессия начнёт с устаревшего состояния." >&2
  echo "    $hand" >&2
  echo "    последняя правка: ${newest#* }" >&2
  exit 2
fi

# Имя сессии — из «имя:» хендоффа; им же зовём таб.
sess="$(grep -m1 -E '^имя:' "$hand" 2>/dev/null | sed 's/^имя:[[:space:]]*//' || true)"
if [ -z "$sess" ]; then
  sess="?·${cur:-$(basename "$hand" .md)}"
  echo "⚠️  в хендоффе нет строки «имя:» — таб будет назван «${sess}»" >&2
  echo "    канон: имя: <код проекта>·<задача>, см. derflow/_capture.md" >&2
# LC_ALL=en_US.UTF-8 — как в claude-версии (DF-11, 12.11.2026): под C-локалью
# [[:alpha:]] кириллицу не признаёт, и буква без двойника («Л·лото») падала
# бы форма-гейтом раньше проверки омоглифов. Код — 1–3 буквы (конвенция
# владельца 02.12.2026, DF-60); в этой локали {1,3} считает буквы, не байты.
elif ! printf '%s' "$sess" | LC_ALL=en_US.UTF-8 grep -qE '^[[:alpha:]]{1,3}·.+$'; then
  echo "❌ ИМЯ НЕ В КАНОННОЙ ФОРМЕ: «${sess}»" >&2
  echo "   канон: имя: <код проекта>·<задача> — код из карты, 1–3 латинские буквы, разделитель «·»." >&2
  echo "   карта кодов — derflow/_capture.md" >&2
  echo "   поправь строку «имя:» и позови снова: $hand" >&2
  exit 4
fi

# Омоглиф: кириллическая буква, чей латинский двойник НЕОТЛИЧИМ в табе — в ЛЮБОЙ
# букве кода (DF-60, 02.12.2026: код стал из 1–3 букв, и код с кириллической С второй
# буквой проходил, а в табе читался как «DC»). Отказ называет код латиницей целиком.
# Карта проектов сюда не копируется: набор двойников — свойство алфавитов, не
# проектов, поэтому `Л` (двойника нет) проезжает. Замены в sed — литералы, без
# скобок [...]: bash 3.2 (macOS) видит в скобках с кириллицей только первый
# байт в любой локали — шаблон со скобками вокруг А совпадает и с Л.
code="${sess%%·*}"
latin="$(printf '%s' "$code" | sed -e 's/А/A/g' -e 's/а/a/g' -e 's/В/B/g' -e 's/в/b/g' \
  -e 's/Е/E/g' -e 's/е/e/g' -e 's/К/K/g' -e 's/к/k/g' -e 's/М/M/g' -e 's/м/m/g' \
  -e 's/Н/H/g' -e 's/н/h/g' -e 's/О/O/g' -e 's/о/o/g' -e 's/Р/P/g' -e 's/р/p/g' \
  -e 's/С/C/g' -e 's/с/c/g' -e 's/Т/T/g' -e 's/т/t/g' -e 's/У/Y/g' -e 's/у/y/g' \
  -e 's/Х/X/g' -e 's/х/x/g')"
if [ "$latin" != "$code" ]; then
  echo "❌ ОМОГЛИФ В ИМЕНИ: «${sess}»" >&2
  echo "   в коде «${code}» есть кириллическая буква — в табе она неотличима" >&2
  echo "   от латинской, и та уже может принадлежать другому проекту." >&2
  echo "   латиницей это пишется «${latin}» — карта кодов derflow/_capture.md." >&2
  echo "   поправь строку «имя:» и позови снова: $hand" >&2
  exit 4
fi

# Код — из карты (DF-64, решение владельца 03.12.2026: отказ). Карта живёт в
# каноне (derflow/_capture.md, «Карта кодов живёт ЗДЕСЬ») и читается на лету —
# копия в скрипте разъехалась бы молча. Старые коды C·, S·, Л· и любой, которого
# в карте нет, отказывают так же: традиции открывать старые хендоффы нет, а имя
# назначает владелец. Нет файла карты или в нём ни одного кода — гейт молчит
# с предупреждением: своя поломка не должна запирать расщепление.
# HAND_CAPTURE_MAP — подмена пути карты (стенд hand-bite.sh).
capmap="${HAND_CAPTURE_MAP:-$HOME/.claude/skills/derflow/_capture.md}"
mapcodes=""
if [ -r "$capmap" ]; then
  mapcodes="$(awk '/Карта кодов живёт ЗДЕСЬ/{on=1} on&&/^  Код — /{exit} on' "$capmap" \
    | LC_ALL=C grep -oE '`[A-Za-z]{1,3}` [A-Za-z]' | cut -d'`' -f2 || true)"
fi
if [ "$code" = "?" ]; then
  :  # аварийное имя фолбэка («?·…»): строки «имя:» нет, предупреждение уже выше
elif [ -z "$mapcodes" ]; then
  echo "⚠️ карта кодов не прочитана ($capmap) — код «${code}» не сверен" >&2
elif ! printf '%s\n' "$mapcodes" | grep -qxF -- "$code"; then
  echo "❌ КОДА НЕТ В КАРТЕ: «${code}» (имя «${sess}»)" >&2
  echo "   карта кодов — derflow/_capture.md; код проекта назначает владелец." >&2
  echo "   спроси его, какой код у этого проекта, впиши в «имя:» и позови снова: $hand" >&2
  exit 4
fi

kimi_bin="$HOME/.kimi-code/bin/kimi"
[ -x "$kimi_bin" ] || { echo "❌ нет бинаря kimi: $kimi_bin" >&2
  echo "   ставится: curl -fsSL https://code.kimi.com/kimi-code/install.sh | bash" >&2
  exit 7; }

# Посев читает хендофф и СРАЗУ продолжает работу: интерактиву хватает одного
# сообщения, разрешения он спросит сам, вживую. Путь хендоффа — АБСОЛЮТНЫЙ:
# надёжен при любом cwd преемника.
# Имя ОДНО на хендофф, а расщеплять по нему можно сколько угодно раз — табы
# получались неотличимы (боевое 12.11.2026, три окна одного имени; починено в
# версии для Claude, здесь перенесено). Занятое имя получает « 2», « 3»…
# Занятость — два источника: заголовки табов Ghostty (имя здесь едет OSC-ом, в
# `ps` его нет) и резерв-каталоги на две минуты: второй вызов подряд приходит
# раньше, чем заголовок первого таба выставлен. Резерв атомарен (mkdir).
# Заголовок совпадает с именем целиком либо оканчивается « имя» (перед ним
# может стоять значок статуса) — подстрока не годится: «X» входит в «X 2».
# Ghostty не запущен — опрашивать нечего (и будить его незачем).
gh_titles=""
if pgrep -xi ghostty >/dev/null 2>&1; then
  gh_titles="$(osascript 2>/dev/null <<'AS' || true
tell application "Ghostty"
  set out to ""
  repeat with w in windows
    repeat with t in tabs of w
      set out to out & (name of t) & linefeed
    end repeat
  end repeat
  return out
end tell
AS
)"
fi
name_taken() {
  local line
  while IFS= read -r line; do
    [ "$line" = "$1" ] && return 0
    case "$line" in *" $1") return 0 ;; esac
  done <<EOF
$gh_titles
EOF
  return 1
}
claims="${TMPDIR:-/tmp}/derflow-hand/names"
mkdir -p "$claims"
find "$claims" -mindepth 1 -maxdepth 1 -mmin +2 -exec rmdir {} + 2>/dev/null || true
base_sess="$sess"
n=1
while :; do
  cand="$base_sess"; [ "$n" -gt 1 ] && cand="$base_sess $n"
  key="$(printf '%s' "$cand" | md5 -q)"
  if ! name_taken "$cand"; then
    if [ "$dry" = 1 ]; then sess="$cand"; break; fi
    if mkdir "$claims/$key" 2>/dev/null; then sess="$cand"; break; fi
  fi
  n=$((n + 1))
done
[ "$sess" != "$base_sess" ] && echo "ℹ️  имя «${base_sess}» занято — таб назван «${sess}»" >&2

seed="${sess} — прочитай ${hand}: там всё состояние и порядок шагов. Продолжай работу по ним сразу, не переспрашивая."

echo "каталог: $dir"
echo "хендофф: ${hand#$dir/}"
echo "имя:     $sess"
echo "посев:   $seed"

# Ни ${var@Q} (нет в bash 3.2), ни printf %q (разносит UTF-8 по байтам, а промпт
# русский). Оборачиваем в одинарные кавычки, экранируя только их сами.
sq() { printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"; }
q_dir="$(sq "$dir")"
q_sess="$(sq "$sess")"
q_seed="$(sq "$seed")"
q_kimi="$(sq "$kimi_bin")"

# PATH у порождённого таба ГОЛЫЙ: лончер запускается как #!/bin/zsh — не login
# и не интерактивный, профили не читаются. Отдаём ребёнку PATH РОДИТЕЛЯ.
q_path="$(sq "$PATH")"

launch_dir="${TMPDIR:-/tmp}/derflow-hand"
mkdir -p "$launch_dir"
# Launcher не удаляет сам себя — гонка. Метём по возрасту при следующем запуске.
find "$launch_dir" -name 'hand-*.sh' -type f -mtime +1 -delete 2>/dev/null || true
launcher="$launch_dir/hand-$$.sh"

cat > "$launcher" <<LAUNCHER
#!/bin/zsh
export PATH=$q_path
# Живой бинарь — локальная сборка с патчем: staged-апдейт молча вернёт
# апстрим, поэтому авто-обновление выключено (kimi upgrade не запускать).
export KIMI_CODE_NO_AUTO_UPDATE=1
cd $q_dir || exit 1
# Заголовок таба — наш OSC 0. Автотитул выключен конфигом
# (auto_session_title=false, doc-2 п. 4): единственная конкурирующая запись —
# OSC 0 при аттаче сессии (updateTerminalTitle), поэтому хватает ОДНОЙ записи
# после него; цикл 2–40 с ушёл вместе с автотитулом.
( sleep 3; printf '\\033]0;%s\\007' $q_sess > /dev/tty 2>/dev/null ) &
if ! [ -x $q_kimi ]; then
  echo "❌ kimi не найден — сессия не стартует"
  echo "искали: $q_kimi"
  exec zsh -i          # держим таб открытым, иначе ошибка мигнёт и исчезнет
fi
KIMI_TUI_PROMPT=$q_seed exec $q_kimi
LAUNCHER
chmod +x "$launcher"

if [ "$dry" = 1 ]; then
  echo "launcher: $launcher"
  sed 's/^/    /' "$launcher"
  echo "доставка: new tab в окне родителя; последний рубеж — open -a Ghostty.app"
  rm -f "$launcher"
  exit 0
fi

# Родитель опознаётся СВОИМ ТАБОМ, а не именем: hand.sh запущен ИЗ него, значит
# у процесса сессии есть tty, и запись OSC-заголовка в /dev/ttysNNN метит ровно
# тот таб. (У kimi-cli-сессии, запущенной из Ghostty, tty в предках есть.)
parent_tty=""
_pid="${CLAUDE_PID:-$$}"
for _ in 1 2 3 4 5 6 7 8; do
  case "$_pid" in ''|0|1) break ;; esac
  _t="$(ps -o tty= -p "$_pid" 2>/dev/null | tr -d ' ')"
  case "$_t" in
    ''|'??') _pid="$(ps -o ppid= -p "$_pid" 2>/dev/null | tr -d ' ')" ;;
    *) parent_tty="/dev/$_t"; break ;;
  esac
done

gh_snapshot() {
  osascript 2>/dev/null <<'AS' || true
tell application "Ghostty"
  set out to ""
  repeat with w in windows
    repeat with t in tabs of w
      set out to out & "ID:" & (id of t) & linefeed & "NM:" & (name of t) & linefeed
    end repeat
  end repeat
  return out
end tell
AS
}

# Метка временная: снимок заголовков → пометка → выбор → возврат заголовка.
picked=0
parent_win=""
if [ -n "$parent_tty" ] && [ -w "$parent_tty" ]; then
  snap="$(gh_snapshot)"
  [ -n "$snap" ] || echo "⚠️  Ghostty не отвечает по AppleScript — метку не ставлю" >&2
fi
if [ -n "$parent_tty" ] && [ -w "$parent_tty" ] && [ -n "${snap:-}" ]; then
  mark="derflow-parent-$$-${RANDOM}"
  mid=""
  for _ in 1 2 3 4 5; do
    printf '\033]0;%s\007' "$mark" > "$parent_tty" 2>/dev/null || true
    sleep 0.12
    mid="$(osascript 2>/dev/null <<AS || true
tell application "Ghostty"
  repeat with w in windows
    repeat with t in tabs of w
      if (name of t) contains "$mark" then
        select tab t
        return ((id of w) & "|" & (id of t)) as text
      end if
    end repeat
  end repeat
  return ""
end tell
AS
)"
    [ -n "$mid" ] && break
  done
  case "$mid" in *'|'*) parent_win="${mid%%|*}"; mid="${mid##*|}" ;; esac
  if [ -n "$mid" ]; then
    old="$(printf '%s\n' "$snap" | awk -v id="$mid" \
      '/^ID:/{cur=substr($0,4)} /^NM:/{if(cur==id){print substr($0,4); exit}}')"
    if [ -n "$old" ]; then
      printf '\033]0;%s\007' "$old" > "$parent_tty" 2>/dev/null || true
    else
      echo "⚠️  заголовок родителя не восстановить — снимок его не знал;" >&2
      echo "    TUI перерисует экран сам, заголовок поставит наш лончер." >&2
    fi
    picked=1
    echo "родительский таб опознан по tty ($parent_tty), окно $parent_win"
  fi
fi

# Фолбэк — опознание по имени (верно в цепочке «та же задача дальше»).
if [ "$picked" = 0 ]; then
  as_sess="$(printf '%s' "$sess" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g')"
  hits="$(osascript 2>/dev/null <<AS || true
tell application "Ghostty"
  set foundT to {}
  set foundW to {}
  repeat with w in windows
    repeat with t in tabs of w
      if (name of t) contains "$as_sess" then
        set end of foundT to t
        set end of foundW to w
      end if
    end repeat
  end repeat
  if (count of foundT) is 1 then
    select tab (item 1 of foundT)
    return "1|" & (id of (item 1 of foundW))
  end if
  return (count of foundT) as text
end tell
AS
)"
  case "$hits" in *'|'*) parent_win="${hits##*|}"; hits="${hits%%|*}" ;; esac
  case "$hits" in
    1) echo "родительский таб «${sess}» опознан по имени, окно $parent_win" ;;
    ""|0) echo "⚠️  родителя не опознать: tty нет и таба «${sess}» нет —" >&2
          echo "    новый встанет по умолчанию, не рядом" >&2 ;;
    *) echo "⚠️  табов с именем «${sess}»: ${hits} — родитель неоднозначен," >&2
       echo "    новый встанет по умолчанию: угадывать хуже, чем не двигать фокус." >&2 ;;
  esac
fi

# Доставка НАЗЫВАЕТ окно, а не надеется на переднее.
asq() { printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g'; }
as_launcher="$(asq "$launcher")"
as_dir="$(asq "$dir")"

deliver() {
  osascript 2>/dev/null <<AS || true
tell application "Ghostty"
  set target to missing value
  if "$1" is "" then
    set target to front window
  else
    repeat with w in windows
      if (id of w) is "$1" then set target to w
    end repeat
  end if
  if target is missing value then return ""
  set cfg to new surface configuration
  set command of cfg to "$as_launcher"
  set initial working directory of cfg to "$as_dir"
  set wait after command of cfg to true
  set nt to new tab in target with configuration cfg
  activate window target
  select tab nt
  return (id of nt) as text
end tell
AS
}

opened="$(deliver "$parent_win")"
if [ -n "$opened" ] && [ -n "$parent_win" ]; then
  echo "таб открыт рядом с родителем: окно $parent_win, таб $opened"
elif [ -n "$opened" ]; then
  echo "⚠️  родитель не опознан — таб открыт в ПЕРЕДНЕМ окне ($opened)," >&2
  echo "    рядом с родителем он не гарантирован." >&2
else
  open -a Ghostty.app "$launcher"
  echo "⚠️  прямая доставка не отработала — отдал файл через LaunchServices." >&2
  echo "    Исход не проверяем: сессия может приехать с задержкой и новым окном." >&2
  echo "    Не увидел её рядом — считай расщепление несостоявшимся и зови снова." >&2
fi
# Кика больше нет: посев KIMI_TUI_PROMPT запускает работу сам (патч
# derflow-hand). Заголовок таба лончер переписывает один раз через 3 с —
# автотитул выключен (auto_session_title=false), конкурирующая запись TUI
# остаётся только при аттаче сессии (doc-2 п. 4).
