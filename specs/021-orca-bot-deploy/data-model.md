# Data Model: Orca bot 入庫並部署

未列出的部分維持 [001](../001-deploy-tool/data-model.md)、[016](../016-rename-agent-settings/data-model.md) 與
[017](../017-agy-settings/data-model.md) 的 data-model。

## bot 部分（part）

| 欄位 | 值 |
|---|---|
| 來源 | `orca/project-supervisor/` 全部，排除 `.gitkeep` 與 `__pycache__` |
| 目標資料夾 | `~/.orca/bots/<資料夾>/`，其 `bot.json` 的 `name` 完全等於 `Project Supervisor` |
| 安裝紀錄 | 目標資料夾的 `.agent-settings/`（`manifest.json`、`backups/`、`discarded/`，`schema` 仍為 1） |
| 啟用條件（安裝、更新） | 剛好找到一個目標資料夾 |
| 舊名稱的遷移 | 不適用 |

來源 MUST NOT 含下表中不由專案管理的路徑；`deploy.py` 遇到時以錯誤停止，不寫入任何部分。

## bot 資料夾內的檔案

| 路徑 | 擁有者 | 部署與移除 |
|---|---|---|
| `SOUL.md` | 專案 | 部署；移除時還原備份 |
| `skills/sdd-watch/` 內專案提供的檔案 | 專案 | 同上 |
| `skills/sdd-watch/state.json`、bot 自己新增的其他 skill 與檔案 | bot | 不更動 |
| `MEMORY.md`、`memory/` | bot | 不更動 |
| `AGENTS.md`、`CLAUDE.md`、`bot.json`、`.agents/`、`.claude/` | Orca | 不更動 |
| `.agent-settings/` | 部署工具 | 安裝紀錄與備份 |

## 尋找目標

| `~/.orca` | 符合名稱的 bot | 安裝、更新 |
|---|---|---|
| 不存在 | 無 | 略過：沒有 Orca |
| 存在 | 0 | 略過：需要先建立 |
| 存在 | 1 | 部署 |
| 存在 | 2 以上 | 停止，結束碼 2 |

`bot.json` 不存在、無法解析或沒有 `name` 的資料夾視為不符合。
移除時，每個有安裝紀錄的 `~/.orca/bots/<資料夾>/` 都是要移除的部分，與名稱、數量無關。

## 檔案的分類

沿用 001 的分類。bot 部分多一種：

| 紀錄中有 | 檔案存在 | 紀錄狀態 | 專案仍提供 | 分類 |
|---|---|---|---|---|
| 是 | 否 | `complete` | 是 | `conflict-deleted`：停止；有 `--replace` 時重新建立 |
| 是 | 否 | `applying` | 是 | `create`：接續中斷的執行 |
| 是 | 否 | 任何 | 否 | `backups/` 有原檔時為 `restore`，沒有時為 `forget`；適用所有部分 |

bot 的修改與專案目前的版本相同時不是衝突，分類為 `keep`，紀錄更新為新的 hash；這就是「收回專案後再更新」的結果。

備份的補充（適用所有部分）：`conflict-foreign` 在 `backups/` 已有原檔且內容與目前的檔案不同時，
目前的檔案移到 `discarded/<時間>/`，不覆蓋最初的備份，也不遺失目前的內容。

專案不再提供的檔案（適用所有部分）：

| 分類 | 動作 |
|---|---|
| `delete` | 刪除檔案；有備份時還原原檔 |
| `restore` | 檔案已不在原處：還原原檔，再從安裝紀錄移除 |
| `forget` | 沒有備份，或原檔已在原處：只從安裝紀錄移除，不更動檔案 |

- 更新在刪除檔案之後、還原備份之前中斷時，紀錄仍有該檔，再次執行為 `restore`。
- 紀錄有 `backup`、`backups/` 沒有該檔，而檔案在原處時，該檔案就是原檔；即使內容與本工具安裝的相同，也不刪除或直接覆寫。
- 紀錄有 `backup`，但 `backups/` 與原處都沒有該檔時，原檔已不存在。重新建立的檔案（`create`、`conflict-deleted`）
  只在 `backups/` 有原檔時才記錄 `backup`，`applying` 紀錄也一樣；所以新寫入的檔案屬於本工具，之後可直接更新，移除時刪除。
- 原檔的位置被資料夾佔用，或與專案要安裝的檔案路徑互相阻擋時，以錯誤停止，不寫入任何部分。
- 移除後 `backups/` 仍有紀錄以外的原檔時，保留 `backups/` 並輸出它的位置。

取代途中中斷的補充（適用所有部分）：`conflict-*` 的檔案在 `applying` 紀錄中不記 `previous`，所以目前的內容不會被當成本工具寫入的。
再次執行時：

| 中斷的時間 | 分類 |
|---|---|
| 原檔尚未備份（紀錄有 `backup`，`backups/` 沒有該檔） | `conflict-foreign`；移除時原檔留在原處 |
| 原檔已備份、尚未寫入（`applying`，且目前的內容與備份相同） | `update`；移除時還原備份 |
| 部署後的修改尚未移到 `discarded/` | `conflict-modified`；移除時同樣視為衝突 |
| 修改已移到 `discarded/`、尚未寫入 | `create` |

## 執行順序

| 步驟 | 安裝、更新 | 移除 |
|---|---|---|
| 1 | 檢查新舊名稱並存（016） | 同左 |
| 2 | 尋找 bot；超過一個就停止 | 尋找有安裝紀錄的 bot 資料夾 |
| 3 | 規劃所有啟用的部分；任一部分有衝突且沒有 `--replace` 就停止 | 同左 |
| 4 | 遷移舊名稱（016） | 無 |
| 5 | 依序套用 Claude、agy、bot | 依序移除 Claude、agy、bot |

## bot 的生命週期

| 情況 | 結果 |
|---|---|
| 在 Orca 改名 | 安裝時視為沒有目標而略過；移除仍有效 |
| 刪除 | 資料夾與安裝紀錄一起消失；之後略過 |
| 以相同名稱重建 | 沒有安裝紀錄；Orca 產生的 `SOUL.md` 視為既有規則，執行一次帶 `--replace` 的更新即恢復全部內容 |

## check.py 的 state.json

```json
{"<專案絕對路徑>": {"seen": "<指紋>", "woken": "<指紋>", "woken_at": 0}}
```
