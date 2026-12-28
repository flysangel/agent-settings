# Data Model: sdd-init 補上 git repository 的建立

只列出相對於 [003 的 data-model.md](../003-sdd-init/data-model.md) 的變更；沒有提到的規則不變。

## 導入紀錄（Record）

| 欄位 | 型別 | 說明 |
|---|---|---|
| `repository_created` | boolean，選用 | 專案的 repository 是否由 `/sdd-init` 建立；不存在等於 false |

- 只在為 true 時寫出，位置在 `created_dirs` 之後。沒有這個欄位的既有紀錄重新寫出時，位元組不變。
- 值不是 boolean 時，紀錄視為無法解析（與其他欄位相同）。
- `schema` 維持 1。
- `git init` 成功後設為 true，之後不會改回 false；`sdd-update` 改寫紀錄時 MUST 保留。
- 導入紀錄 MUST NOT 記錄 commit 識別碼、作者身分或分支名稱。

## Repository 狀態

每次執行 `init` 時判定，不儲存。判定方法見 [research.md](./research.md) R1。

| 狀態 | 意義 | 行為 |
|---|---|---|
| `inside` | git 找得到 repository（根目錄、子目錄、worktree、尚無 commit、bare、`GIT_DIR`） | 003 的行為，不建立、不 commit |
| `none` | 能確定不在任何 repository 內 | 建立 repository 與初始 commit |
| `unknown` | 其他情況，附一行原因 | 不建立，回報原因 |

## 初始 commit

紀錄內每個 `origin` 不是 `sdd-update` 的檔案依下表由上而下判定：

| 分類 | 條件 | 處理 |
|---|---|---|
| 被修改 | 不是一般檔案、是 symlink，或雜湊與紀錄不同 | 不加入，列出 |
| 被忽略 | 符合維護者的 git ignore 規則 | 不加入，列出 |
| 加入 | 其他 | 加入 index；`.sh` 的模式為 100755 |

- 導入紀錄本身一定加入；它被忽略時，初始 commit 失敗。
- commit 的檔案集合 = 分類為「加入」的檔案 + `.specify/sdd-init.json`。
- 訊息：`chore: add Spec Kit <版本> with sdd-init`。
- 分支：維護者的 git 設定決定的預設分支。
- `.sh` 加入成功後，`staged_executable` 設為 true，意義與 003 相同。

## 狀態轉移

```text
導入完成（complete）
  ├─ inside  ──▶ 003 的行為
  ├─ unknown ──▶ 回報原因，結束碼 0
  └─ none ──git init──▶ 加入 .sh ──▶ 寫入紀錄 ──▶ 加入其餘檔案 ──commit──▶ 結束碼 0
              │失敗           └──────────┴── 任一步失敗 ──┴────────┴──▶ 結束碼 5，已完成的部分保留
              └──▶ 結束碼 5，導入的檔案保留
```

成功或在 `git init` 之後失敗，下次執行的狀態都是 `inside`，所以不會產生第二個 commit。

## 移除

| 條件 | 與 003 的差異 |
|---|---|
| `repository_created` 為 false 或不存在 | 無 |
| `repository_created` 為 true | 這次刪除的檔案與導入紀錄中，在 index 且不在 `HEAD` 的都從 index 取消；多一行 `Git:` 說明 repository 被保留 |

兩種情況都 MUST NOT 刪除 `.git`、commit 或改寫歷史。
