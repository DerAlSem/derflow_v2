---
id: DF-89
title: >-
  dispatch-nudge блокирует правку кода без dispatch; канон называет исполнителя
  GLM (DH-44)
status: In Progress
assignee:
  - '@glm'
created_date: '2027-01-01T09:30:06Z'
updated_date: '2027-01-01T09:30:57Z'
field_updated_at:
  status: '2027-01-01T09:30:57.721Z'
  assignee: '2027-01-01T09:30:57.721Z'
labels: []
dependencies: []
priority: high
ordinal: 92000
workflow_history:
  - at: '2027-01-01T09:30:09Z'
    status: To Do
  - at: '2027-01-01T09:30:31Z'
    from: To Do
    status: In Progress
  - at: '2027-01-01T09:30:53Z'
    from: In Progress
    status: To Do
  - at: '2027-01-01T09:30:57Z'
    from: To Do
    status: In Progress
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Задача и разбор — DH-44 в derharness. Решение владельца 01.01.2027: хук блокирует (не напоминает), «понимание уже в контексте» для полосы C не принимается; отменяет «Не deny никогда» из DF-72.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Правка исходника в сессии без запуска dispatch и без видимой строки «сам: полоса A / Dx / F / исполнитель: нет» отклоняется хуком — каждый раз, а не разово
- [ ] #2 Прежние случаи молчания (backlog, handoff, scratchpad, вне git, субагент, нет dispatch в PATH, «исполнитель: нет») не блокируются
- [ ] #3 docflow и derflow называют исполнителем полосы C GLM через dispatch; сказано, что делать при грязном каталоге
- [ ] #4 Повтор на тестовом репо: задача плана полосы C уходит к GLM, сессия сама код не пишет
<!-- AC:END -->
