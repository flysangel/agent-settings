# Quickstart: 驗證文件檢查

輸出與參數見 [contracts/](./contracts/)，規則見 [data-model.md](./data-model.md)。

## 前置需求

- `uv`、`git`、Claude Code；已用部署工具部署這個分支的 skill。
- 使用新的暫存專案，並已執行 `/sdd-init`。

## 自動測試

```text
uv run --with pytest pytest
```

預期：全部通過；CI 在 Linux 與 Windows 都通過。

## 情境 1：治理條文與同步報告（US1）

1. 在沒有 constitution 的專案執行 `/sdd-grill`，過程中不提治理。
2. 預期：沒有任何問題是關於補齊治理條文；摘要列出修訂程序、版本規則、遵循檢查三項建議條文，並標明是建議值。
3. 修改其中一項的文字，再確認。
4. 預期：回報中看得到同步報告；constitution 含有三項條文，修改過的採用新文字；檔案開頭沒有同步報告的註解。
5. 刪除 constitution 的遵循檢查並 commit，再執行 `/sdd-grill` 新增一項原則。預期：摘要只建議遵循檢查，其他條文不變。
6. 再執行 `/sdd-grill`，需求不涉及原則。預期：constitution 維持不變，摘要沒有治理條文的建議。

以 `/sdd-rebuild` 對一個沒有治理條文的舊專案重做步驟 2–4，預期相同。

## 情境 2：未完成的 checklist（US2）

1. 在下一步是實作的 spec 以 `/speckit-checklist` 建立 checklist，留下兩個未勾選項目，commit 後輸入 `/sdd-drive`。
2. 預期：沒有開始實作；列出檔案與數量 2；失敗次數沒有增加；checklist 沒有改變。
3. 表示仍要繼續。預期：開始實作，子 session 沒有因 checklist 停止。
4. 在實作中斷後，或在 tasks.md 加入一項未勾選任務並 commit 後，再輸入 `/sdd-drive`。預期：再停止一次。
5. 勾選全部項目並 commit，再輸入 `/sdd-drive`。預期：直接開始實作。

用量上限後的自動接續由自動測試以模擬的子 session 驗證。

## 情境 3：品質檢查（US3）

1. 執行 `/sdd-grill` 產生 spec，觀察 skill 的比對步驟。
2. 有移除敘述時，預期：品質檢查以修改後的內容重新執行，`checklists/requirements.md` 與最後的 spec 一致。
3. 沒有修改時，預期：不重新執行。
4. 有不通過的項目時，預期：結束回報逐項列出。
