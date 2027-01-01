# Quickstart: 驗證改名與遷移

介面見 [contracts/cli.md](./contracts/cli.md)，狀態見 [data-model.md](./data-model.md)。

## 自動測試

需要 `git`、`uv`；整合測試需要網路。

```text
uv run --with pytest pytest
uv run --with pytest pytest tests/unit/test_deploy.py tests/e2e
```

預期全部通過。`test_setup_sh.py` 只在 Linux、`test_setup_ps1.py` 只在 Windows 執行，由 CI 涵蓋兩者。

## 檢查 repo 內容

| 檢查 | 指令 | 預期 |
|---|---|---|
| Claude 的內容不變（SC-004） | `git diff -M --name-status main -- home claude` | 每一行都是 `R100` |
| 既有 spec 不變（SC-005） | `git diff --name-only main -- specs/001-deploy-tool specs/002-global-claude-md specs/003-sdd-init specs/004-sdd-update specs/005-sdd-grill specs/006-sdd-export specs/007-sdd-rebuild specs/008-sdd-drive specs/009-sdd-drive-parallel-tasks specs/012-rebuild-from-specs specs/013-sdd-init-git specs/014-tech-placement specs/015-document-checks` | 沒有輸出 |
| 舊名稱只留在遷移相關的地方（FR-001） | `git grep -n claude-settings -- README.md tools claude agy orca` | 只有 README 的遷移說明，以及 `tools/` 內偵測舊安裝的程式 |

## 在暫存家目錄試跑

情境（自動測試也涵蓋；要人工確認時，把 `HOME`（Windows 為 `USERPROFILE`）設為空的暫存資料夾，
以 `AGENT_SETTINGS_REPO` 指向已 commit 的本機 repo，再執行 `tools/setup.sh` 或 `tools/setup.ps1`）：

1. **新安裝**：安裝成功，只有 `~/.agent-settings` 與 `~/.claude/.agent-settings`，沒有舊名稱的資料夾。
2. **遷移**：先放一份自己的 `CLAUDE.md`，以 `--replace` 安裝，再把上述兩個資料夾改回舊名稱，然後執行更新。
   預期結束碼 0、兩行 `migrated`、沒有 `conflict`；再執行一次顯示 `Already up to date.`；執行 `remove` 後自己的 `CLAUDE.md` 還原。
3. **手動改過檔案**：同 2 的舊名稱狀態，改動一個已安裝的檔案後更新。預期結束碼 2、兩個資料夾仍是舊名稱、檔案沒有異動。
4. **新舊並存**：同時建立新舊兩個安裝紀錄資料夾後更新。預期結束碼 2，加上 `--replace` 也一樣，沒有任何異動。
5. **中斷後繼續**：只把安裝紀錄改回舊名稱、clone 保持新名稱後更新。預期只有一行 `migrated`，更新成功。

## 合併後（維護者操作）

1. PR 合併後立即在 GitHub 把 repo 改名為 `agent-settings`；兩者之間不要在任何機器更新（原因見 [research.md](./research.md) R7）。
2. 在每台舊機器執行一次 README 的新指令。終端機不要停在 `~/.claude-settings` 內。
3. 確認輸出有兩行 `migrated`，且沒有 `conflict`。
