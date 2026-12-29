# Data Model: 補齊 Spec Kit 對產生文件的檢查

`state.json`、`plan-inputs.json` 與兩份 `progress.json` 的 `schema` 都不變。

## 1. 治理條文

| 項目 | 意義 |
|---|---|
| 修訂程序 | 誰核可、如何記錄 constitution 的修訂 |
| 版本規則 | 何時升主版號、次版號、修訂號 |
| 遵循檢查 | 何時、由誰檢查文件與實作是否符合 constitution |

**狀態**

| 狀態 | sdd-grill | sdd-rebuild |
|---|---|---|
| 建議 | 只在摘要中，不存入進度 | `target.governance`，`from: []`、`changes` 不為空 |
| 維護者修改文字 | 存入 `constitution.governance` | 更新該項的 `changes` |
| 維護者拒絕 | 不存入 | 移除該項 |
| 已確認 | 與 `phase: confirmed` 同一次存入 `constitution.governance` | 原項目不變，隨確認凍結 |

sdd-rebuild `target.governance` 中 `from` 為空的項目：

| 時機 | 規則 |
|---|---|
| `deciding` | `changes` 至少一項 |
| 第一次確認的 `save` | 前一次進度的 `target.governance` MUST 有完全相同的項目，且 `changes` 至少一項 |
| 確認之後 | 維持既有規則：只能附加在最後 |
| `constitution.action` 為 `keep` 或 `none` | 確認前不得存在 |

## 2. 同步報告

constitution 檔案中的一段 HTML 註解，符合任一條件：

- 含有 `Sync Impact Report`（不分大小寫）；
- 位於第一個非註解、非空白內容之前，且含有 `→` 或 `->` 後接版本號（`1.2.0`，可帶 `v`），
  且該版本號出現在 constitution 的版本行（註解以外，標籤為 `Version` 或「版本」，或含兩個以上日期的行）；
  認不出版本行時，與註解以外的任一版本號相同即可；沒有任何版本號時，不比對版本。

狀態：產生 → 已呈現 → 已移除。只有已移除的 constitution 可以 commit。

## 3. checklist

| 欄位 | 型別 | 規則 |
|---|---|---|
| `path` | string | 相對於專案根目錄，正斜線；經過既有的機密過濾 |
| `total` | int 或 null | 項目總數；無法讀取時為 null |
| `open` | int 或 null | 未勾選數；無法讀取時為 null，視為未完成 |

- 項目：符合 `^\s*- \[( |x|X)\]` 的行。
- 未完成：`open` 不是 0。
- 對 `/sdd-drive` 是唯讀的。

## 4. 仍要繼續

不保存的決定，屬於一次 `/sdd-drive` 與一份 spec。

| 事件 | 結果 |
|---|---|
| 維護者看過清單後明確表示 | 對該 spec 生效 |
| 同一次流程中以新 session 重做同一階段 | 仍有效 |
| driver 在用量上限後自動接續 | 不經過檢查 |
| 未完成的清單與列出的不同 | 失效，重新列出並停止 |
| 維護者再次輸入 `/sdd-drive` | 失效 |
| 流程進到其他 spec | 不適用 |

## 5. 品質檢查結果

`verify` 的 `specs[].quality`：`{"total": int, "open": ["項目文字"]}`；`checklists/requirements.md` 不存在或無法讀取時為 null。
只供回報，不影響 `ok`。
