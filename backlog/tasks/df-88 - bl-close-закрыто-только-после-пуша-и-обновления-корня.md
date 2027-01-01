---
id: DF-88
title: 'bl-close: закрыто только после пуша и обновления корня'
status: Done
assignee:
  - '@close-means-pushed'
created_date: '2027-01-01T07:52:27Z'
updated_date: '2027-01-01T07:55:36Z'
field_updated_at:
  status: '2027-01-01T07:55:36.557Z'
  assignee: '2027-01-01T07:55:35.530Z'
  content: '2027-01-01T07:55:35.848Z'
labels: []
dependencies: []
ordinal: 91000
workflow_history:
  - at: '2027-01-01T07:52:29Z'
    status: To Do
  - at: '2027-01-01T07:55:35Z'
    from: To Do
    status: In Progress
  - at: '2027-01-01T07:55:35Z'
    checked: {ac: [1, 2, 3, 4]}
  - at: '2027-01-01T07:55:36Z'
    from: In Progress
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Сессии turbo01 отчитались о закрытии, а доска показывала задачи открытыми: коммиты уехали в origin, корень не обновлён. Правило владельца 01.01.2027: не запушено — не закрыто.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 при наличии remote bl-close пушит без флага и не пишет ✅, если пуш не прошёл
- [x] #2 после влития корень догоняет ствол origin; не догнал — отказ с названным остатком
- [x] #3 из ворктри без --ff/--pr/land.sh bl-close отказывает до bl-done
- [x] #4 скилл docflow: «закрыто» говорят только после ✅ bl-close
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Ждёт тебя: ничего. НЕ проверено: --pr с настоящим GitHub (в стенде заглушка gh), репо с land.sh вживую; независимого ревью не было — агент попал не в тот репозиторий, дифф прочитан автором. Сделано: bl-close пушит без флага, догоняет корень, из ворктри без влития отказывает; правило в скилле docflow; стенд 90/0.
<!-- SECTION:FINAL_SUMMARY:END -->
