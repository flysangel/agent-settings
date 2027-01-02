# Orca

這個目錄存放 Orca bot「Project Supervisor」的設定。

`orca/project-supervisor/` 的檔案會以相同的相對路徑部署到 `~/.orca/bots/<資料夾>/`；該資料夾是 `bot.json` 的 `name` 完全等於 `Project Supervisor` 的 bot，資料夾名稱由 Orca 決定。本 README 不部署。

安裝與更新的指令見 [根目錄 README](../README.md)，同一行指令也處理 bot。沒有移除指令，手動移除的步驟也在根目錄 README。

## 部署的檔案

| 檔案 | 內容 |
|---|---|
| `SOUL.md` | bot 的規則 |
| `skills/sdd-watch/SKILL.md` | 監看專案的 skill |
| `skills/sdd-watch/README.md` | 該 skill 的中文說明 |
| `skills/sdd-watch/scripts/check.py` | 判斷是否需要喚醒 bot 的腳本 |
| `skills/sdd-watch/scripts/supervise.py` | 監督的規則：紀錄、提問期限、合併門檻、push、PR、合併與回報 |

## 不會更動的檔案

安裝與更新都不會更動：

- bot 的記憶與狀態：`MEMORY.md`、`memory/`、`state.json`、`skills/sdd-watch/records/`（各專案的監督紀錄）。
- bot 自己新增的 skill 與檔案。
- Orca 的檔案：`AGENTS.md`、`CLAUDE.md`、`bot.json`。

不要把這些檔案放進 `orca/project-supervisor/`；`tests/unit/test_repo_layout.py` 會檢查。

## 專用工作目錄

每個受監督的專案，bot 都在一個 clone 裡工作，名稱是 `<資料夾名稱>-bot`，放在專案資料夾旁邊。維護者的專案資料夾只會被讀取。

這個 clone 不屬於部署的內容：安裝與更新都不會碰它。監督結束後會保留；沒有任何監督進行中時，由維護者自行刪除。

## 略過與停止

沒有 Orca，或沒有這個名稱的 bot 時，安裝與更新會略過 bot 部分並說明原因（`skipped   orca`），其餘照常。這個工具不會建立 bot；請先在 Orca 建立，再執行一次安裝指令。

同名的 bot 超過一個時，只有 bot 這一處停止，其餘照常安裝，結束碼是 2；只保留一個再執行。

## 衝突

只有「要安裝的位置已有檔案，而且不是這個工具安裝的」才是衝突。bot 這一處有衝突時會列出這些檔案，不寫入 bot；Claude 與 agy 照常安裝，結束碼是 2。

第一次部署時，bot 已有自己的 `SOUL.md`，就是衝突。把列出的檔案移走或刪除，再執行一次安裝指令。

## bot 修改或刪除了規則

更新不會停止：

- 被修改的規則會被 repo 的版本覆蓋，並列出，標示 `(modified since install)`。
- 被刪除的規則會重新建立。

指令不保留副本，也不顯示差異。要保留 bot 的修改，**更新前**先把內容收回 `orca/project-supervisor/`（bot 刪掉的行也在本專案刪掉），合併後再更新。

## 重建 bot 之後

以相同名稱重建 bot 後，執行一次安裝指令，即可恢復全部規則與 skill。新的 bot 已有自己的 `SOUL.md` 時，依上方的「衝突」處理。記憶不在本 repo，不會恢復。
