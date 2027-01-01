# Research: 專案改名為 agent-settings 並調整結構

**Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

以目前的 `tools/deploy.py`、`tools/setup.sh`、`tools/setup.ps1` 與 001 的設計為依據。沒有引入新的技術，不需要外部研究。

## Plan input 逐項對照

| 項目 | 標籤 | 如何處理 |
|---|---|---|
| 目錄依對象分成 claude/（原 home/）、agy/、orca/ | constraint | **遵守**。`home/` 以 `git mv` 改名為 `claude/`，另建 `agy/` 與 `orca/`（R1、R2）。與 FR-011、FR-012、FR-013 及 constitution 原則 VIII 一致，沒有衝突 |

`plan-input.md` 只有這一項。

## R1. 目錄改名的方式

- **Decision**: 以 `git mv home claude` 搬移整個目錄，不修改其中任何檔案的內容。`deploy.py` 的來源改為 `claude/`。
- **Rationale**: 安裝紀錄以相對於 `~/.claude` 的路徑識別檔案，來源目錄的名稱不在其中，所以搬移不影響歸屬判斷。
  內容不變即滿足 FR-012 與 SC-004，git 也能辨識為搬移而保留歷史（FR-003）。已確認 `home/` 內沒有提到 `home/` 或舊名稱，不需要修改。
- **Alternatives considered**: 在 `home/` 下再分子目錄：與 plan input 不符。

## R2. 還沒有內容的對象

- **Decision**: `agy/` 與 `orca/` 各放一份繁體中文 `README.md`，說明這個目錄的用途與內容尚未提供。`deploy.py` 只讀 `claude/`，不讀另外兩個目錄。
- **Rationale**: git 不記錄空目錄，需要一個檔案；README 同時滿足 User Story 3 的「能直接分辨」。
  只讀 `claude/` 時，另外兩個目錄不論存在與否都不影響安裝（FR-013）。
- **Alternatives considered**: 先做「對象 → 安裝位置」的對應表：agy 與 Orca bot 的安裝方式由 017、021 決定，現在做只能猜測。
  `.gitkeep`：看不出用途。

## R3. 新舊名稱的位置

- **Decision**:

  | 內容 | 舊 | 新 |
  |---|---|---|
  | 安裝紀錄、備份、捨棄的修改 | `~/.claude/.claude-settings/` | `~/.claude/.agent-settings/` |
  | 本機 clone | `~/.claude-settings/` | `~/.agent-settings/` |
  | repo URL | `.../flysangel/claude-settings` | `.../flysangel/agent-settings` |
  | 覆寫 repo URL 的環境變數（測試用） | `CLAUDE_SETTINGS_REPO` | `AGENT_SETTINGS_REPO` |
  | 原子寫入的暫存檔後綴 | `.claude-settings-tmp` | `.agent-settings-tmp` |

  manifest 的格式與 `schema` 都不變。
- **Rationale**: 只換名稱，位置的安排維持 001 的規定。環境變數沒有寫在 README，只有測試使用，不保留舊名。

## R4. 由誰遷移

- **Decision**: 安裝紀錄與 clone 都由 `deploy.py` 遷移。兩支 setup 腳本只負責選擇要更新哪一份 clone：只有舊 clone 時更新它，並執行其中的 `deploy.py`。
- **Rationale**: 是否有衝突只有 `deploy.py` 知道，而有衝突時 MUST NOT 遷移（User Story 1 情境 4），所以遷移必須在衝突檢查之後。
  邏輯只寫一份 Python，兩個平台的行為相同（FR-014）。用維護者先前存下來的舊 setup 腳本也能完成遷移，因為它最後執行的是 clone 內新版的 `deploy.py`。
- **做法的細節**:
  - `deploy.py` 執行時已把來源全部讀進記憶體，之後搬走自己所在的 clone 不影響執行。`repo_commit` 改在搬移之前取得。
  - 是否遷移 clone 只看 `~/.claude-settings/.git` 是否存在，與 `deploy.py` 從哪裡執行無關，因此從開發用的副本執行也會遷移。
  - clone 的位置以 `target` 的上層目錄推得，測試不需要新的參數。
- **Alternatives considered**: setup 腳本先搬 clone 再執行 `deploy.py`：之後才發現衝突時已經搬移，而且要寫兩份。
  直接刪除舊 clone 再重新取得：會刪掉維護者可能放在裡面的修改，違反原則 III。

## R5. 遷移的順序與中斷

- **Decision**: 兩次搬移都用同一檔案系統上的單次目錄改名（`os.rename`），順序是：
  1. 檢查新舊並存（R6）與一般衝突；有任何一項就停止。
  2. 更新舊 clone 的 `origin`（R7），再把 clone 改名。
  3. 刪除舊後綴的暫存檔（R8），再把安裝紀錄目錄改名。
  4. 照既有流程寫入檔案與安裝紀錄。
- **Rationale**: 每次改名都是原子操作，中斷只會停在兩步之間，形成「clone 是新名稱、紀錄是舊名稱」。再次執行時只有紀錄需要遷移，會繼續完成。
  備份隨目錄整個搬移，沒有逐檔複製的中間狀態，不會遺失（FR-008、SC-002）。
  clone 放在前面，因為它較可能失敗：在 Windows 上，終端機停在 clone 內時無法改名。這時安裝紀錄與 `~/.claude` 都還沒有異動，
  以結束碼 1 回報並提示離開該資料夾後再執行。
- **Alternatives considered**: 複製後再刪除：中斷時會同時存在新舊兩份，和 R6 的衝突無法區分。

## R6. 新舊並存

- **Decision**: 同一種內容的舊名稱與新名稱同時存在時，以結束碼 2 停止並列出兩個路徑，更新與移除都一樣，`--replace` 也不能略過。
  不同種類的新舊混合（例如新 clone 加舊紀錄）不算衝突，依 R5 繼續遷移。
  - 「舊的存在」：安裝紀錄是目錄 `~/.claude/.claude-settings/`；clone 是 `~/.claude-settings/` 內有 `.git`。
    其他同名的檔案或資料夾不是本工具建立的，不視為舊安裝，也不更動。
  - 「新的存在」：該路徑有任何東西，包括檔案與空資料夾。
  - setup 腳本在執行任何 git 指令之前檢查兩組路徑；`deploy.py` 也檢查，因為它可以直接執行。
- **Rationale**: spec 的 Edge Cases 要求並存時停止，又要求中斷後能繼續。R5 的中斷不會產生同種類並存，兩項要求因此能同時成立。
  `--replace` 的意義是取代已安裝的檔案；無法判斷哪一份紀錄正確時，自動選擇可能遺失備份。
- **Alternatives considered**: 自動合併兩份安裝紀錄：同一路徑可能各有一份備份，無法判斷哪一份是原檔。

## R7. 舊 clone 的遠端位址

- **Decision**: 遷移 clone 時，`origin` 若正好是舊的預設 URL 就改成新的預設 URL；其他值保持不變。在改名之前執行，讓中斷後再次執行時仍會處理。
- **Rationale**: 不依賴 GitHub 對舊名稱的轉址；舊名稱日後若被另一個 repo 使用，轉址就會失效。維護者自訂的位址不是本工具設定的，不更動。
- **影響**: GitHub 改名之前就完成遷移的機器，下一次更新會取得失敗（結束碼 1，不異動 `~/.claude`），改名後恢復。
  spec 的 Assumptions 已說明新指令在改名後才能使用；quickstart 要求合併後立即改名。

## R8. 舊後綴的暫存檔

- **Decision**: 遷移安裝紀錄之前，刪除紀錄中各檔案與 manifest 旁以 `.claude-settings-tmp` 結尾的暫存檔。
- **Rationale**: 舊版在寫入途中中斷時會留下它。以前再次執行會重用同一個檔名，改後綴之後就不再有人處理，形成無法分辨歸屬的檔案（001 的 Edge Cases）。
  只依紀錄中的路徑尋找，不掃描整個 `~/.claude`。
- **Alternatives considered**: 保留舊後綴：新安裝的過程仍會使用舊名稱。

## R9. 對舊名稱的安裝直接執行移除

- **Decision**: `remove` 直接使用找到的那一份安裝紀錄（新或舊），不遷移，也不搬動 clone。
- **Rationale**: FR-005 只要求更新時遷移；移除之後紀錄就不存在，先搬再刪沒有意義。clone 保留不刪是 001 的行為。
  移除後留下的舊 `discarded/` 會在下一次安裝時隨目錄遷移。

## R10. 回報

- **Decision**: 每搬移一項輸出一行 `migrated  <舊> -> <新>`；沒有其他異動時，摘要是 `Migrated. Files are already up to date.`，
  其他情況維持既有摘要。已完成遷移後再執行，輸出與以前相同（`Already up to date.`）。
- **Rationale**: 沿用 001 每行一筆的格式（FR-010）。路徑以 `~` 表示，兩個平台的輸出相同，也不含使用者名稱。

## R11. 有衝突時 clone 的更新

- **Decision**: 沿用 001：setup 先更新 clone 的內容，`deploy.py` 再檢查衝突。新舊並存則在更新之前就停止。
- **Rationale**: 不取得新版內容就無法判斷檔案是否衝突。「不寫入任何檔案」在 001 指的是 `~/.claude` 的內容，spec 的 Assumptions 說明沒有提到的行為維持 001 的規定。
  發生衝突時 clone 仍留在舊位置，不算遷移。

## R12. 文件與歷史內容

- **Decision**: README 改用新名稱、新指令與新目錄，並加一節說明從舊名稱更新。README 只在這一節出現舊名稱。
  既有的 `specs/001`–`specs/015` 完全不修改；`docs/` 沒有舊名稱，不修改。
- **Rationale**: FR-001、FR-004。新行為與 001 契約的差異記錄在本 spec 的 [contracts/cli.md](./contracts/cli.md)。

## R13. 測試

- **Decision**: 沿用 `uv run --with pytest pytest`。遷移的規則在 `tests/unit/` 以暫存家目錄測試；`tests/e2e/` 以真的 git repo 執行兩支 setup 腳本，
  各自在 CI 的 Linux 與 Windows 執行，不新增 CI 工作。舊安裝的狀態由測試輔助函式建立：先安裝，再把紀錄與 clone 改回舊名稱。
- **Rationale**: 舊新兩版的紀錄格式相同，只差名稱，這樣建立的狀態與真實的舊安裝一致。CI 是淺層 clone，無法取出舊版的 `deploy.py` 來執行。
  Windows 能否搬移執行中的 clone，由 `test_setup_ps1.py` 在 CI 上驗證。
