# Quickstart: 驗證技術內容的去處

格式與輸出見 [contracts/](./contracts/)，欄位見 [data-model.md](./data-model.md)。

## 前置需求

- `uv`、`git`、Claude Code；已用部署工具部署這個分支的 skill。
- 情境 1–4 使用新的暫存專案，並已執行 `/sdd-init`。

## 自動測試

```text
uv run --with pytest pytest
```

預期：全部通過；CI 在 Linux 與 Windows 都通過。

## 情境 1：分類與去處（US1）

1. 執行 `/sdd-grill`，需求含一項沒說範圍的限制、一項已說明只限某功能的限制、一項偏好。
2. 預期：只有第一項被問範圍，且只有一題；選「整個專案」。
3. 預期：確認摘要列出三項、是否為限制與去處；確認前 `git status` 沒有新的 constitution 或 spec。
4. 確認。預期：第一項是 constitution 的原則；另外兩項在該 spec 的 `plan-input.md`，標籤正確；
   所有新的 `spec.md` 都沒有這三項；結束時列出要交給 plan 的內容。

## 情境 2：plan 使用技術內容（US2）

1. commit 後輸入 `/sdd-drive`。
2. 預期：plan 階段的回報列出兩項；該 spec 的 research.md 逐項說明；plan 遵守限制。

## 情境 3：限制衝突（US2）

1. 在還沒有 plan 的 spec 的 `plan-input.md` 加入一項與 constitution 衝突的限制，commit 後輸入 `/sdd-drive`。
2. 預期：停止並指出該項與原因；沒有留下填寫過的 plan.md；後面的 spec 沒有開始。

## 情境 4：plan 之後才修改（US2）

1. 在已有 plan 的 spec 的 `plan-input.md` 新增一項，commit 後輸入 `/sdd-drive`。
2. 預期：停止並只列出新增的那項；plan.md 沒有改變；失敗次數沒有增加。
3. 表示維持原樣。預期：流程繼續；之後再輸入 `/sdd-drive` 不再為它停止。
4. 再新增另一項。預期：再次停止，只列出新的那項。
5. 刪除 `plan.md` 與 `tasks.md`，commit 後輸入 `/sdd-drive`。預期：重新產生 plan，並交付全部項目。

## 情境 5：重生舊專案（US3）

1. 準備一個舊專案，它的 spec 含兩項技術內容；在新專案執行 `/sdd-rebuild <路徑>`。
2. 預期：先列出兩項並問一題整體；選逐項，沿用一項、不沿用一項。
3. 預期：摘要列出兩者；完成後沿用的在 constitution 或 `plan-input.md`，不沿用的不在任何文件；舊專案沒有異動。
4. 以沒有技術內容的舊專案重做。預期：沒有這一題。

## 情境 6：沒有技術內容（FR-015）

對沒有 `plan-input.md` 的 spec 執行 `/sdd-drive`。預期：流程與之前相同，也沒有建立 `plan-inputs.json`。
