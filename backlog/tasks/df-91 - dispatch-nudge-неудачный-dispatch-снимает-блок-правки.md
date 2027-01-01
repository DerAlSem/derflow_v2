---
id: DF-91
title: 'dispatch-nudge: неудачный dispatch снимает блок правки'
status: Done
assignee:
  - '@glm'
created_date: '2027-01-01T10:14:54Z'
updated_date: '2027-01-01T11:19:06Z'
field_updated_at:
  status: '2027-01-01T11:19:06.546Z'
  assignee: '2027-01-01T10:41:38.681Z'
  content: '2027-01-01T11:19:01.395Z'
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
  - at: '2027-01-01T11:19:01Z'
    checked: {ac: [1, 2, 3, 4]}
  - at: '2027-01-01T11:19:06Z'
    from: In Progress
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Маркер ставится по команде dispatch, а не по факту запуска GLM: два повтора AC #4 DF-89 — запуск отказал, сессия писала код сама. Ждёт решения владельца: (а) блок снимает только настоящий запуск, сессия останавливается и спрашивает; (б) пятая строка «сам: dispatch не работает».
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Отказавший или не стартовавший dispatch не снимает блок правки
- [x] #2 Блок снимает событие launch этой сессии в журнале харнесса
- [x] #3 При отказе dispatch причина хука и канон велят остановиться и спросить владельца вопросом с вариантами и рекомендацией
- [x] #4 Блок снимает и ответ владельца с «сам: разрешаю» (из вопроса или сообщения); тот же текст от модели или из tool_result не снимает
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
01.01.2027, решение владельца: вариант (а) — блок снимает только настоящий запуск GLM; при отказе dispatch сессия останавливается и спрашивает. Передано в новую сессию: .claude/handoff/df91-failed-dispatch.md.

01.01.2027: решение владельца — снятие по своей строке, спрашивать обычным вопросом с вариантами и рекомендацией. Правка derharness (by из CLAUDE_CODE_SESSION_ID) одобрена.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Ждёт тебя: ничего. НЕ проверено: «сам: разрешаю», набранное посреди идущего хода (пишется в транскрипт как queued_command, хук его не видит). Сделано: dispatch сам по себе блок не снимает — только launch своей сессии (derharness DH-49), ответ владельца или строка «сам: …» (вместе с DF-92); стенд зелёный, укус rc=1; живой claude -p: отказ dispatch → сессия спросила, после «сам: разрешаю» файл записан. Найдено: замок, взятый штабом по docflow, заставляет dispatch отказать; четыре причины «сам: …» модель по-прежнему заявляет сама.
<!-- SECTION:FINAL_SUMMARY:END -->
