---
id: DF-91
title: 'dispatch-nudge: неудачный dispatch снимает блок правки'
status: Backlog
assignee: []
created_date: '2027-01-01T10:14:54Z'
due_date: '2027-01-08'
labels: []
dependencies: []
ordinal: 94000
workflow_history:
  - at: '2027-01-01T10:14:56Z'
    status: Backlog
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Маркер ставится по команде dispatch, а не по факту запуска GLM: два повтора AC #4 DF-89 — запуск отказал, сессия писала код сама. Ждёт решения владельца: (а) блок снимает только настоящий запуск, сессия останавливается и спрашивает; (б) пятая строка «сам: dispatch не работает».
<!-- SECTION:DESCRIPTION:END -->
