---
id: DF-91
title: 'dispatch-nudge: неудачный dispatch снимает блок правки'
status: In Progress
assignee:
  - '@glm'
created_date: '2027-01-01T10:14:54Z'
updated_date: '2027-01-01T10:41:38Z'
field_updated_at:
  status: '2027-01-01T10:41:38.681Z'
  assignee: '2027-01-01T10:41:38.681Z'
  content: '2027-01-01T10:39:48.234Z'
labels: []
dependencies: []
ordinal: 94000
workflow_history:
  - at: '2027-01-01T10:14:56Z'
    status: Backlog
  - at: '2027-01-01T10:15:45Z'
    from: Backlog
    status: To Do
  - at: '2027-01-01T10:39:47Z'
    from: To Do
    status: In Progress
  - at: '2027-01-01T10:41:28Z'
    from: In Progress
    status: To Do
  - at: '2027-01-01T10:41:38Z'
    from: To Do
    status: In Progress
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Маркер ставится по команде dispatch, а не по факту запуска GLM: два повтора AC #4 DF-89 — запуск отказал, сессия писала код сама. Ждёт решения владельца: (а) блок снимает только настоящий запуск, сессия останавливается и спрашивает; (б) пятая строка «сам: dispatch не работает».
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Отказавший или не стартовавший dispatch не снимает блок правки
- [ ] #2 Блок снимает событие launch этой сессии в журнале харнесса
- [ ] #3 При отказе dispatch причина хука и канон велят остановиться и спросить владельца вопросом с вариантами и рекомендацией
- [ ] #4 Блок снимает и ответ владельца с «сам: разрешаю» (из вопроса или сообщения); тот же текст от модели или из tool_result не снимает
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
01.01.2027, решение владельца: вариант (а) — блок снимает только настоящий запуск GLM; при отказе dispatch сессия останавливается и спрашивает. Передано в новую сессию: .claude/handoff/df91-failed-dispatch.md.

01.01.2027: решение владельца — снятие по своей строке, спрашивать обычным вопросом с вариантами и рекомендацией. Правка derharness (by из CLAUDE_CODE_SESSION_ID) одобрена.
<!-- SECTION:NOTES:END -->
