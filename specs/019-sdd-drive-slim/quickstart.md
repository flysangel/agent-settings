# Quickstart: 驗證 sdd-drive 瘦身

介面見 [contracts/cli.md](./contracts/cli.md)，流程見 [contracts/skill.md](./contracts/skill.md)，資料見 [data-model.md](./data-model.md)。

## 前置需求

`uv`、`git`。自動測試不需要 Claude、agy 或 Orca，也不會啟動任何模型。

## 1. 自動測試（兩個平台的 CI 都執行）

```bash
uv run --with pytest pytest
```

可以把不相依的部分同時執行來縮短時間，例如 `pytest tests/unit/test_sdd_drive.py` 與 `pytest tests/unit/test_sdd_drive_plan_input.py`。

預期全部通過。執行者由測試直接改動暫存專案的檔案來模擬，涵蓋：

| 範圍 | 對應 |
|---|---|
| 各步驟的下一步、沒通過驗收時重做同一步驟 | US1-1、FR-004、FR-012 |
| `start` 的分支、紀錄、工作說明與每一種拒絕 | US1-2、FR-005、FR-006 |
| 每一種謊報與違規，分別以 `--agent claude` 與 `agy` 執行並得到相同結果 | US1-3 至 US1-5、FR-003、FR-008 至 FR-010、SC-001、SC-002 |
| 未結束時的拒絕、錯誤的 `--id`、放棄、留下的變更 | US3、FR-013 至 FR-015、SC-003、SC-005 |
| 兩個 `start` 同時執行，只有一個成功 | SC-003 |
| 一次做完兩份 spec 的指令順序、中途重新開始不重做 | US2、SC-004 |
| 舊版紀錄的每種結果、本 repo 形式的基準、舊版檔案的清理 | spec Assumptions |
| 原始碼沒有啟動 `claude` 或 `agy`，移除的指令為 `usage` | FR-002、FR-020 |
| 工作說明的平行規則（最多 5 個、不能分派時依序） | FR-018、FR-019 |

## 2. 手動：以 CLI 走過一個步驟

在暫存的 git 專案導入 Spec Kit、建立一份 spec 並 commit 後（`DRIVE` 是 `sdd_drive.py` 的路徑）：

```bash
uv run "$DRIVE" status
uv run "$DRIVE" start --spec 001-demo --phase plan --agent claude --model sonnet --reason "Small demo."
uv run "$DRIVE" start --spec 001-demo --phase plan --agent agy --model sonnet --reason "Second."
uv run "$DRIVE" finish --id 1 --status completed --summary "Done."
```

預期：第一次 `start` 成功並切換到 `001-demo` 分支；第二次為 `step-open`，顯示第一次的 agent 與開始時間；
什麼都沒做就 `finish`，結果是 `verify-failed`，`problems` 含 `plan-missing`；之後 `status` 的下一步仍是 plan。

## 3. 手動：`/sdd-drive`（需要 Claude）

1. 部署後，在沒有 Orca 的環境、有兩份小型 spec 的專案輸入一次 `/sdd-drive`。預期依編號做完兩份，不需再次輸入，全程只有 Claude（US2）。
2. implement 執行中關閉終端機，再輸入 `/sdd-drive`。預期顯示未結束的步驟並詢問；選擇放棄後從 implement 接續，已勾選的任務不重做，失敗次數不變，變更仍在（US3）。
3. 準備一份有 6 個 `[P]` 任務、其中 2 個改同一檔案的 spec。預期同時執行的 subagent 不超過 5 個，那 2 個沒有同時執行（US4）。

## 4. 手動：agy 作為執行者（需要 agy 與已導入 agy 的專案）

以第 2 節的方式 `start --agent agy`，把輸出的 `prompt` 交給 agy 的 subagent，結束後以它的 `SDD-REPORT` 執行 `finish`。
預期判定規則與輸出格式和 Claude 相同（FR-003）。

第 3、4 節需要維護者，實作時列在 tasks.md 的 Notes，不作為任務。
