# Contract: 腳本指令

沒有提到的指令、輸出與結束碼不變。所有輸出仍是一個 JSON 物件，路徑以 `/` 分隔。欄位規則見 [data-model.md](../data-model.md)。

## `sdd_grill.py`

### `save`、`check`

接受與回傳 schema 2。舊 schema 的進度在 `check` 為 `"unreadable"`。違反 `technical` 規則時沿用
`progress is invalid at <field>: <reason>`；疑似機密時沿用既有訊息。

### `plan-input`（新增）

為每個有技術內容的功能寫出 `plan-input.md`。需要已確認的進度，且每個有技術內容的功能都有 `spec_dir` 與 `spec.md`。

```json
{"written": ["specs/001-a/plan-input.md"], "unchanged": []}
```

| 情況 | 結果 |
|---|---|
| 檔案不存在 | 寫入，列在 `written` |
| 已存在且項目相同（順序也相同） | 不寫，列在 `unchanged` |
| 已存在且項目不同、有問題，或不是一般檔案 | 結束碼 1，`conflicts` 列出路徑；全部檔案都不寫 |
| 沒有已確認的進度，或有功能還沒有 spec | 結束碼 1，不寫 |

檢查全部檔案之後才開始寫。沒有任何項目時兩個清單都是空的，結束碼 0。

### `verify`、`focus`

- 新的 `failures[].check`：`plan-input`，表示該 spec 的檔案不存在、無法判讀或與摘要不同；`detail` 只有路徑與原因。
- `specs[]` 每項新增 `plan_input`：`[{"constraint": true, "text": "…"}]`，沒有時為空陣列。

### 供其他腳本使用的函式

產生文字、解析文字、讀取某個 spec 資料夾的項目或問題、計算項目雜湊，以及比對一組 spec 與預期項目並回傳 `failures`。

## `sdd_rebuild.py`

- `check`、`save`、`preview`：schema 3；schema 1 與 2 都是 `progress-outdated`。
- `check` 的 `old.documents` 與 `show` 包含種類 `plan-input` 的文件；空白檔列在 `irregular`。
- `preview` 的 `errors[].check` 新增 `technical`（去留或去處沒決定、去處不合法）與既有的 `uncovered-document`（有舊的 `plan-input.md` 沒列入）。
- `preview` 的 `summary` 新增 `technical`：沿用的項目（內容、是否為限制、去處）與不沿用的項目（內容、來源）。
- `save` 確認後改變 `technical`：`reason: frozen`，`path: technical`。
- `plan-input`（新增）：行為與 sdd-grill 相同；錯誤另有 `reason`：`no-progress`、`spec-missing`、`plan-input-conflict`。
- `verify`、`focus`：與 sdd-grill 相同的 `plan-input` 檢查與 `specs[].plan_input`。

## `sdd_drive.py`

### `status`

新增 `plan_inputs`，只列出需要處理的 spec，依編號排序；沒有時為空陣列：

```json
{"spec": "014-tech-placement", "problem": null, "unapplied": [{"constraint": true, "text": "…"}]}
```

- `problem` 為 null 或 `{"code": "line", "line": 7}`（代碼見 data-model 第 2 節，沒有行號時 `line` 為 null）；有問題時 `unapplied` 為空。
- 還沒有 plan 的 spec 只在檔案有問題時列出。
- `plan_inputs` 不為空時，`next.action` 為 `"plan-input"`、`next.spec` 為第一份，`next` 的其他欄位為 null。
  順序：`wait`、`finalize`、`plan-input`、其他。
- `next.action` 為 `plan-input` 時也計算 `leftovers`。

`run` 與 `test` 在這時回傳 `reason: not-next`。

### `keep-plan --spec <dir>`（新增）

取得 lock，把該 spec 未套用的項目記為維持原樣。

```json
{"spec": "014-tech-placement", "kept": [{"constraint": true, "text": "…"}]}
```

- 沒有未套用的項目：`kept` 為空，結束碼 0，不寫檔。
- `reason`：`running`、`pending-finalize`、`plan-input-invalid`（附 `problem`）、`state-unreadable`、`conflict`、`usage`、`os-error`。
- 不檢查工作區是否乾淨，也不改動 plan 或任何入庫的檔案。

### `run`、`watch` 的 `attempts[]`

新增 `plan_input`：plan 階段為交給它的項目 `[{"constraint", "text"}]`（可能為空），其他階段為 null。
`status` 的 `last_attempt` 與 `finalize` 的輸出也有同樣的欄位。內容來自 `.specify/sdd-drive/plan-handover.json`，
它無法讀取時為 null（research.md R14）。

### 其他

- `brief`：見 [skill.md](./skill.md)。沒有 `plan-input.md` 的 spec，輸出與本功能之前逐字相同。
- 受保護檔案加入每份 spec 的 `plan-input.md`。
- `plan-inputs.json` 無法讀取：`reason: state-unreadable`，`detail` 以 `plan-inputs.json` 開頭；訊息改為指向 `.specify/sdd-drive/`，不只 `state.json`。
- `clear`：保留可讀取的 `plan-inputs.json`，否則移除；`plan-handover.json` 一律移除。
