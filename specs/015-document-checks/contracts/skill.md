# Contract: SKILL.md、work brief 與 README

## sdd-grill 與 sdd-rebuild SKILL.md（英文）

### 治理條文

1. 只在 constitution 要 `create` 或 `amend` 時，於呈現摘要前檢查是否缺少修訂程序、版本規則、遵循檢查；`amend` 要一併看既有的條文。
2. 缺少的項目以 Spec Kit 的 `speckit-constitution` 與 constitution 範本為底稿寫成建議條文，列在摘要並標明是建議值；不得為此另外發問。
3. 只列缺少的項目，不改變既有條文；`keep` 或 `none` 時不列。
4. 確認摘要即為同意；維護者修改過的採用修改後的文字，拒絕的移除且不再提出。
5. sdd-grill：仍是建議值的條文與確認在同一次 `save` 存入 `constitution.governance`。
   sdd-rebuild：確認前存入 `target.governance`（`from: []`，`changes` 為全文），摘要依 `summary.suggested_governance` 呈現。
6. 確認過的條文傳給 `speckit-constitution`，雙向比對時視為有依據，不得刪除。

### 同步報告

1. 每次 `speckit-constitution` 結束後，先完整呈現同步報告的內容，再從檔案移除那段註解；其他內容與版本行不動。
2. 在 commit 之前完成；最後的回報再列出報告重點。
3. 原本保留同步報告的指示刪除。
4. `verify` 回報 `sync-report` 時：呈現、移除，再執行一次 `verify`；不當成需要維護者處理的失敗。sdd-grill 接續時也這樣處理。

### 品質檢查

1. 比對後修改過 spec，就照 `speckit-clarify` 重新驗證品質檢查的規則，以最後版本更新 `checklists/requirements.md`，只切換改變的標記。
2. 沒有修改時不重新執行。例外是 sdd-grill 中斷後接續：對最後一份已記錄的 spec 重做比對與品質檢查。
3. 不得為此重新呼叫 `speckit-specify` 或 `speckit-clarify`；檔案不存在時不自行建立，在回報中說明。
4. 最後依 `verify` 的 `specs[].quality` 列出不通過的項目，並說明 `/sdd-drive` 在實作前會因它們停止。
5. sdd-rebuild 在完成後才存 `reviewed`；它的手動修改規則加上移除同步報告與切換這些標記。

## sdd-drive SKILL.md（英文）

1. Stage 1 的表新增 `next.checklists` 不為空的一列，在 `run`、`resume` 之前、`dirty` 之後；Stage 3 每次開始前也要檢查，因為可能在 tasks 完成後才進入 implement。
2. 停止時列出每個 checklist 的路徑與未完成數量（`open: null` 說明無法讀取），說明不是失敗，並給兩個選擇：
   - 勾選並 commit，再輸入 `/sdd-drive`；
   - 明確表示仍要繼續。
3. 只有維護者看過這次列出的清單後明確表示，才可使用 `--ignore-checklists`；只對該 spec 與這一次 `/sdd-drive` 有效，再次輸入就要重新停止。
   使用前先執行 `status`，清單不同時重新列出並停止。
4. 同一次流程因 `resume_failed` 改用新 session 時可沿用；driver 的自動接續不需要旗標。
5. 不得修改或勾選 checklist，也不得自行決定繼續。
6. Stage 3 的表新增 `reason: checklists-open`，處理方式同第 2 點。
7. `protected-changed` 的說明加上 checklist；最終回報加上因 checklist 停止的情況。

## work brief（英文，由 `sdd_drive.py` 產生）

- 所有階段：不得修改任何 spec 的 `checklists/`。
- implement 階段：sdd-drive 在開始前已檢查 checklist；`speckit-implement` 仍看到未勾選項目時，表示維護者已決定繼續，視為回答 yes，不停止、不回報失敗。

## README（繁體中文）

- sdd-grill、sdd-rebuild：缺少的治理條文會以建議值列在摘要；同步報告在回報中呈現、不留在檔案；修改 spec 後會重新檢查品質。
- sdd-drive：未完成的 checklist 會在實作前停止、兩個選擇、仍要繼續只有一次有效、自動接續不重新停止。
- 根目錄 `README.md` 三個 skill 的段落各補一句。
