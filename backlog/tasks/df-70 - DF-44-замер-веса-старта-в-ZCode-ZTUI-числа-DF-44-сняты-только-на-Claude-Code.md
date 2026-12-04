---
id: DF-70
title: >-
  DF-44: замер веса старта в ZCode/ZTUI (числа DF-44 сняты только на Claude
  Code)
status: Done
assignee:
  - '@main'
created_date: '2026-12-04T04:37:04Z'
updated_date: '2026-12-04T09:43:03Z'
labels: []
dependencies:
  - DF-44
ordinal: 70000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Владелец 04.12.2026 велел завести. Разбор DF-44 (хуки 5%, prompt_snapshot 21.3%, skill_listing 6.1%, instructions 7.8%) сделан только на Claude Code. Снять ту же раскладку для ZCode/ZTUI: что грузится на старте, вес по частям, какие рычаги Claude Code там неприменимы (Artifact, SendFeedback).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Вес первого запроса ZCode разложен по частям тем же инструментом или названо, чем замерять
- [x] #2 Рычаги из DF-44 сверены: применимы в ZCode или нет, с причиной
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
04.12.2026: источник замера ZCode — ~/.zcode/cli/rollout/model-io-<сессия>.jsonl (request.body: system, tools; request.messages). Три сессии на диске. Первый запрос GLM-5.4: system 8.3 КБ, tools 20 КБ (11 инструментов), системные блоки 8 КБ, инструкции 24.5 КБ (глобальный AGENTS.md + индекс памяти проекта 13.5 КБ), gitStatus 3.3 КБ, окружение 16.8 КБ (листинг скиллов 11.1 КБ / 30, агенты 3.4 КБ). ZCode не уважает disable-model-invocation (ru-check и make-interfaces в листинге), Artifact/SendFeedback в ZCode нет. Инструмент: готового скрипта нет — разбор разовый (python по model-io); сохранить как core/scripts не делал. Один образец с реальным листингом (остальные два без env-блока).
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Ждёт тебя: нужен ли постоянный скрипт замера ZCode (model-io разбирался разово).
Сделано: вес первого запроса ZCode разложен по частям; рычаги DF-44 сверены (скрытие скиллов, deny Artifact/SendFeedback в ZCode неприменимы; применимо ужатие описаний и индекса памяти 13.5 КБ). doc-16 дополнен.
Не проверено: один образец (сессия aider), не медиана; скрипта нет.
<!-- SECTION:FINAL_SUMMARY:END -->
