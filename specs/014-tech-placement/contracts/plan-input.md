# Contract: `specs/<name>/plan-input.md`

```markdown
<!-- Created by sdd-grill or sdd-rebuild; you may edit it. One item per line: "- [constraint] ..." must be followed by
the plan, "- [not-a-constraint] ..." is only for its reference. Never write secret values here. -->

# Plan input

- [constraint] 只使用標準函式庫
- [not-a-constraint] 偏好單一執行檔
```

## 產生

- UTF-8、LF、結尾一個換行；固定文字為英文，項目使用該 spec 的文件語言。
- 限制在前，其他在後；同類依進度中的順序。
- 沒有項目的 spec 不建立檔案。

## 解析

解析前把 CRLF 與 CR 轉成 LF，並接受開頭的 BOM。逐行判斷：

| 行 | 處理 |
|---|---|
| 空白行、以 `#` 開頭 | 略過 |
| 以 `<!--` 開頭 | 略過到 `-->` 為止，可以跨行；同一行可以再接註解，接其他文字時問題為 `line`。沒有結束時，問題為 `line`，行號是開始處 |
| `- [constraint] <text>`、`- [not-a-constraint] <text>` | 一個項目；`*` 也可作為項目符號，標籤不分大小寫，text 去除前後空白且不得為空 |
| 緊接在項目之後、以兩個以上空白縮排 | 接續上一個項目，以一個空白連接；該行本身是帶標籤的項目時，問題為 `line` |
| 其他 | 問題 `line` 與行號 |

- 內容（包括註解）符合 sdd-grill 的機密樣式時，問題為 `secret` 與行號，優先於 `line`。
- 相同的項目重複出現時只算一次。
- 檔案不存在或沒有項目：空的清單，不是問題。
- 以產生的檔案再解析，MUST 得到相同的項目。
