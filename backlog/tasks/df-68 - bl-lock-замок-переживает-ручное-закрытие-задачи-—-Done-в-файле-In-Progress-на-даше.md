---
id: DF-68
title: >-
  bl-lock: замок переживает ручное закрытие задачи — Done в файле, In Progress
  на даше
status: Done
assignee:
  - '@main'
created_date: '2026-12-03T19:33:11Z'
updated_date: '2026-12-03T19:35:10Z'
labels: []
dependencies: []
type: bug
ordinal: 67000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
DF-61 закрыли 03.12.2026 через backlog task edit -s Done, а не bl-done.sh: bl-lock.sh release не вызван, замок .git/bl-locks/DF-61 остался. Даш (snapshot.py: id в замках и колонка не inProgress → inProgress) держал её в In Progress, «обновить» не помогало, нашли руками спустя часы. Закрытие через CLI в обход bl-done.sh — обычный путь (слово владельца, штаб), одного правила «закрывай bl-done.sh» мало. Замок обязан обнаруживаться и сниматься без памяти человека.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 bl-lock.sh who печатает замок у задачи в терминальном статусе (Done) отдельной строкой «осиротел» и называет команду снятия
- [x] #2 Есть подкоманда, снимающая только осиротевшие замки (задача Done/архив), живые не трогает; на задаче в To Do/In Progress отказывается
- [x] #3 Подкоманда без осиротевших замков молчит и выходит кодом 0; повторный запуск ничего не ломает
- [x] #4 Стенд test-bl-lock.sh имеет укусы: осиротевший замок виден в who и снимается, живой замок и чужой ящик не тронуты
- [x] #5 Хук SessionStart или check-скрипт сообщает об осиротевшем замке (одна строка), без красного значка
- [x] #6 Правило и сценарий записаны в доку, три копии скрипта (если есть) равны по коду
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. who помечает осиротевшие замки, sweep [ID] снимает (bl-lock.sh). 2. Строка в хуке stale-root.py по status: Done в файле задачи. 3. Укусы: test-bl-lock.sh, check-stale-root.py; RED на старом коде. 4. doc-12.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
03.12.2026. RED на старом коде: test-bl-lock.sh — три красных (who Done, who архив, sweep ID), check-stale-root.py — один (замок у Done). GREEN: test-bl-lock.sh 62 ✅, все тесты зелёные; check-stale-root.py всё зелено; check-hook-emit.py всё зелено. Попутно: who падал арифметикой на замке без since (age) — теперь «?». Копия bl-lock.sh одна (core); stands/red — замороженный стенд, не копия. Статус сироты берётся из CLI (Done или archived), хук читает status в файле задачи.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Ждёт тебя: мерж/пуш не нужен, коммит локальный. Сделано: who помечает осиротевшие замки, bl-lock.sh sweep [ID] снимает их (живые и без задачи не трогает), хук SessionStart называет сирот одной строкой; доки doc-12. Проверено: стенд замка 62 ✅ (красный до правки), проба хука зелёная (красная до правки), регресс хука зелёный. Найдено: who падал на замке без since — исправлено; sweep пока вручную, автоматического снятия нет.
<!-- SECTION:FINAL_SUMMARY:END -->
