# Research: 技術限制放到正確的文件

## R1 交給 plan 的內容存成 `specs/<name>/plan-input.md`

- **Decision**: 每份 spec 一個 Markdown 檔，每項一行，以 `[constraint]` 或 `[not-a-constraint]` 開頭。沒有項目時不建立檔案。
- **Rationale**: FR-005 要求與 spec 一起入庫但不在 `spec.md`。維護者會直接修改它（US2-3），所以要好讀好改；固定標籤讓腳本能逐項判讀。
  標籤用英文，因為文件語言依專案而異，腳本需要不變的字。
- **Alternatives considered**: JSON（手改容易出錯）；`.specify/` 內（不在該 spec 的資料夾）；直接寫進 plan.md（plan 由 Spec Kit 產生，且會被範本覆寫）。

## R2 由腳本寫檔，不由 Claude 寫

- **Decision**: `sdd_grill.py` 與 `sdd_rebuild.py` 各有 `plan-input` 指令，從已確認的進度寫出檔案；在全部 spec 產生之後、`verify` 之前執行一次。
- **Rationale**: 內容與確認過的摘要逐字相同，SC-002 才能機械驗證。放在收尾的單一位置，中斷後接續一定會再經過，且指令可重複執行。
- **Alternatives considered**: 由 Claude 以 Write 寫檔（可能改寫或漏項）；每份 spec 產生後各寫一次（多一個要接續的中間狀態）。
- 檔案已存在且項目不同時，不寫任何檔案並回報（constitution 原則 III）。

## R3 格式函式放在 `sdd_grill.py`

- **Decision**: 產生、解析與讀取 `plan-input.md` 的函式只有一份，由另外兩支腳本以既有的相鄰載入機制使用。
- **Rationale**: 三處判讀必須一致；兩支腳本已依賴 sdd-grill，不增加新的依賴。
- **Alternatives considered**: 新的共用模組（部署與載入都要改）；各自實作（會漂移）。

## R4 進度以 `technical` 記錄所有技術內容

- **Decision**: sdd-grill 的 `for_plan` 改為 `technical`，每項記錄內容、是否為限制、範圍與去處；整個專案的限制以 `principle` 指向
  `constitution.principles` 的標題。確認時腳本檢查每項都有去處。
- **Rationale**: FR-007 要在摘要列出每一項，包括列入 constitution 的；有連結才能檢查限制沒有遺失。範圍存進進度，接續時不會重問。
- 沒有說死的內容不問範圍；討論到某個功能時提出的屬於該功能，適用多個功能時由 Claude 列出相關功能，在摘要讓維護者更正。
- 已在既有 constitution 中的限制視為已決定，不再記錄。
- **沒有任何功能的批次**（只改 constitution）：非限制的內容沒有 spec 可放，改記入 `deferred`，在摘要與結束回報中列出不會保存。
  理由：FR-005 的去處是 spec 的資料夾，不能為此建立 spec。
- **Alternatives considered**: 保留 `for_plan` 並只加一個旗標（無法表示列入 constitution 的項目，也無法檢查遺失）。

## R5 進度的 schema 升版，不轉換舊進度

- **Decision**: sdd-grill 升為 2、sdd-rebuild 升為 3；舊版進度走既有的處理（`unreadable`、`progress-outdated`），由維護者決定清除。
- **Rationale**: 舊進度沒有分類過的技術內容，自動轉換會讓已確認的摘要含有維護者沒看過的項目。進度是短期的本機檔，只有一位使用者。
- **注意**: 部署前先完成或放棄進行中的討論；寫進兩個 skill 的 README。
- **Alternatives considered**: 自動轉換並標為未分類（多一套只用一次的程式碼）。

## R6 以路徑把內容交給 plan 子 session

- **Decision**: 有 `plan-input.md` 時，plan 階段的 work brief 增加一節：先讀該檔，把所有項目連同 spec 路徑作為 `speckit-plan` 的輸入；
  限制 MUST 遵守，其他供參考；在 research.md 逐項寫下如何處理。沒有該檔時 brief 與現在完全相同。
- **Rationale**: `speckit-plan` 規定必須考慮使用者輸入，這是 Spec Kit 提供的入口。逐項紀錄讓維護者可以查證限制是否被遵守。
- **Alternatives considered**: 把內容嵌入 brief（格式與跳脫多一層，且接續時可能與檔案不同步）。
- 該檔列入受保護檔案：任何階段的子 session 改了它就是 `protected-changed`，避免以改限制的方式「遵守」限制。

## R7 限制做不到或有衝突

- **Decision**: 子 session 在呼叫 skill 之前先逐項對照 constitution 與 spec；衝突或之後發現做不到時，以 `failed`、kind `requirements` 回報，
  `reason` 寫出該項內容與原因，並刪除這個階段自己建立的 plan 文件（已 commit 的以新 commit 刪除）。沿用既有的失敗處理，後面的 spec 不開始。
- **Rationale**: 可行性屬於語意判斷，只有子 session 能做。`status` 以 plan.md 是否已填寫判斷進度，留下半成品會讓下次直接進入 tasks。
  plan 階段只在沒有 plan 時才開始，所以刪除的都是自己建立的檔案。
- 若半成品仍留下，R8 的檢查會擋住：它沒有套用紀錄。
- **Alternatives considered**: 新增失敗種類（維護者的處理方式與 `requirements` 相同，只需多提到 `plan-input.md`）。

## R8 判斷哪些項目還沒套用

- **Decision**: 在 `.specify/sdd-drive/plan-inputs.json` 為每份 spec 記錄兩組項目雜湊：plan 完成時的 `applied`，與維護者決定維持原樣的 `kept`。
  已有 plan 的 spec，目前項目中不屬於兩者的就是還沒套用；沒有紀錄等於兩組都是空的。
- **Rationale**: 逐項比對才能列出「哪些」（FR-013）；維持原樣後再新增一項時，只列新的那項（FR-014）。雜湊包含標籤，
  所以把偏好改成限制也算修改。只存雜湊，紀錄中沒有內容。
- 只刪除或重新排列項目不停止：FR-013 只涵蓋修改與新增，而且沒有漏掉限制的風險。
- plan 由維護者自己以 `/speckit-plan` 產生時沒有紀錄，會停一次；維護者確認後以 `keep-plan` 繼續。無法得知是否套用時寧可停一次（SC-005）。
- **為什麼是獨立檔案**: `state.json` 嚴格檢查欄位，加欄位會使既有紀錄無法讀取；`batches.json` 已有相同先例。
- **既有基準的 spec**: `state.json` 還不存在時，基準 spec 的現有項目視為已套用；第一次寫入 `state.json`（基準固定）時，
  若有項目就先寫入 `plan-inputs.json` 記下。換一台電腦後已完成的 spec 才不會全部停下，之後的修改與新增也會停止（FR-013）。
  基準 spec 都沒有項目時不建立該檔（FR-015）；所以 `state.json` 已存在而該檔不存在，表示當時沒有項目，現有項目都是之後新增的。
  先寫 `plan-inputs.json` 再寫 `state.json`：中途失敗時，不會只留下 `state.json` 而遺失基準的項目。
- **`clear`**: 保留可讀取的 `plan-inputs.json`，因為它記的是維護者的決定，不是失敗紀錄；無法讀取時才移除，之後可能再停一次。
- **Alternatives considered**: 比對 git 歷史的先後（rebase 與合併 commit 時不可靠，也不支援非 git 專案）；入庫的紀錄檔（腳本不 commit，
  會留下未提交的異動）；整檔雜湊（無法列出是哪一項）。

## R9 停止的位置與維護者的兩個選擇

- **Decision**: `status` 新增 `plan_inputs`，列出每份有未套用項目或檔案有問題的 spec；有任何一份時 `next.action` 是 `plan-input`，
  優先於 `run`、`resume` 與 `test`，低於 `wait` 與 `finalize`。`run` 與 `test` 因 `not-next` 而拒絕，不能繞過。
  - **維持原樣**：維護者明確表示後，主 session 執行 `keep-plan --spec <dir>`。
  - **重做 plan**：維護者自己刪除該 spec 的 `plan.md` 與 `tasks.md`（若有）並 commit，再輸入 `/sdd-drive`。
- **Rationale**: spec 規定不自行刪除既有 plan。要一併刪除 `tasks.md`，否則狀態判斷會跳過 tasks，沿用依舊設計產生的工作。
- 已完成的 spec 也檢查：FR-013 沒有排除它，而且修改限制後沒有任何回應等於沒被遵守。
- 有中斷留下的檔案時，`leftovers` 在 `plan-input` 時也要計算，否則會誤要求維護者提交子 session 的半成品。
- 停止不計為失敗。
- **Alternatives considered**: 只在輪到該 spec 時停止（較早知道比較好處理）；提供自動重做的指令（違反 FR-013）。

## R10 中斷的 plan 要接續，不能誤判

- **Decision**: 有 `plan-input.md`、plan 沒有套用紀錄、且最後一次 plan 是可接續的中斷時，該 spec 仍處於 plan 階段（`resume`），
  即使 plan.md 已填寫。沒有該檔的 spec 維持現有判斷（FR-015）。
- **Rationale**: 子 session 填寫 plan.md 後才中斷很常見，否則會被 R9 當成未套用而停下。
- 等待用量重置後自動接續前，非 plan 階段若出現未套用的項目，比照工作區改變而不接續（`skipped-changed`），下次 `status` 會說明。
- 子 session 回報完成且 plan 已填寫時就記錄 `applied`（使用該次開始時的項目），即使之後的檢查（例如未提交）不通過；項目確實已交給該 plan。

## R11 格式錯誤與機密

- **Decision**: 無法判讀的行、非 UTF-8、不是一般檔案或疑似機密，都使 `next.action` 成為 `plan-input` 並附 `problem` 的代碼與行號，不附內容；
  `keep-plan` 不接受這種檔案。
- **Rationale**: 手動加入的一行沒有標籤時，略過它等於遺失限制。說明文字可寫在標題或 HTML 註解中。

## R12 重生舊專案

- **Decision**: 進度新增 `technical`，每項有來源、去留（`carry`、`drop`）與 R4 的欄位。先問一題整體，再視回答逐項；沒有技術內容則不問。
  沿用的整個專案限制成為 `target.principles` 中的一項，這種原則可以沒有舊的來源項目。
- 舊專案的 `specs/<name>/plan-input.md` 也當作來源讀取，並檢查每一份都有被列入。
  理由：新流程產生的舊專案，技術內容就在這個檔案；不讀它會違反 SC-006。
- 舊的 plan.md 不讀：維持 012 的範圍，它是設計而不是維護者的限制。
- 舊 constitution 的技術原則不列入：它們本來就以原則項目逐項決定。
- 重複出現在多份舊 spec 的同一項合併成一項，記下全部來源，只問一次。
- 對應到新專案既有 spec 的功能不能接收技術內容，因為 FR-018 不修改既有 spec；要保留時放到 constitution 或其他要產生的功能。

## R13 spec 不含技術內容的檢查

- **Decision**: 不把技術內容傳給 `speckit-specify`，並告知技術內容另有去處、不要列出或標為留給 plan；產生後由 Claude 比對，移除任何技術內容。腳本不做關鍵字檢查。
- **Rationale**: 是否為技術內容取決於語意：以某個技術為主題的專案，同一個詞可能是需求。關鍵字清單會誤判。

## R14 實作時的決定

- **交付內容的紀錄**: 每次 plan 開始時收到的項目存在本機檔 `.specify/sdd-drive/plan-handover.json`，只保留目前這次執行的紀錄。
  理由：`watch` 是另一個程序，而 `plan-input.md` 之後可能改變；`state.json` 嚴格檢查欄位，`plan-inputs.json` 只存雜湊。
  它只供回報，無法讀取時欄位為 null，不阻擋流程。
- **`status` 與 `finalize` 也回報 `plan_input`**: 自動接續或中斷的 plan 由它們回報，缺少時不符合 FR-012。
- **plan 開始時移除舊的套用紀錄**: 重做的 plan 中斷或失敗而留下已填寫的 plan.md 時，舊紀錄會使它被誤認為已套用。
  固定基準時若這次執行就是該 spec 的 plan，同理不記下它的項目。
- **R10 的範圍**: 只在該 spec 的最後一次執行是 plan、且還沒有 tasks 時才視為等待接續。
  理由：很久以前的中斷之後，plan 可能已由維護者完成並往下進行，這時不可重新開始 plan。
- **自動接續前的檢查不分階段**: 任何 spec 出現需要處理的 `plan-input.md` 就不接續。`run` 本來就會拒絕這種狀態，
  而且 plan 階段的檔案有問題時接續會遺失限制。
- **`plan-input` 指令只寫入本批產生的 spec**: 記錄的資料夾在產生前就存在，或被兩個功能共用時不寫檔，避免動到既有的 spec（FR-018）。
- **舊的 `plan-input.md` 有任何一行被遮蔽就必須列為來源**: 被遮蔽的可能是註解的結尾，其後的項目會被當成註解而漏掉（SC-006）。
  沒有 `spec.md` 的資料夾中的 `plan-input.md` 也讀取，理由相同。
- **已被新專案 constitution 涵蓋的舊項目記為不沿用並說明原因**: 每項舊內容都要有交代；R4 的「不再記錄」只適用於新的討論。
