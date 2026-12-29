# Contract: 腳本

沒有列出的輸出、結束碼與 reason 都不變。

## sdd_grill.py

### 共用函式（供另外兩支腳本使用）

- `checklist_items(text)`：依序回傳 `(checked, text)`；規則見 [data-model.md](../data-model.md) 第 3 節。
- `has_sync_report(text)`：依 data-model.md 第 2 節判斷。
- `quality_of(root, spec_dir)`：回傳 data-model.md 第 5 節的物件或 null；像機密的項目文字以固定文字取代。

### verify

- 新的 check `sync-report`：`action` 為 `create` 或 `amend`、constitution 已寫入（沒有 `constitution-not-written`）且仍有同步報告。
  `detail` 只指出檔案，不含報告內容。順序在 `constitution-not-written` 之後。
- `action` 為 `keep` 時不檢查。
- `specs[]` 新增 `quality`。
- `focus` 沿用 `verify` 的檢查，所以留有同步報告時也會失敗。

## sdd_rebuild.py

| 指令 | 改變 |
|---|---|
| `save` | 依 data-model.md 第 1 節接受 `from` 為空的治理條文；拒絕時沿用 `invalid` 與 `path: target.governance[i].from` |
| `preview` | `summary.suggested_governance`：`[{"id", "title", "changes"}]`，沒有時為 `[]` |
| `preview`、確認的 `save` | 新的 check `suggested-governance`：`constitution.action` 為 `keep` 或 `none` 卻有建議條文 |
| `verify`、`focus` | 沿用 sdd-grill 的 `sync-report`；`action` 為 `none` 時視同 `keep`。`specs[]` 新增 `quality`，對應既有 spec 的項目為 null |

## sdd_drive.py

### status

`next` 新增 `checklists`：

- `next.phase` 為 `implement` 且 `next.action` 為 `run` 或 `resume`：data-model.md 第 3 節未完成的 checklist 清單，依路徑排序；全部完成時為 `[]`。
- 其他情況為 null。

`next.action`、spec 的狀態與失敗次數不受影響。

### run

- 新的旗標 `--ignore-checklists`。
- 階段為 `implement`、有未完成的 checklist 且沒有旗標：結束碼 1，`reason: checklists-open`，輸出 `spec` 與 `checklists`。
  不建立嘗試紀錄、不切換分支，也不改動專案的檔案；第一次執行時仍會建立不入庫的 `.specify/sdd-drive/`（`.gitignore` 與 `lock`）。
- 檢查順序：既有的 `running`、`pending-finalize`、`not-next`、`dirty` 之後，切換分支之前。
- 沒有未完成的 checklist 或不是 implement 階段時，旗標沒有作用。

### driver

- 自動接續不檢查 checklist。
- 受保護的檔案加上 `specs/*/checklists/` 內的所有檔案；改變時為既有的 `protected-changed`。
