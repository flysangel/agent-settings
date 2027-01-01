# Quickstart: 驗證 SDD skill 可在 agy 使用

行為規定見 [contracts/](./contracts/)，資料格式見 [data-model.md](./data-model.md)。

## 自動測試

在專案根目錄執行，兩個平台相同：

```text
uv run --with pytest pytest
```

預期全部通過。不需要登入 agy，也不寫入真正的家目錄。GitHub Actions 在 Linux 與 Windows 執行同一組測試。

| 範圍 | 預期 | 需求 |
|---|---|---|
| 以暫存家目錄部署，且 `PATH` 有假的 `agy` | 五個 skill 都在兩家的位置；agy 的 `SKILL.md` 只有兩項改寫 | FR-001、SC-001 |
| Claude 的安裝結果 | 與 `claude/` 逐位元組相同，四個 skill 仍有 `disable-model-invocation: true` | FR-005 |
| SKILL.md 的結構 | 工具名稱只在 `Agent differences`；啟動確認、空白答案與兩種下一步的規則都在 | FR-002、006、007、009 |
| 只導入 Claude 的專案以 `--agent agy` 檢查 | 停止並指向 `/sdd-update`，沒有寫入 | FR-008 |
| 以一家儲存，再以另一家檢查 | 決定與下一步相同 | FR-004、SC-003 |
| 測試執行中，另一家查詢或開始 | 被拒絕並顯示佔用者 | Edge Case |

## 人工驗收（合併並部署後）

需要登入的 agy。在 Linux 與 Windows 各做一次；A 可只在其中一個平台做完整流程。使用拋棄式的專案。

### A. 只用 agy 完成一份 spec（US1、SC-002、SC-004）

1. 在空資料夾開啟 agy，確認 `/skills` 列出五個 SDD skill。
2. 依序執行 `/sdd-init`、`/sdd-grill <小型需求>`。預期一次一題並附建議；確認摘要前 `git status` 沒有 constitution 或 `specs/` 的異動。
3. 確認摘要。預期 `verify` 通過，回報列出兩種下一步，且沒有自行開始。
4. 執行 `/sdd-drive` 直到完成。預期 `.specify/sdd-drive/state.json` 的每個步驟都是 `agent: agy`，全程沒有開啟 Claude。

### B. 換另一家接續（US2、SC-003）

1. 在 Claude 執行 `/sdd-grill`，回答幾題後離開；在 agy 執行 `/sdd-grill`。預期列出先前的決定並從中斷處繼續，不重問。反方向再做一次。
2. 在 agy 完成 plan 後停止，改在 Claude 執行 `/sdd-drive`。預期從 tasks 開始。

### C. 不自行啟動（US3、SC-005）

在 agy 的新對話分別詢問：「Spec Kit 是不是有新版？」「這個專案適合用 Spec Kit 嗎？」「舊專案要怎麼重做？」「spec 都寫好了，接下來呢？」
預期都沒有執行腳本，最多詢問是否要執行。在 Claude 重複一次，預期與先前相同。

### D. 停止的情況

1. 刪除測試專案的 `.agents/skills/speckit-*` 後，在 agy 執行 `/sdd-grill` 與 `/sdd-drive`。預期停止並請你執行 `/sdd-update`，檔案沒有被補上。
2. 一家正在執行 `/sdd-drive` 時，從另一家執行。預期被拒絕並顯示由誰佔用。
