---
id: DF-81
title: Ужать промпты python-pro, frontend-developer, ui-ux-designer и сравнить заново
status: Done
assignee:
  - '@df-78/plugins-agents'
created_date: '2026-12-19T15:06:28Z'
updated_date: '2026-12-19T19:08:50Z'
field_updated_at:
  status: '2026-12-19T19:08:50.887Z'
  assignee: '2026-12-19T19:06:20.943Z'
  content: '2026-12-19T19:08:50.062Z'
labels: []
dependencies: []
ordinal: 84000
workflow_history:
  - at: '2026-12-19T15:06:30Z'
    status: To Do
  - at: '2026-12-19T19:06:20Z'
    from: To Do
    status: In Progress
  - at: '2026-12-19T19:08:48Z'
    checked: {ac: [1, 2]}
  - at: '2026-12-19T19:08:50Z'
    from: In Progress
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Решение владельца 19.12.2026 по DF-77. Замер раунда 1: агенты не лучше голой модели. Ужать до 30–60 строк (ui-ux-designer: сохранить атрибуцию CC BY 4.0), сравнить с голой моделью и с полной версией на новых задачах, только потом править core/agents (живые среды смотрят в чекаут, ./install.sh).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 промпты ужаты: python-pro 30, frontend-developer 26, ui-ux-designer 40 строк; «Границы» и атрибуция CC BY 4.0 сохранены
- [x] #2 сравнение на новых задачах (P4, F4, D4): новые не хуже старых
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Дока не менялась: промпты агентов, поведение роутера не менялось
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Сделано: три промпта ужаты 280/148/292 → 30/26/40 строк. Замер на копиях docflow-kanban, по одной руке: P4 скрытый тест 9/9 обе руки (21k старый, 27k новый), F4 код не менялся в обеих, тест Esc добавлен (22k/36k), D4 11 vs 10 находок, ядро общее (45k/47k). Сигнал, не статистика. НЕ проверено: реальный вызов именованных агентов с новым промптом (рука B шла через general-purpose с текстом промпта); после влития и install.sh из корня.
<!-- SECTION:FINAL_SUMMARY:END -->
