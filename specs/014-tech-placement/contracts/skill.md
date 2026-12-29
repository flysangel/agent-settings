# Contract: SKILL.md、work brief 與 README

## sdd-grill SKILL.md（英文）

1. 每項技術內容記入 `technical` 並標明是否為限制。說死、必須遵守的是限制；偏好與沒答案的問題不是。
2. 限制沒說明範圍時，只以一題 AskUserQuestion 詢問整個專案或這個功能；已說明時不問。不為非限制的內容發問，不討論、不推薦技術。
3. 整個專案的限制加入 `constitution.principles` 並以 `principle` 連結；與既有 constitution 衝突時依既有的矛盾規則處理；既有原則已涵蓋時不記錄。
4. 沒答案的技術問題不放進 `deferred`；`deferred` 只收非技術的事項。例外是沒有任何功能的批次：記入 `deferred`，並說明不會保存成檔案。
5. 摘要列出每項技術內容、是否為限制與去處（constitution 的哪個原則，或哪些功能的 plan）。
6. 呼叫 `speckit-specify` 時不傳技術內容，並說明不要寫入或以「留給 plan」列出；產生後的比對要移除 spec 中的任何技術內容。
7. 收尾順序為 `plan-input`、`verify`、`focus`、`clear`；`plan-input` 衝突時不覆蓋、不刪除，回報並停止。
8. 結束時依 `verify` 的 `specs[].plan_input` 列出每份 spec 要交給 plan 的內容，並說明 `/sdd-drive` 會自動使用；
   自己執行 `/speckit-plan` 時要把 `plan-input.md` 作為輸入。
9. 進度欄位表與接續時的顯示改用 `technical`；機密規則涵蓋它。

## sdd-rebuild SKILL.md（英文）

1. 讀取舊 spec 與舊的 `plan-input.md` 時，收集全部技術內容，相同的合併並記下來源。
2. 逐項決定階段先列出全部，再問一題：全部不沿用，或逐項決定；沒有技術內容時不問。這一題獨立於「全部保留」的選擇。
3. 沿用的依 sdd-grill 的規則分類並詢問範圍。
4. 摘要列出沿用（是否為限制、去處）與不沿用的項目。
5. constitution 的內容包含以 `principle` 指向該原則的技術內容。
6. 產生 spec 時不傳技術內容；移除技術內容是允許的手動修改。原本「直接略去技術細節」的指示刪除。
7. 收尾順序為 `plan-input`、`verify`、`focus`、`clear`；最後依 `verify` 列出每份 spec 要交給 plan 的內容。

## sdd-drive SKILL.md（英文）

1. Stage 1 的表新增 `next.action: plan-input`，排在 `dirty` 之後：停止，依 `plan_inputs` 列出每份 spec 沒套用的項目，並說明不是失敗。
   - 重做：維護者刪除該 spec 的 `plan.md` 與 `tasks.md`（若有）、commit，再輸入 `/sdd-drive`。skill 不得自己刪除。
   - 維持原樣（包括 plan 其實已考慮這些內容）：維護者明確表示後執行 `keep-plan --spec <dir>`，然後回到 Stage 1。
   - `problem` 不是 null：說明檔案、行號與原因，不顯示內容；由維護者修正。
2. 不得自行決定執行 `keep-plan`，不得修改 `plan-input.md`。
3. plan 階段的每次回報都列出 `plan_input`，區分限制與非限制；為空時不必提。
4. `outcome: failed` 且 kind 為 `requirements`：可修正的對象加上 `plan-input.md`。
5. `skipped-changed` 的說明加上：也可能是技術內容改變；`dirty` 為空時由下一次 `status` 說明。
6. `state-unreadable` 的說明加上 `clear` 對維持原樣紀錄的影響。

## work brief（英文，由 `sdd_drive.py` 產生）

`plan-input.md` 有項目時，plan 階段增加一節，內容 MUST 包含：

- 先讀 `{spec_path}/plan-input.md`，把全部項目與 spec 路徑一起作為 `speckit-plan` 的輸入。
- `[constraint]` MUST 遵守；`[not-a-constraint]` 供參考，可以不採用但要寫下理由。
- 呼叫 skill 之前，先逐項對照 constitution 與 spec。
- 限制衝突或做不到時 MUST NOT 改用其他作法：停止，以 `failed`、kind `requirements` 回報，`reason` 寫出該項與原因；
  刪除這個階段建立的 plan 文件，已 commit 的以新的 commit 刪除（非 git 專案只刪除）。
- 在 research.md 逐項寫下如何遵守或考慮。

`plan-input.md` 存在時，所有階段都加上不得修改它。

## README（繁體中文）

- 三個 skill 的 README 說明技術內容的去處、`plan-input.md` 的格式與修改方式。
- sdd-drive 說明停止時的兩個選擇、`keep-plan` 與 `plan-inputs.json`。
- sdd-grill 與 sdd-rebuild 說明更新前進行中的進度不能接續。
- 根目錄 `README.md` 三個 skill 的段落各補一句。
