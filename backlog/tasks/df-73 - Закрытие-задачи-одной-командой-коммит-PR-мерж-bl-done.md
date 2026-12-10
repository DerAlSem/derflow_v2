---
id: DF-73
title: 'Закрытие задачи одной командой: коммит, PR, мерж, bl-done'
status: In Progress
assignee:
  - '@glm'
created_date: '2026-12-10T05:40:06Z'
updated_date: '2026-12-10T07:50:17Z'
labels: []
dependencies: []
priority: medium
ordinal: 76000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Разбор транскриптов с 09.12.2026: git и PR — около 11% квоты Sonnet, бэклог и отложка — ещё 6%. Это механика по одному вызову инструмента за ход при контексте 100–200k. Владелец 10.12.2026 принял: не отдавать GLM, а свернуть в скрипт. Порядок влития у проектов разный (derflow — ручной fast-forward без land.sh, DF-62; где-то PR), поэтому сначала снять по транскриптам реальную цепочку вызовов по проектам. Прод-раскатка в скрипт не входит.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Снята фактическая цепочка закрытия по проектам и число ходов на неё
- [x] #2 Одна команда проходит цепочку и останавливается на первом отказе, называя сделанное и оставшееся
- [x] #3 Повторный запуск после отказа не дублирует коммит и PR
- [x] #4 Отказы bl-done (AC, DoD, пустой final-summary) не обходятся
- [x] #5 docflow зовёт скрипт вместо ручной цепочки
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
core/scripts/bl-close.sh <ID> -m <msg> [--no-doc why] [--ff|--pr] [--push] -- <пути>: bl-done → commit только названных путей и файла задачи → land.sh (если есть) | --pr | --ff. Нового конфига нет: land.sh определяется по файлу, остальное — флагом по CLAUDE.md проекта. Ворктри и прод не трогает.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
AC#1, разведка GLM 10.12 (транскрипты с 01.12): 190 закрытий, 9 проектов; медиана ходов цепочки 2-3 (sms-gate 5, ZCode 5), 42-97k взвешенных токенов. gmb_v2: be→bl-done→add→commit→land.sh из ворктри; mprz: …→push→gh pr create→merge --merge; derharness/docflow-kanban: …→commit из корня; derflow: →ff в корне. Полный отчёт: stands/df73/reports/DF-73.md (вне git).

10.12 МСК: реализация в ветке df73-close (b51c78b, 8ee66e8), close-bite 76/0 прогнан штабом. Осталось: /code-review диффа; дока capability; --final-summary; bl-done; ff в main из корня; после влития ./install.sh из корня (--check из ворктри показывает дрейф — ожидаемо по путям; отдельно 'kimi-work: skills/docflow отстал'). Push — по слову владельца.
<!-- SECTION:NOTES:END -->
