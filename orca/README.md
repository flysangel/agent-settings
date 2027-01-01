# Orca

這個目錄存放 Orca bot「Project Supervisor」的設定。

`orca/project-supervisor/` 的檔案會以相同的相對路徑部署到 `~/.orca/bots/<資料夾>/`；該資料夾是 `bot.json` 的 `name` 完全等於 `Project Supervisor` 的 bot，資料夾名稱由 Orca 決定。本 README 不部署。

安裝、更新與移除的指令見 [根目錄 README](../README.md)，同一行指令也處理 bot。

## 部署的檔案

| 檔案 | 內容 |
|---|---|
| `SOUL.md` | bot 的規則 |
| `skills/sdd-watch/SKILL.md` | 監看專案的 skill |
| `skills/sdd-watch/README.md` | 該 skill 的中文說明 |
| `skills/sdd-watch/scripts/check.py` | 判斷是否需要喚醒 bot 的腳本 |

## 不會更動的檔案

部署與移除都不會更動：

- bot 的記憶與狀態：`MEMORY.md`、`memory/`、`state.json`。
- bot 自己新增的 skill 與檔案。
- Orca 的檔案：`AGENTS.md`、`CLAUDE.md`、`bot.json`。

不要把這些檔案放進 `orca/project-supervisor/`；來源含記憶、狀態或 Orca 的檔案時，安裝會停止。

## 略過與停止

沒有 Orca，或沒有這個名稱的 bot 時，安裝與更新會略過 bot 部分並說明原因（`skipped   orca`），其餘照常。這個工具不會建立 bot；請先在 Orca 建立，再執行一次安裝指令。

同名的 bot 超過一個時，安裝與更新會停止，`--replace` 也一樣；只保留一個再執行。

## bot 修改或刪除了規則

安裝與更新會停止，Claude、agy 與 bot 三部分都不寫入，並列出衝突的檔案。有內容差異時，`-` 是本專案的版本，`+` 是 bot 的版本；被刪除的檔案標為 `deleted since install`，不附差異。

第一次部署也會停止，因為 bot 已有自己的 `SOUL.md`。

看過差異後擇一處理：

- 保留 bot 的修改：把 `+` 的內容收回 `orca/project-supervisor/`（bot 刪掉的行也在本專案刪掉），合併後再更新。檔案仍有差異時會再停止。
- 採用本專案的版本：加上 `--replace`，傳法見根目錄 README 的「遇到既有檔案」。

`--replace` 取代的內容存放在 bot 資料夾內：

| 被取代的內容 | 存放位置 |
|---|---|
| 不是這個工具安裝的原檔 | `.agent-settings/backups/` |
| 部署後的修改 | `.agent-settings/discarded/<時間>/` |

## 重建 bot 之後

以相同名稱重建 bot 後，執行一次帶 `--replace` 的安裝指令，即可恢復全部規則與 skill。記憶不在本 repo，不會恢復。
