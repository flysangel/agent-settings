# Research: 補齊 Spec Kit 對產生文件的檢查

依據：本 repo 安裝的 Spec Kit 1.5.1（`speckit-constitution`、`speckit-specify`、`speckit-clarify`、`speckit-implement`）與三支現有腳本。

## R1. 治理條文由誰判斷、何時提出

- **Decision**: 由 skill 在呈現確認摘要之前，以語意判斷是否缺少修訂程序、版本規則、遵循檢查；`create` 看已決定的條文，
  `amend` 看既有 constitution 加上已決定的條文。缺少的項目以建議條文列入摘要，不發問。`keep`（與 sdd-rebuild 的 `none`）不檢查。
- **Rationale**: 條文是任意語言的自由文字，腳本以關鍵字判斷會誤判。先確認後寫入是 constitution 原則 IV，所以不採用 Spec Kit 推斷後直接寫入。
- **Alternatives considered**: 腳本比對關鍵字（中英文措辭無法列舉）；讓 `speckit-constitution` 自行補上再詢問（要另外發問，違反 FR-002）。

## R2. 建議條文的底稿

- **Decision**: 執行時讀取專案內 `speckit-constitution` 的 SKILL.md 與 `.specify/templates/constitution-template.md` 中的治理說明作為底稿，
  改寫成 `language` 的明確規則。SKILL.md 只列三個項目的名稱與意義，不抄錄全文。
- **Rationale**: Spec Kit 更新後底稿跟著更新。
- **Alternatives considered**: 在 skill 內寫死條文（會與 Spec Kit 脫節）。

## R3. 建議條文的保存

- **Decision**:
  - sdd-grill：確認前不存入進度，每次呈現摘要時重新判斷；維護者改過文字的就是他的決定，立刻存入 `constitution.governance`。
    確認時，仍是建議值的條文與 `phase: confirmed` 在同一次 `save` 存入。維護者拒絕的條文不存入，同一次對話不再提出。
  - sdd-rebuild：存入 `target.governance`，`from` 為空、`changes` 寫出條文全文。`preview` 以 `summary.suggested_governance` 列出。
- **Rationale**: 確認後它們與其他條文相同，既有的雙向比對就不會刪除它們（FR-003）。sdd-grill 不存入未確認的建議，接續時才不會被當成已決定。
  sdd-rebuild 的摘要由 `preview` 產生，且確認後的進度會凍結，所以必須在確認前存入。兩者的 schema 都不變，進行中的進度可以接續。
- **Alternatives considered**: 新增 `suggested` 欄位並升 schema（進行中的進度會失效）；確認後再以第二次 `save` 附加（中斷時會遺失已確認的條文）。

## R4. sdd-rebuild 沒有來源的治理條文

- **Decision**: `deciding` 階段允許 `from` 為空的治理條文，條件是 `changes` 不為空。第一次確認的 `save` 只接受已存在於前一次進度、
  內容相同的這類條文，否則以現有的 `invalid` 拒絕。`constitution.action` 是 `keep` 或 `none` 時，`preview` 與確認都以 check `suggested-governance` 拒絕。
- **Rationale**: 保留「維護者沒在摘要看過的條文不能混入確認」的既有保護；也讓 FR-004 可以機械檢查。
- **Alternatives considered**: 完全放寬（失去保護）；借用 `technical` 或 `items`（它們要求舊專案的來源）。

## R5. checklist 的停止點

- **Decision**: 由 `sdd_drive.py` 在啟動子 session 之前檢查。下一步是 implement 時，`status` 的 `next.checklists` 列出有未勾選項目的 checklist；
  `run` 沒有 `--ignore-checklists` 時以 `reason: checklists-open` 拒絕，在建立嘗試紀錄之前就結束。主 session 停止並回報，不發問。
- **Rationale**: 子 session 不能提問，所以必須在它之前判斷。拒絕發生在建立紀錄之前，自然不計為失敗（FR-007）。
  由 `run` 強制，不只依賴 skill 的指示。停止後回報而不用提問工具，與 `plan-input` 的停止一致（008 規定過程中不發問）。
- **Alternatives considered**: 新的 `next.action`（會蓋掉 `run` 與 `resume` 的區別及接續所需的欄位）；讓子 session 失敗後回報（會計為失敗並消耗用量）。

## R6. 仍要繼續的效期

- **Decision**: 不記錄。維護者看過清單後明確表示仍要繼續時，主 session 在這一次 `/sdd-drive` 內，對該 spec 的 implement 加上 `--ignore-checklists`；
  再次輸入 `/sdd-drive` 就失效，其他 spec 也不適用。執行前先跑 `status`，未勾選的清單與列出的不同時重新列出並停止。
- **Rationale**: FR-009 要求只對一次有效；不留紀錄就不會被之後的執行誤用。`resume_failed` 後在同一次 `/sdd-drive` 改用新 session，仍是同一次。
- **Alternatives considered**: 寫入 `state.json` 並在下一次清除（腳本分不出「再次輸入」與同一次流程中的下一個指令）。

## R7. 用量上限後的自動接續

- **Decision**: `drive_loop` 不檢查 checklist。只有 `run` 檢查，driver 的自動接續不經過 `run`。既有的「工作區有變更就不接續」不變。
- **Rationale**: 符合 FR-010；不需要新的狀態。以測試固定這個行為。
- **Alternatives considered**: 接續時重新檢查（FR-010 禁止）。

## R8. 子 session 內 Spec Kit 自己的關卡

- **Decision**: implement 的 work brief 說明：開始前已檢查過 checklist，若 `speckit-implement` 仍看到未勾選項目，表示維護者已決定繼續，視為回答 yes；
  不得修改任何 checklist。所有階段的受保護檔案加上每份 spec 的 `checklists/` 內的檔案，被改動時是既有的 `protected-changed`。
- **Rationale**: 沒有這段說明，子 session 會停在 Spec Kit 的提問；`speckit-implement` 本來就規定 checklist 唯讀，沒有任何自動階段需要寫入它。
- **Alternatives considered**: 只寫指示而不檢查（無法發現替維護者勾選）。

## R9. checklist 的計算方式

- **Decision**: 檢查 `specs/<name>/checklists/` 底下所有 `.md` 檔（含子資料夾、含 `requirements.md`）。符合 `- [ ]`、`- [x]`、`- [X]` 的行算一項，允許行首縮排。
  不能讀取的檔案以 `open: null` 列出並視為未完成。資料夾不存在或沒有項目時不停止。
- **Rationale**: 與 `speckit-implement` 的規則相同，外層與子 session 的判斷才會一致。讀不到就不能確認已審完，停止比放行安全。
- **Alternatives considered**: 排除 `requirements.md`（Spec Kit 沒有排除，而且品質檢查不通過也值得讓維護者知道）。

## R10. 同步報告

- **Decision**: 每次 `speckit-constitution` 結束後，skill 先在訊息中完整呈現報告，再從檔案移除那段註解；最後回報再列一次重點。
  `verify` 在 `create` 或 `amend` 且 constitution 已寫入時檢查是否還留著，check 名稱為 `sync-report`。
  判斷條件：HTML 註解含有 `Sync Impact Report`（不分大小寫），或檔案開頭的註解含有「→」或「->」接版本號，且與 constitution 的版本相同
  （認不出版本行時，與內文任一版本號相同即可；沒有版本號時不要求相同）。
- **Rationale**: 移除前先呈現，即使之後中斷也不會遺失。報告可能被翻譯成文件的語言，所以另以必有的版本變更行判斷；
  `speckit-constitution` 規定版本行與報告一致，因此比對版本可排除「python -> 3.11.0」這類說明。
  一般的檔案開頭註解不會被誤判。移除由 skill 編輯即可，因為 Spec Kit 本來就預期 commit 前移除。
- **Alternatives considered**: 要求 `speckit-constitution` 不產生報告（與它的規定衝突，也失去審閱內容）；腳本自動刪除（誤判會刪掉維護者的內容）。

## R11. 重新執行品質檢查

- **Decision**: skill 修改過 spec 時，照 `speckit-clarify` 步驟 9 的規則重新評估 `checklists/requirements.md`：對照最後版本逐項判斷，只切換狀態有變的勾選標記，
  其他內容不動。仍不通過的只回報，不自動再改 spec。沒有修改時不執行。檔案不存在時不自行建立，並在回報中說明。
- **Rationale**: Spec Kit 沒有單獨的品質檢查指令。重新呼叫 `speckit-specify` 會先以範本覆寫 spec；呼叫 `speckit-clarify` 會再次提問。
  步驟 9 正是 Spec Kit 對「修改後重新驗證」的規定。這份檔案由 skill 流程維護，不是維護者審查的 checklist，FR-007 的限制只針對 `/sdd-drive`。
- **Alternatives considered**: 如上兩種呼叫方式。

## R12. 中斷後的品質檢查與結果回報

- **Decision**: sdd-rebuild 在重新檢查完成後才存 `reviewed`。sdd-grill 接續時，對最後一份已記錄的 spec 重做比對，並重新執行一次品質檢查。
  `verify` 的 `specs[]` 新增 `quality`，列出未通過的項目，最後回報以它為準。
- **Rationale**: 中斷時無法得知修改後是否已檢查，重做一次才能保證 SC-006；這是「沒有修改就不重新執行」唯一的例外，因為此時無法確定沒有修改。
  回報取自檔案而不是記憶。
- **Alternatives considered**: 在 sdd-grill 進度加上 `reviewed` 欄位（要升 schema，只為少見的中斷）；比較檔案時間（checkout 後不可靠）。

## R13. 實作時補充的決定

- **不能讀取的範圍**：不是 UTF-8 的 checklist 與無法列出內容的 `checklists/` 資料夾也以 `open: null` 列出。
  理由：以取代字元解讀可能算成 0 項而放行，與 R9「停止比放行安全」不符。
- **受保護檔案的讀取失敗**：`checklists/` 內讀不到的檔案以固定值記錄，不中止子 session。
  理由：維護者選擇仍要繼續時，未完成的原因可能正是讀不到檔案，此時實作仍要能開始。
- **共用函式的未結束註解**：沒有 `-->` 的 HTML 註解視為延伸到檔案結尾，仍會被判為同步報告，避免格式不完整的報告被提交。
- **FR-012 的檢查基準**：實作時這個分支疊在當時尚未併入 `main` 的 014 之上，`git diff main` 含有先前的 commit；
  因此改以本功能的 tasks commit（`dca2be7`）為基準，確認沒有 `.specify/`、`speckit-*` 或其他 spec 的改動。
