---
id: DF-66
title: >-
  Записать хук Stop харнесса в канон derflow, чтобы install.sh --check не видел
  дрейф
status: To Do
assignee: []
created_date: '2026-12-02T17:47:28Z'
updated_date: '2026-12-03T20:09:46Z'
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
- [ ] #3 Хук Stop по-прежнему срабатывает в Claude Code и ZCode после раскладки (живой прогон, журнал харнесса)
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
03.12.2026: решение владельца — вариант (а), хук Stop в хостах derflow; decision-3. AC2/AC3 (правка hosts/claude/settings.json, hosts/zcode/hooks.json, ./install.sh, живой прогон Stop) — по слову владельца.

03.12.2026: хук — обёртка core/hooks/harness-stop.py (ставит ~/.claude/hooks → симлинк на core/hooks), запись в hosts/claude/settings.json и в слот Stop hosts/zcode/hooks.json (zcode-hooks.py не принимает в эталон скрипт вне каталогов install.sh и один слот на matcher). Живой ~/.claude/settings.json поправлен руками (бэкап ~/backups/settings.json.df66), ./install.sh прогнан, чужую запись type=process в ~/.zcode/cli/config.json снял вручную (бэкап ~/backups/zcode-config.json.df66, bak install.sh рядом). --check: дрейфа нет. AC3: обёртка пишет idle в журнал на изолированном HARNESS_HOME (seq 2, type idle); прогон в настоящих сессиях Claude Code/ZCode с задачей харнесса не делался.
<!-- SECTION:NOTES:END -->
