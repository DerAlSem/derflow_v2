---
id: DF-92
title: 'dispatch-nudge не видит строку-исключение «сам: …» перед вызовом'
status: In Progress
assignee:
  - '@df/dispatch-nudge-line'
created_date: '2027-01-01T10:49:42Z'
updated_date: '2027-01-01T11:02:57Z'
field_updated_at:
  status: '2027-01-01T10:50:09.713Z'
  assignee: '2027-01-01T10:50:09.713Z'
  content: '2027-01-01T11:02:57.651Z'
labels: []
dependencies: []
ordinal: 95000
workflow_history:
  - at: '2027-01-01T10:49:45Z'
    status: To Do
  - at: '2027-01-01T10:50:09Z'
    from: To Do
    status: In Progress
  - at: '2027-01-01T11:02:55Z'
    checked: {ac: [1]}
  - at: '2027-01-01T11:02:56Z'
    checked: {ac: [2]}
  - at: '2027-01-01T11:02:57Z'
    checked: {ac: [3]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Боевое 01.01.2027 (сессия gmb_v2, DF-71.2): строка «сам: полоса A» стояла в ответе перед вызовом, а core/hooks/dispatch-nudge.py отклонил правку трижды; прошла четвёртая. Транскрипт сессии ~/.claude/projects/-Users-deralsem-dev-gmb-v2--claude-worktrees-df712-openspec/9459a318-df8b-4fc0-b1ed-b4987e45333d.jsonl, отказы около 10:04 UTC: первой реплики со строкой в нём нет вовсе, вторая записана позже отказа. Причина «транскрипт пишется поздно» объясняет не всё — сперва подтвердить замером. Гипотеза решения: принимать строку из самого вызова (комментарий «# сам: полоса A» в команде или правке), tool_input хук видит всегда; DF-89 сознательно не считал tool_use — это решение пересматривается.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Причина отказов подтверждена на транскрипте или воспроизведением
- [x] #2 Заявленное исключение принимается с первого вызова
- [x] #3 Без заявления и без dispatch правка по-прежнему отклоняется
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Причина (01.01.2027): текст между вызовами инструментов Claude Code пишет в транскрипт позже вызова хука, а в сессии DF-92 — только блоками thinking пересказом, без строки «сам:». Первые два отказа в gmb_v2 правильные: строки не было. Решение: хук принимает комментарий «# сам: …» в Bash-команде; путь через текст оставлен.
<!-- SECTION:NOTES:END -->
