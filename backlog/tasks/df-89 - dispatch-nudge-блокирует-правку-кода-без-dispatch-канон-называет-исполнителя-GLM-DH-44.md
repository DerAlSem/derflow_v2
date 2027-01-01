---
id: DF-89
title: >-
  dispatch-nudge блокирует правку кода без dispatch; канон называет исполнителя
  GLM (DH-44)
status: Done
assignee:
  - '@main'
created_date: '2027-01-01T09:30:06Z'
updated_date: '2027-01-01T10:14:58Z'
field_updated_at:
  status: '2027-01-01T10:14:58.904Z'
  assignee: '2027-01-01T10:14:54.585Z'
  content: '2027-01-01T10:14:58.544Z'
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
  - at: '2027-01-01T10:03:25Z'
    checked: {ac: [1, 2, 3]}
  - at: '2027-01-01T10:14:50Z'
    from: In Progress
    status: To Do
  - at: '2027-01-01T10:14:54Z'
    from: To Do
    status: In Progress
  - at: '2027-01-01T10:14:57Z'
    checked: {ac: [4]}
  - at: '2027-01-01T10:14:58Z'
    from: In Progress
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Задача и разбор — DH-44 в derharness. Решение владельца 01.01.2027: хук блокирует (не напоминает), «понимание уже в контексте» для полосы C не принимается; отменяет «Не deny никогда» из DF-72.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Правка исходника в сессии без запуска dispatch и без видимой строки «сам: полоса A / Dx / F / исполнитель: нет» отклоняется хуком — каждый раз, а не разово
- [x] #2 Прежние случаи молчания (backlog, handoff, scratchpad, вне git, субагент, нет dispatch в PATH, «исполнитель: нет») не блокируются
- [x] #3 docflow и derflow называют исполнителем полосы C GLM через dispatch; сказано, что делать при грязном каталоге
- [x] #4 Повтор на тестовом репо: задача плана полосы C уходит к GLM, сессия сама код не пишет
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
01.01.2027 ~13:20 МСК. Хук и канон влиты и запушены (85cb41c), действуют во всех сессиях. AC #1-3: стенд зелёный, живой claude -p: без строки отказ, со строкой в том же ответе правка проходит.
AC #4 НЕ пройден (два повтора, оба раза код писала сама сессия): 1) репо без Backlog.md — dispatch отказал на замке; 2) репо с Backlog.md — сессия довела до dispatch, GLM не стартовал: derharness scripts/zlean.sh:56 зовёт node@24, а он пропал из Homebrew ~12:54.
Дыра: команда dispatch ставит маркер и при отказе запуска, блок снимается. Ждёт решения владельца: что делать сессии, когда dispatch не работает.

Дока не менялась: doc-17 обновлена и влита ранее (85cb41c)
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Ждёт тебя: решение по неудачному dispatch (отдельная запись в Backlog). Сделано: хук отклоняет правку кода без dispatch и без строки «сам: …», docflow/derflow называют исполнителем GLM; AC #4 — живой claude -p: задача полосы C ушла к GLM, код 0. Найдено: строка того же ответа доезжает в транскрипт позже вызова хука — добавлено ожидание.
<!-- SECTION:FINAL_SUMMARY:END -->
