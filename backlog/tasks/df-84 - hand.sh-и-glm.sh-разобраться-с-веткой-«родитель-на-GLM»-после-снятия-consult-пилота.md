---
id: DF-84
title: >-
  hand.sh и glm.sh: разобраться с веткой «родитель на GLM» после снятия
  consult-пилота
status: To Do
assignee: []
created_date: '2026-12-19T19:22:48Z'
labels: []
dependencies: []
ordinal: 87000
workflow_history:
  - at: '2026-12-19T19:22:51Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Решение владельца 19.12.2026: glm.sh как отдельная сессия не нужна (работа идёт через dispatch). hand.sh:395-405 запускает glm.sh, если родитель на GLM — выяснить, живая ли ветка; убрать её и glm.sh (с комментариями про consult.sh), либо оставить с обоснованием. Стенд hand-bite.sh.
<!-- SECTION:DESCRIPTION:END -->
