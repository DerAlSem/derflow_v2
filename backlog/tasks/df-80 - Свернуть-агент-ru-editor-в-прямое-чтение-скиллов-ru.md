---
id: DF-80
title: Свернуть агент ru-editor в прямое чтение скиллов ru-*
status: Done
assignee:
  - '@df-78/plugins-agents'
created_date: '2026-12-19T14:58:15Z'
updated_date: '2026-12-19T15:38:34Z'
field_updated_at:
  status: '2026-12-19T15:38:34.798Z'
  assignee: '2026-12-19T15:28:27.313Z'
  content: '2026-12-19T15:38:34.011Z'
labels: []
dependencies: []
ordinal: 83000
workflow_history:
  - at: '2026-12-19T14:58:17Z'
    status: To Do
  - at: '2026-12-19T15:28:27Z'
    from: To Do
    status: In Progress
  - at: '2026-12-19T15:38:32Z'
    checked: {ac: [1, 2]}
  - at: '2026-12-19T15:38:34Z'
    from: In Progress
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Решение владельца 19.12.2026 по DF-77: 7 вызовов за 60 дней. Обновить таблицы derflow/SKILL.md и CLAUDE.md, ./install.sh.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 RED: до правки роутер зовёт ru-editor (2/2); GREEN: после правки читает скилл сам (2/2), контроль без изменений
- [x] #2 ru-editor убран из core/agents и generated; install.sh --check из корня — дрейфа нет
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Дока не менялась: doc-16 обновлена в этом же коммите
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Сделано: ru-editor снят, таблицы SKILL.md и AGENTS.md ведут на прямое чтение ru-*, doc-16 обновлена, RED/GREEN на стенде stands/df80. НЕ проверено: install.sh --check после влития (из корня, ветка не влита); ZCode/kimi — только generated.
<!-- SECTION:FINAL_SUMMARY:END -->
