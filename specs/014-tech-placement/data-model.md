# Data Model: 技術限制放到正確的文件

## 1. 技術內容（sdd-grill 進度的 `technical[]`）

`progress.json` 的 `schema` 為 2；`technical` 取代 `for_plan`，其他欄位不變。

| 欄位 | 型別 | 規則 |
|---|---|---|
| `item` | string | 非空、單行、前後沒有空白；不得像機密 |
| `constraint` | bool | `true` 是限制，`false` 不是 |
| `scope` | `"project"`、`"feature"` 或 null | null 表示還沒決定；`constraint` 為 `false` 時 MUST 為 `"feature"` |
| `principle` | string 或 null | `scope` 為 `"project"` 時才可以不是 null |
| `features` | array of feature id | id 存在於 `features` 且不重複；`scope` 不是 `"feature"` 時為空 |

`phase` 為 `"confirmed"` 時另外要求：

- `scope` 不是 null。
- `"project"`：`principle` 等於某一個 `constitution.principles[].title`，且 `constitution.action` 不是 `keep`。
- `"feature"`：`features` 至少一項。

同一功能內不得有兩項內容（`constraint` 與 `item`）完全相同。

## 2. 交給 plan 的內容（`specs/<name>/plan-input.md`）

格式見 [contracts/plan-input.md](./contracts/plan-input.md)。解析後是有順序的 `{constraint, text}` 清單。

- **項目雜湊**: `sha256:` 加上 `<標籤>\n<text>` 的 UTF-8 SHA-256。標籤是 `constraint` 或 `not-a-constraint`。
- **問題代碼**: `not-regular`、`encoding`、`line`（附行號）、`secret`（附行號）。有問題時沒有項目清單。

## 3. 套用紀錄（`.specify/sdd-drive/plan-inputs.json`）

```json
{"tool": "sdd-drive", "schema": 1, "specs": {"014-tech-placement": {"applied": ["sha256:…"], "kept": ["sha256:…"]}}}
```

| 欄位 | 規則 |
|---|---|
| `specs` 的鍵 | 合法的 spec 資料夾名稱 |
| `applied` | 最近一次完成的 plan 收到的項目雜湊；不重複 |
| `kept` | 維護者決定維持原樣的項目雜湊；不重複，與 `applied` 不重疊 |

只由持有 lock 的程序寫入，方式與 `state.json` 相同。

**推導**

- `current`：檔案目前的項目。
- `unapplied` = `current` 中雜湊不在 `applied` 與 `kept` 的項目；只對已有 plan 且不在等待接續 plan 階段（research.md R10）的 spec 計算。
- 沒有該 spec 的紀錄：兩組都視為空的。例外：`state.json` 與紀錄檔都還不存在，且該 spec 屬於當下計算的基準時，視為全部已套用。
  `state.json` 已存在而紀錄檔不存在時沒有例外（research.md R8）。

**狀態轉換**

| 事件 | 結果 |
|---|---|
| plan 子 session 開始 | 移除該 spec 的紀錄：舊 plan 收到的項目不能說明新的 plan |
| plan 子 session 回報完成且 plan.md 已填寫 | `applied` = 該次開始時的項目，`kept` = 空；沒有項目且沒有紀錄時不寫 |
| 維護者修改或新增項目 | `unapplied` 不為空，`next.action` 為 `plan-input` |
| `keep-plan` | `unapplied` 併入 `kept` |
| 維護者刪除 plan.md 與 tasks.md | 不再計算 `unapplied`，下一步是 plan |
| 第一次寫入 `state.json`（基準固定） | 紀錄檔不存在且基準 spec 有項目時，先寫入紀錄檔，記下這些項目為 `applied`；都沒有項目時不建立。這次開始 plan 的 spec 除外（research.md R14） |
| `state.json` 還不存在時執行 `keep-plan` 而寫入紀錄檔 | 同時記下基準 spec 的現有項目為 `applied` |
| `clear` | 可讀取時保留，無法讀取時移除 |

## 4. 重建的技術內容（sdd-rebuild 進度的 `technical[]`）

`schema` 為 3；新增欄位 `technical`，確認後不可改變。

| 欄位 | 型別 | 規則 |
|---|---|---|
| `id` | id | 不重複 |
| `item`、`constraint`、`scope` | 同第 1 節 | 同第 1 節 |
| `sources` | array of path | 至少一個；是快照中種類為 `spec` 或 `plan-input` 的文件 |
| `decision` | null、`carry`、`drop` | 確認時不得為 null |
| `principle` | target id 或 null | 沿用且 `scope` 為 `"project"` 時，指向 `target.principles` 的一項 |
| `features` | array of target id | 沿用且 `scope` 為 `"feature"` 時至少一項；不得是有 `existing_spec` 的功能 |

- `drop` 的項目 `principle` 為 null、`features` 為空，`scope` 可以是 null。
- 快照的文件種類新增 `plan-input`；它不能作為 `items[].document`。含有項目的每一份都 MUST 出現在某個 `sources`。
- `target.principles` 的項目可以有空的 `from`，條件是有沿用的技術內容以 `principle` 指向它。
- 技術內容併入由舊項目而來的原則時，視為該原則有變更；該舊項目的決定不能是 `keep`。
- 某項沿用而 `scope` 為 `"project"` 時，`constitution.action` 只能是 `create` 或 `amend`。
