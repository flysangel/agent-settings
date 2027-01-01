# Quickstart: 驗證 bot 的內容與部署

介面見 [contracts/cli.md](./contracts/cli.md)，內容規定見 [contracts/bot-content.md](./contracts/bot-content.md)，
狀態見 [data-model.md](./data-model.md)。

## 自動測試

需要 `git`、`uv`；整合測試需要網路。不需要安裝 Orca，也不會接觸真正的 `~/.orca`。

```text
uv run --with pytest pytest
uv run --with pytest pytest tests/unit/test_deploy_orca.py tests/unit/test_orca_bot.py tests/unit/test_repo_layout.py tests/e2e
```

預期全部通過，並在 CI 的 Linux 與 Windows 都通過。自動測試涵蓋：

| 情境 | 預期 | 需求 |
|---|---|---|
| bot 已有規則，直接安裝 | 結束碼 2、列出差異、三個部分都沒有寫入 | FR-006 |
| 同上，加上 `--replace` | 原檔備份，內容與專案逐位元組相同 | FR-001、FR-007 |
| 修改專案的規則後更新 | bot 得到新的規則 | US1 |
| bot 修改或刪除已部署的規則或 skill 後更新 | 結束碼 2、沒有寫入；刪除的列為 `deleted since install` | FR-006 |
| 把 bot 的修改收回專案後更新 | 成功，修改保留 | FR-007 |
| 只有 bot 部分有衝突；或只有其他部分有衝突 | 三個部分都不寫入 | FR-006 |
| 記憶、`state.json`、bot 自己的 skill、Orca 的檔案 | 安裝、更新、`--replace`、移除後都逐位元組相同 | FR-004 |
| 沒有 `~/.orca`；有 Orca 但沒有 bot | 各自的 `skipped` 說明，結束碼 0，沒有建立任何資料夾；之後有 bot 再更新就補上 | FR-009、FR-010 |
| 兩個同名的 bot | 結束碼 2，加上 `--replace` 也一樣 | Edge Cases |
| `bot.json` 損壞 | 視為不符合，不失敗 | FR-009 |
| 重複執行、中斷後再執行 | 結果相同 | FR-008 |
| 移除（包含 bot 改名後） | 只刪除本專案的檔案並還原備份 | FR-008 |
| 重建 bot 後執行一次 `--replace` | 恢復全部規則與 skill | SC-003 |
| 差異含疑似機密、非 UTF-8 內容，或主控台編碼不支援中文 | 隱藏該行；不失敗 | 原則 V、FR-011 |
| 入庫內容 | 沒有機密、信箱、機器路徑、對話 ID；沒有 `Never` 段落；skill 為英文並有 README | FR-003、FR-005 |
| `check.py` | 兩個專案的狀態互不影響；執行中不喚醒；卡住只喚醒一次 | contracts |

「特定專案的名稱」無法以固定樣式判斷，由實作者逐檔確認，並在審查 PR 時再看一次。

## 以真的 Orca 驗收（維護者操作）

前置：Orca 中有「Project Supervisor」，且 bot 目前沒有在推進工作。Linux 與 Windows 各做一次。

1. 記下 `MEMORY.md`、`memory/` 與 `skills/sdd-watch/state.json` 的 hash，執行 README 的安裝指令。
   預期結束碼 2，並列出 `SOUL.md` 與 `sdd-watch` 的差異。
2. 看過差異，把要保留的內容收回專案，再以 `--replace` 執行。預期原檔在 bot 資料夾的 `.agent-settings/backups/`；
   第 1 步的 hash 沒有改變。
3. 開新的 bot 對話，詢問它的紅線與合併門檻。預期依專案的規則回答，沒有「未經允許不得變更」。
4. 請 bot 調整一條規則，再執行更新。預期停止並顯示該條差異（US2）。
5. 確認既有的 automation 仍能執行 `skills/sdd-watch/scripts/check.py`。
