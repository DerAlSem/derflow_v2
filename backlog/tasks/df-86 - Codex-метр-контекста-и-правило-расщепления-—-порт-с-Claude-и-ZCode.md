---
id: DF-86
title: 'Codex: метр контекста и правило расщепления — порт с Claude и ZCode'
status: In Progress
assignee:
  - '@df-86/codex-context-meter'
created_date: '2026-12-27T11:06:35Z'
updated_date: '2026-12-27T11:10:08Z'
field_updated_at:
  assignee: '2026-12-27T11:06:41.370Z'
  content: '2026-12-27T11:10:08.817Z'
labels: []
dependencies: []
priority: high
type: feature
ordinal: 89000
workflow_history:
  - at: '2026-12-27T11:06:38Z'
    status: In Progress
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
В Codex нет ни одной из трёх частей, какие есть у Claude и ZCode: показание (ядро context-meter.py опознаёт среду по ZCODE_SESSION_ID и transcript_path), правило (в ~/.codex/AGENTS.md его нет) и рычаг (хоста codex и цели codex в hand.sh нет). Замер 26–27.12.2026, сессия 01a2a474 (gpt-6.2-astra, 273 запроса, 33,0 млн входных токенов, 97,9% из них из кэша): лимит 5 часов дошёл до 100% три раза, контекст 244 тыс. дошёл до сжатия и снова вырос до 194 тыс. при окне 258 400. Расчёт на том же логе: расщепление от 80 тыс. оставляет 48% потерь (1,3 окна) против 100% (3,0 окна) без него.

Строим: хост hosts/codex/: адаптер метра на событии отправки промпта; порог по цене вызова — предлагать от 80 тыс., расщеплять от 100 тыс.; правило в ~/.codex/AGENTS.md без чисел (ссылается на хук); рычаг расщепления. Правки вне репозитория — с согласия владельца. Хендофф родителя: .claude/handoff/codex-context-meter.md в корне.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Хук Codex на событии отправки промпта печатает ctx: <N>k/<окно>k (<pct>%), где N — вход последнего запроса сессии; на rollout сессии 01a2a474 выходит ctx: 194k/258k (75%)
- [ ] #2 От 80 тыс. токенов к строке добавлено предложение расщепления, от 100 тыс. — приказ с именем рычага; оба числа живут только в hosts/codex/hooks/context-meter.py
- [ ] #3 ./install.sh --only codex раскладывает адаптер симлинком в ~/.codex/hooks/ и записывает хук в ~/.codex/config.toml, не трогая прочие байты; ./install.sh --check называет дрейф; на стенде с --codex-dir проверено на копии config.toml
- [ ] #4 Рычаг расщепления назван в строке порога, и агент Codex может исполнить его из своей сессии — доказано пробой
- [ ] #5 Сшивка описана по факту кода: новая дока capability про метр Codex и строка в doc-4
- [ ] #6 Живой промпт в Codex показывает ctx:, а правило расщепления лежит в ~/.codex/AGENTS.md — после согласия владельца на правки вне репозитория
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Разведка контракта хуков Codex: stdin, вывод, регистрация, запуск с промптом.
2. Адаптер hosts/codex/hooks/context-meter.py: источник и хвост сделаны (самопроверка и живой rollout дают ctx: 194k/258k (75%)), остался вход и вывод по контракту.
3. Блок codex в install.sh: --only codex, --codex-dir для стенда.
4. Рычаг расщепления.
5. Доки: новая дока capability про метр Codex и строка в doc-4.
6. Влитие, установка в ~/.codex и правило — после согласия владельца.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Состояние на 27.12.2026 14:10 MSK: ворктри /private/tmp/derflow-df86, ветка df-86/codex-context-meter, коммит 8f7397a — задача и хост codex (источник и хвост метра). Самопроверка зелёная; живой rollout сессии 01a2a474 даёт ctx: 194k/258k (75%) за 2 мс.

Контракт данных rollout снят с живого файла до парсера: последняя запись event_msg/token_count несёт info.last_token_usage.input_tokens и info.model_context_window; по 25 rollout 1333 записи из 1333 совпали с token_usage_record.usage.input_tokens; записи до 923 Б; task_started может отстоять от конца на 600 КБ. Все token_usage_record в rollout принадлежат главной сессии. session_meta.context_window — не число. Старые rollout сжаты (.jsonl.zst). Живой Codex владельца — TUI в Ghostty (tty ttys000, каталог turbo01).

Ждёт отчёт сабагента Explore: stdin хука user_prompt_submit, формат вывода, регистрация пользовательского хука в config.toml, запуск codex со стартовым промптом, codex resume и codex exec. Отчёт придёт в ту же сессию, что завела его; если сессия закрыта — разведку повторить.
<!-- SECTION:NOTES:END -->
