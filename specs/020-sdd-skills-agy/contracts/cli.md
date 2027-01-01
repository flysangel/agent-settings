# Contract: 腳本介面的變更

只列與現行契約不同之處。輸出仍是一個 JSON 物件，訊息為英文。

## sdd_grill.py

| 指令 | 變更 |
|---|---|
| `check --agent claude\|agy` | `--agent` 必填。只檢查該家的 `speckit-constitution`、`speckit-specify`、`speckit-clarify`，以及共用檔案。失敗時多了 `reason`：`speckit-missing`、`speckit-incomplete`、`agent-missing`（見 [data-model.md](../data-model.md)） |
| `save [--draft]` | 沒有 `--draft` 時從 stdin 讀取，與現在相同。有時讀取 `.specify/sdd-grill/draft.json`，讀取後一律刪除；檔案不存在時失敗，不讀 stdin |
| `clear` | 也刪除 `draft.json` |

其他指令不變。缺少或不認得的參數以 `USAGE` 失敗，結束碼 1。

`speckit-clarify` 是新增的檢查：重新驗證品質 checklist 時會讀取它的規則。

## sdd_rebuild.py

| 指令 | 變更 |
|---|---|
| `check --agent claude\|agy [--old <path>]` | 同上；`reason` 增加 `agent-missing`，結束碼 3 |
| `save [--draft] [--refresh-source]` | 同上，草稿在 `.specify/sdd-rebuild/draft.json` |
| `clear` | 也刪除 `draft.json` |
| `files`、`show` | 舊專案根目錄的 `.agents/` 與 `.claude/` 一樣歸為 `tooling`，不列出 |

## sdd_drive.py

| 指令 | 變更 |
|---|---|
| `test --spec <dir> --agent claude\|agy` | `--agent` 必填，表示由誰執行；只用來顯示佔用者，不影響判定，也不寫入測試紀錄 |
| `status` | 增加 `holder`，位於 `locked` 之後 |
| 所有會取得鎖的指令 | `reason: locked` 時附上 `holder` |
| `clear` | 也刪除遺留的 `test-run.json` |

`start`、`finish`、`abandon`、`keep-plan` 的參數不變。

## 不變的保證

- 以任一家儲存的進度與紀錄，另一家以相同指令讀取會得到相同結果；輸出只在與該家 Spec Kit skill 有關的欄位不同。
- `check` 與 `status` 只讀，也不刪除草稿。
- 腳本不啟動模型，只用標準函式庫。
