---
id: DF-86
title: 'Codex: метр контекста и правило расщепления — порт с Claude и ZCode'
status: Done
assignee:
  - '@df-86/codex-context-meter'
created_date: '2026-12-27T11:06:35Z'
updated_date: '2026-12-27T12:41:12Z'
field_updated_at:
  assignee: '2026-12-27T11:06:41.370Z'
  content: '2026-12-27T12:41:11.096Z'
  status: '2026-12-27T12:41:12.133Z'
labels: []
dependencies: []
documentation:
  - doc-20
priority: high
type: feature
ordinal: 89000
workflow_history:
  - at: '2026-12-27T11:06:38Z'
    status: In Progress
  - at: '2026-12-27T11:44:10Z'
    checked: {ac: [1, 2, 3, 5]}
  - at: '2026-12-27T12:29:26Z'
    checked: {ac: [4]}
  - at: '2026-12-27T12:39:32Z'
    checked: {ac: [6]}
  - at: '2026-12-27T12:41:12Z'
    from: In Progress
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
В Codex нет ни одной из трёх частей, какие есть у Claude и ZCode: показание (ядро context-meter.py опознаёт среду по ZCODE_SESSION_ID и transcript_path), правило (в ~/.codex/AGENTS.md его нет) и рычаг (хоста codex и цели codex в hand.sh нет). Замер 26–27.12.2026, сессия 01a2a474 (gpt-6.2-astra, 273 запроса, 33,0 млн входных токенов, 97,9% из них из кэша): лимит 5 часов дошёл до 100% три раза, контекст 244 тыс. дошёл до сжатия и снова вырос до 194 тыс. при окне 258 400. Расчёт на том же логе: расщепление от 80 тыс. оставляет 48% потерь (1,3 окна) против 100% (3,0 окна) без него.

Строим: хост hosts/codex/: адаптер метра на событии отправки промпта; порог по цене вызова — предлагать от 80 тыс., расщеплять от 100 тыс.; правило в ~/.codex/AGENTS.md без чисел (ссылается на хук); рычаг расщепления. Правки вне репозитория — с согласия владельца. Хендофф родителя: .claude/handoff/codex-context-meter.md в корне.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Хук Codex на событии отправки промпта печатает ctx: <N>k/<окно>k (<pct>%), где N — вход последнего запроса сессии; на rollout сессии 01a2a474 выходит ctx: 194k/258k (75%)
- [x] #2 От 80 тыс. токенов к строке добавлено предложение расщепления, от 100 тыс. — приказ с именем рычага; оба числа живут только в hosts/codex/hooks/context-meter.py
- [x] #3 ./install.sh --only codex раскладывает адаптер и эталон hooks.json двумя симлинками — ~/.codex/hooks/context-meter.py и ~/.codex/hooks.json целиком (регистрация хуков Codex 0.180.0 — hooks.json, не config.toml); ~/.codex/config.toml не трогает; ./install.sh --check называет дрейф; на стенде с --codex-dir на поддельном HOME проверено с укусами
- [x] #4 Рычаг расщепления назван в строке порога, и агент Codex может исполнить его из своей сессии — доказано пробой
- [x] #5 Сшивка описана по факту кода: новая дока capability про метр Codex и строка в doc-4
- [x] #6 Живой промпт в Codex показывает ctx:, а правило расщепления лежит в ~/.codex/AGENTS.md — после согласия владельца на правки вне репозитория
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Разведка контракта хуков Codex: stdin, вывод, регистрация, запуск с промптом — сделано (отчёт разведчика, сверено по строкам бинаря 0.180.0).
2. Адаптер hosts/codex/hooks/context-meter.py — сделано: источник, хвост, вход main(), пороги и тексты в line(), self-test с прогоном main() на синтетическом stdin.
3. Блок codex в install.sh (--only codex, --codex-dir) и эталон hosts/codex/hooks.json — сделано; стенд на поддельном HOME с укусами зелёный.
4. Рычаг — сделано и доказано пробой 27.12.2026 15:24 MSK: из Codex-агента hand.sh с HAND_CLIENT=codex открыл таб рядом с родителем, промпт лончера дошёл до новой сессии дословно.
5. Доки — сделано: doc-20 и строка в doc-4; 27.12.2026 15:40 MSK doc-20 дополнена живой стадией.
6. Влитие ff в main корня, установка в ~/.codex и правило в ~/.codex/AGENTS.md — сделано 27.12.2026 15:16 MSK по согласию владельца (14:45 MSK); доверие через /hooks — владелец; живой промпт — строка ctx: в rollout сессии 01a2a474, 15:35 MSK.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Закрыта 27.12.2026 15:40 MSK (сессии «DF·86-метр-1», «-2», «-3»). Код влит ff в main корня (5b49264 → 5a3bbdf и закрывающий коммит), без пуша; из корня ./install.sh --only codex — два симлинка в ~/.codex; ./install.sh --check по codex зелёный, единственный дрейф не наш — kimi-work: skills/derflow отстал от core (не чинен, ждёт слова владельца). Правило — раздел «Контекст сессии» в ~/.codex/AGENTS.md перед «## Разведка»; копия файла до правки — /tmp/df86-codex-AGENTS.md.before.

Живая стадия. Хук доверен владельцем через /hooks: в [hooks.state] config.toml появился trusted_hash, строки enabled нет — и без неё хук исполняется. 27.12.2026 15:35 MSK промпт в сессии 01a2a474 (квота Codex исчерпана, модель ответила отказом «usage limit»): в лог-базе ~/.codex/logs_2.sqlite два хука UserPromptSubmit стартовали параллельно (Ponytail и наш), в rollout сразу за промптом легло сообщение developer «ctx: 194k/258k (75%) ‼ расщепи сессию САМ: …» — 194 332 входа при окне 258 400. Вывод хука уходит в контекст модели, в чате TUI не показывается. Рычаг: 15:24 MSK из Codex-агента (сессия vocal-cut, tty ttys016) HAND_CLIENT=codex ~/.zcode/scripts/hand.sh . p.md открыл таб рядом с родителем (окно tab-group-7867b9c460, таб tab-7869ef0200), песочница пустила osascript; новая сессия 01a2b775 в каталоге пробы приняла промпт лончера дословно и упёрлась в квоту.

Ревью до владельца (27.12.2026): два независимых ревьюера, багов нет. Находки не блокирующие: hand.sh:554 — проверка собранного CLI ZCode безусловна и стоит раньше ветки codex (как у opencode); у TUI Codex 0.180.0 свой заголовок терминала ([tui].terminal_title, /title) — может перебить OSC от hand.sh, в живом прогоне заголовок не сверен; импорт настроек из Claude Code — только явная команда /import (модуль external-agent-migration), пишет ~/.codex/hooks.json и ~/.codex/hooks/, правила перезаписи не проверены — после /import сверить ls -la ~/.codex/hooks.json ~/.codex/hooks/ и git status корня.

Контракт хуков Codex CLI 0.180.0 — документация developers.openai.com/codex/hooks, исходники тега rust-v0.180.0 и строки бинаря: регистрация — файл $CODEX_HOME/hooks.json (поэтому AC #3 переписан: не config.toml); stdin UserPromptSubmit несёт session_id (id сессии), вывод — plain stdout в контекст модели, код 0; новый или изменённый хук пропускается до доверия командой /hooks в TUI. Живого сэмпла stdin нет: в изолированном CODEX_HOME без auth.json до хука дело не доходит. Цель codex в hand.sh только ручная (HAND_CLIENT=codex): у TUI Codex есть tty, и по ней родитель-Codex от ztui не отличить.

Контракт данных rollout снят с живого файла до парсера: последняя запись event_msg/token_count несёт info.last_token_usage.input_tokens и info.model_context_window; по 25 rollout 1333 записи из 1333 совпали с token_usage_record.usage.input_tokens; записи до 923 Б; task_started может лежать за 600 КБ до конца. Все token_usage_record в rollout принадлежат главной сессии. session_meta.context_window — не число. Старые rollout сжаты (.jsonl.zst). Живой Codex владельца — TUI в Ghostty (tty ttys000, каталог turbo01).
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Ждёт тебя: решение — дрейф kimi-work (skills/derflow отстал от core) лечится полным ./install.sh из корня, без слова не запускал; закрыть таб пробы Codex (каталог /private/tmp/df86-lever-probe). НЕ проверено: показание вторым промптом новой сессии (первый ответ модели отсечён квотой), заголовок нового таба, правила перезаписи при /import. Пуш не делал.

Сделано: адаптер метра hosts/codex/hooks/context-meter.py с порогами 80 и 100 тыс. и приказом с рычагом; эталон hooks.json; блок codex в install.sh (--only codex, --codex-dir); цель codex в hand.sh (HAND_CLIENT=codex); правило в ~/.codex/AGENTS.md; doc-20 и строка в doc-4. Проверено на живом: строка ctx: 194k/258k (75%) в rollout сессии 01a2a474; рычаг из Codex-агента открыл таб рядом с родителем.

Найдено: вывод хука — сообщение developer в rollout, в чате TUI его не видно; доверия через /hooks достаточно, строка enabled не нужна; /import в Codex пишет hooks.json и .codex/hooks — после него сверять симлинки; hand.sh требует собранный CLI ZCode и для цели codex.
<!-- SECTION:FINAL_SUMMARY:END -->
