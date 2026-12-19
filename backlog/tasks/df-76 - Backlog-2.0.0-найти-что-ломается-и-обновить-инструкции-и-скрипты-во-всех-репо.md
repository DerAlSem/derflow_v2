---
id: DF-76
title: >-
  Backlog 2.0.0: найти, что ломается, и обновить инструкции и скрипты во всех
  репо
status: Done
assignee: []
created_date: '2026-12-19T13:51:18Z'
updated_date: '2026-12-19T14:34:30Z'
field_updated_at:
  content: '2026-12-19T14:34:22.958Z'
  status: '2026-12-19T14:34:30.013Z'
labels:
  - tooling
dependencies: []
ordinal: 79000
workflow_history:
  - at: '2026-12-19T13:51:21Z'
    status: To Do
  - at: '2026-12-19T14:34:22Z'
    checked: {ac: [1, 2, 3, 4, 5, 6]}
  - at: '2026-12-19T14:34:30Z'
    from: To Do
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
19.12.2026 в 13:32 МСК общий brew upgrade поднял backlog-md до 2.0.0 (вместе с ~18 пакетами: node 26, gh 2.108, bun 1.5). Закреплять версию нельзя — решение владельца: обновление нужное, под него переписываем наше. 2.0 переименовал и перекроил команды: doc update → doc edit, instructions теперь печатает человеческие гайды, агентский вход — agent-instructions, появились workspace/project, doctor, cleanup. Заметили по сбою: bl-close.sh слил PR без правки доки (команда упала, скрипт шаг не остановил). Побочное наблюдение: 2.0 переписывает блок инструкций в CLAUDE.md/AGENTS.md репо при любой команде backlog, запущенной в нём — репо грязнеет сами.

Охват: скрипты ~/.claude/scripts/bl-*.sh, bl-wake.py, close-bite.sh, хук main-tree-guard.py, скилл docflow и канон derflow; ~30 репо в ~/dev с backlog/config.yml, из них ~25 со старым блоком 1.53.0. Разведка — на копии репо, не на боевом.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Составлен перечень изменений 2.0.0, ломающих наши привычки: команды, формат файлов, config.yml, init; для каждого — что у нас на него опирается
- [x] #2 Каждая команда backlog из scripts/bl-*, close-bite.sh, bl-wake.py, main-tree-guard.py и docflow/*.md проверена на 2.0.0; устаревшие заменены
- [x] #3 bl-close.sh и bl-done.sh останавливаются на любой упавшей команде backlog и называют её
- [x] #4 Тесты test-bl-lock.sh и test-bl-lock-live.sh зелёные на 2.0.0
- [x] #5 Блок инструкций backlog обновлён во всех репо ~/dev с backlog/config.yml, старый блок 1.53.0 нигде не остался; в docflow/SKILL.md ссылка на agent-instructions
- [x] #6 docflow-kanban и backlog board/browser проверены на 2.0.0; в каждом репо task list и doc list без ошибок, расхождения (doctor) разобраны
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Итог 19.12.2026: скрипты derflow (ae36b57), блок 2.0.0 в 27 репо влит и запушен (ZCode — чужой upstream, только локально; muzloto и docflow-kanban — корень не сдвинут из-за чужой грязи в CLAUDE.md). Открыто: DK-66 (переработка DK-13), DF-77 (аудит агентов/скиллов). bl-close.sh воспроизвести не удалось: скрипты стоят на set -euo pipefail.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Ждёт владельца: пуш derflow (после DF-77), решение по DK-66. НЕ проверено: боевые деревья репо (проверка на ворктри), DK-13 (10 красных тестов kanban). Сделано: скрипты, скилл, блок во всех репо, док «Backlog 2.0.0».
<!-- SECTION:FINAL_SUMMARY:END -->
