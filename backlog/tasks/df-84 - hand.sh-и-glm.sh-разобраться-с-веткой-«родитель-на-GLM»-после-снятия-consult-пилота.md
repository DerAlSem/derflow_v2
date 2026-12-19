---
id: DF-84
title: >-
  hand.sh и glm.sh: разобраться с веткой «родитель на GLM» после снятия
  consult-пилота
status: Done
assignee: []
created_date: '2026-12-19T19:22:48Z'
updated_date: '2026-12-19T19:27:48Z'
field_updated_at:
  content: '2026-12-19T19:27:47.225Z'
  status: '2026-12-19T19:27:48.649Z'
labels: []
dependencies: []
ordinal: 87000
workflow_history:
  - at: '2026-12-19T19:22:51Z'
    status: To Do
  - at: '2026-12-19T19:27:42Z'
    checked: {ac: [1, 2, 3]}
  - at: '2026-12-19T19:27:48Z'
    from: To Do
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Решение владельца 19.12.2026: glm.sh как отдельная сессия не нужна (работа идёт через dispatch). hand.sh:395-405 запускает glm.sh, если родитель на GLM — выяснить, живая ли ветка; убрать её и glm.sh (с комментариями про consult.sh), либо оставить с обоснованием. Стенд hand-bite.sh.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 glm.sh удалён, ветка DERFLOW_HOST=glm снята из hand.sh, hand-bite.sh зелёный (32/0)
- [x] #2 DERFLOW_HOST=glm снят из dispatch-nudge.py и его стенда, стенд зелёный
- [x] #3 сухой прогон hand.sh -n с DERFLOW_HOST=glm запускает обычный claude
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Дока не менялась: доки правились в DF-85
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
glm.sh и ветка в hand.sh сняты, метка DERFLOW_HOST=glm убрана и из dispatch-nudge; hand-bite 32/0, dispatch-nudge стенд зелёный, hand.sh -n живой
<!-- SECTION:FINAL_SUMMARY:END -->
