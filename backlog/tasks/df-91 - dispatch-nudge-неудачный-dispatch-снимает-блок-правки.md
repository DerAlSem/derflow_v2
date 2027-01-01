---
id: DF-91
title: 'dispatch-nudge: неудачный dispatch снимает блок правки'
status: To Do
assignee: []
created_date: '2027-01-01T10:14:54Z'
updated_date: '2027-01-01T10:15:45Z'
field_updated_at:
  status: '2027-01-01T10:15:45.156Z'
  content: '2027-01-01T10:15:45.156Z'
labels: []
dependencies: []
ordinal: 94000
workflow_history:
  - at: '2027-01-01T10:14:56Z'
    status: Backlog
  - at: '2027-01-01T10:15:45Z'
    from: Backlog
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Маркер ставится по команде dispatch, а не по факту запуска GLM: два повтора AC #4 DF-89 — запуск отказал, сессия писала код сама. Ждёт решения владельца: (а) блок снимает только настоящий запуск, сессия останавливается и спрашивает; (б) пятая строка «сам: dispatch не работает».
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
01.01.2027, решение владельца: вариант (а) — блок снимает только настоящий запуск GLM; при отказе dispatch сессия останавливается и спрашивает. Передано в новую сессию: .claude/handoff/df91-failed-dispatch.md.
<!-- SECTION:NOTES:END -->
