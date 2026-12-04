---
id: DF-66
title: >-
  Записать хук Stop харнесса в канон derflow, чтобы install.sh --check не видел
  дрейф
status: Done
assignee: []
created_date: '2026-12-02T17:47:28Z'
updated_date: '2026-12-04T14:34:20Z'
labels: []
dependencies: []
ordinal: 65000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Хук `python3 /Users/deralsem/dev/derharness/stop.py` (событие idle для харнесса derharness, DH-4, decision-7) владелец 02.12.2026 велел поставить везде: он вручную добавлен в `~/.claude/settings.json` и в `~/.zcode/cli/config.json` (резервные копии в `~/backups/derharness-hook-*`). `install.sh --check` теперь показывает дрейф claude-хуков, потому что эталон `hosts/claude/settings.json` о хуке не знает; а `install.sh` для ztui приводит записи derflow к `hosts/zcode/hooks.json` и может затереть чужую. Хук принадлежит derharness, не derflow: нужно решить, где он живёт в каноне.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Решено и записано, где канон хука харнесса: в hosts derflow или отдельным слоем; решение оформлено в decision
- [x] #2 `./install.sh --check` не показывает дрейф из-за хука; `./install.sh` не затирает запись хука в ~/.zcode/cli/config.json
- [x] #3 Хук Stop по-прежнему срабатывает в Claude Code и ZCode после раскладки (живой прогон, журнал харнесса)
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
03.12.2026: решение владельца — вариант (а), хук Stop в хостах derflow; decision-3. AC2/AC3 (правка hosts/claude/settings.json, hosts/zcode/hooks.json, ./install.sh, живой прогон Stop) — по слову владельца.

03.12.2026: хук — обёртка core/hooks/harness-stop.py (ставит ~/.claude/hooks → симлинк на core/hooks), запись в hosts/claude/settings.json и в слот Stop hosts/zcode/hooks.json (zcode-hooks.py не принимает в эталон скрипт вне каталогов install.sh и один слот на matcher). Живой ~/.claude/settings.json поправлен руками (бэкап ~/backups/settings.json.df66), ./install.sh прогнан, чужую запись type=process в ~/.zcode/cli/config.json снял вручную (бэкап ~/backups/zcode-config.json.df66, bak install.sh рядом). --check: дрейфа нет. AC3: обёртка пишет idle в журнал на изолированном HARNESS_HOME (seq 2, type idle); прогон в настоящих сессиях Claude Code/ZCode с задачей харнесса не делался.

AC3, живой прогон 04.12.2026 (из ~/dev/derharness, чек-ин на DH-11, журнал ~/.harness/journal.jsonl). Claude Code, сессия 7c51054a: чек-ин #198, ходов 3 → idle #199, #200, #201 (3 из 3). ZCode, сессия sess_e70f0d9e-25a1-44e5-940e-d6d6c3184741: MCP harness подключён, чек-ин #202, ходов 2 → idle #203, #204 (2 из 2). Хук Stop пишет idle на обоих хостах, по одному на конец хода. Пометка: id сессии ZCode с префиксом sess_. Чекбокс AC3 не отмечал — закрывает штаб.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Ждёт тебя: ничего.
Сделано: хук Stop харнесса записан в хосты derflow (decision-3), install.sh не затирает, --check без дрейфа; живой прогон 04.12 на двух хостах — Claude Code 3 хода/3 idle (#199–201), ZCode 2 хода/2 idle (#203–204), журнал сверен мной.
Найдено: id сессий ZCode с префиксом sess_; без чек-ина idle не пишется (по замыслу).
<!-- SECTION:FINAL_SUMMARY:END -->
