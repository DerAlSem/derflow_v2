---
id: DF-72
title: >-
  Хук: первая правка исходников в сессии без dispatch напоминает отдать
  реализацию и разведку GLM
status: Done
assignee:
  - '@glm'
created_date: '2026-12-10T05:40:03Z'
updated_date: '2026-12-10T06:01:30Z'
labels: []
dependencies: []
priority: high
ordinal: 75000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Разбор транскриптов с 09.12.2026 (квота Sonnet): около 65% расхода ушло на 15 сессий, где штаб писал код сам и dispatch не звал. Почти все начинались с «прочитай хендофф… Продолжай», строки выбора полосы и исполнителя в них, как правило, нет: правило derflow есть, но в продолженной сессии не срабатывает. Владелец 10.12.2026 принял: хук на первой правке исходников напоминает, что B/C и разведка идут GLM, либо сессия называет причину, почему делает сама. Правки здесь делаются в основном через bash (heredoc, write_text, sed -i): за окно 193 таких против 27 Edit/Write, поэтому хук только на Edit/Write их не увидит. Соседний PreToolUse-хук на том же matcher — core/hooks/consult-receipt.py.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Первая правка файла исходников (Edit, Write и запись через Bash) в сессии без запуска dispatch даёт напоминание; повторные правки молчат
- [x] #2 Напоминание не блокирует работу и молчит у исполнителя, вне репозитория, при «исполнитель: нет» в проекте и при отсутствии dispatch
- [x] #3 Правка доков, хендоффов, памяти и scratchpad напоминания не вызывает
- [x] #4 Напоминание называет оба пути: реализацию и разведку «только чтение» через dispatch
- [x] #5 Хук раскладывается install.sh, стенд с укусом зелёный
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. core/hooks/dispatch-nudge.py: PreToolUse Edit|Write|NotebookEdit|Bash, additionalContext без deny; маркер на session_id (запуск dispatch или уже напомнили). Только Claude Code: исполнитель живёт в ZCode, субагент (agent_id) и DERFLOW_HOST=glm молчат.
2. Стенд core/scripts/check-dispatch-nudge.py с укусом; запись в hosts/claude/settings.json.
3. Реализует GLM через dispatch, штаб принимает; живой ~/.claude/settings.json — по слову владельца.
<!-- SECTION:PLAN:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
**Ждёт тебя:** вписать запись хука в живой ~/.claude/settings.json (install.sh его не пишет); пуш.
**Сделано:** хук core/hooks/dispatch-nudge.py + стенд (реализовал GLM, правки ревью — штаб), запись в hosts/claude/settings.json. Проверено стендом с укусом и живой claude -p (haiku): напоминание дошло до модели.
**Найдено:** bl-lock take перед dispatch мешает запуску — dispatch берёт замок сам.
<!-- SECTION:FINAL_SUMMARY:END -->
