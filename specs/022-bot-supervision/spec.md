# Feature Specification: bot 監督 SDD 並完成 PR 與合併

**Feature Branch**: `022-bot-supervision`

**Created**: 2027-01-01

**Status**: Draft

**Input**: User description: "由 orca bot 監管我的 sdd 流程"、"我可以怎麼設計我的工作流程，包含 sdd 與 git"。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 交給 bot 後自動做到合併 (Priority: P1)

維護者確認 spec 後，把專案交給「Project Supervisor」。bot 依編號一份一份處理：派工、由 `sdd-drive` 驗收、開 PR、
等 CI 通過並合併，再做下一份。維護者只需要處理 bot 停下來詢問的事項。

**Why this priority**: 這是 bot 監督的核心價值，讓維護者不在場時工作仍能推進。

**Independent Test**: 把有兩份小型 spec 的測試專案交給 bot，確認兩份依序完成，各有一個以 `main` 為 base 的 PR 並已合併，且維護者的目錄沒有變化。

**Acceptance Scenarios**:

1. **Given** constitution 與 spec 還沒有進入 `main`，**When** 交給 bot，**Then** 先以獨立的 PR 把這些文件併入 `main`，才開始實作。
2. **Given** 有多份未完成的 spec，**When** bot 執行，**Then** 依編號一次做一份，前一份合併後才從最新的 `main` 開始下一份。
3. **Given** 一份 spec 已由 `sdd-drive` 判定完成，**When** bot 交付，**Then** push 該分支並開一個以 `main` 為 base 的 PR，附上測試結果與介入紀錄。
4. **Given** 合併門檻全部通過，**When** bot 檢查 PR，**Then** 自動合併並清理已合併的分支。
5. **Given** 維護者在自己的目錄有未提交的變更，**When** bot 執行，**Then** bot 在專用的工作目錄進行，維護者的目錄不受影響。

---

### User Story 2 - 該停的時候停下來 (Priority: P1)

遇到紅線事項時，bot 停下來等維護者，不自行決定，也不因為沒有回覆而繼續。

**Why this priority**: bot 有自動合併的權限，界線必須明確，否則錯誤會直接進入 `main`。

**Independent Test**: 分別製造每一種紅線情況且不回覆，確認超過 3 分鐘後 bot 仍在等待，且沒有合併。

**Acceptance Scenarios**:

1. **Given** 需要修改 spec 或 constitution 才能繼續，**When** 超過 3 分鐘沒有回覆，**Then** bot 仍然等待。
2. **Given** checklist 有未勾選的項目，或 `plan-input.md` 有尚未套用或無法判讀的項目，**When** 流程停止，**Then** bot 提醒維護者並一律等待。
3. **Given** PR 的任一項合併門檻沒有通過，**When** bot 檢查，**Then** 不合併。

---

### User Story 3 - 一般問題由 bot 處理並留下紀錄 (Priority: P2)

流程中斷、單純漏做或測試錯誤由 bot 直接處理。需要確認的事項先問維護者，3 分鐘沒有回覆就採用推薦答案。每次介入都留下紀錄。

**Why this priority**: 減少維護者被打斷的次數，同時讓每個決定都能事後檢查。

**Independent Test**: 製造一個漏做與一個需要確認的事項且不回覆，確認 bot 補做完成、採用推薦答案，且兩者都出現在回報中。

**Acceptance Scenarios**:

1. **Given** 對照檢查找到單純的漏做，**When** bot 介入，**Then** 直接安排補做並記錄。
2. **Given** 需要確認的非紅線事項，**When** bot 提問，**Then** 附上背景、選項與推薦答案；滿 3 分鐘沒有回覆就採用推薦答案並記錄。
3. **Given** 同一個卡點已自動修補 2 次仍失敗，**When** 再次失敗，**Then** 停下來等維護者。
4. **Given** bot 因沒有回覆而自行決定了需求取捨，**When** PR 完成，**Then** 保留 PR 等維護者確認，不自動合併。

---

### User Story 4 - 回報 (Priority: P2)

維護者只看回報就能掌握進度並做決定。

**Why this priority**: 維護者不在場時，回報是檢查 bot 行為的唯一方式。

**Independent Test**: 監督一個超過一小時的工作，確認每小時有一次總回報，結束時有結案回報，且沒有變化時不打擾維護者。

**Acceptance Scenarios**:

1. **Given** 監督進行中，**When** 滿一小時，**Then** 回報各 spec 進度、PR 與 CI 狀態、介入紀錄與待決定事項。
2. **Given** 全部 spec 已合併，**When** 結案，**Then** 回報 PR 清單、所有介入，以及自行裁量的決定與考慮過的其他選項，並停止追蹤。

### Edge Cases

- 維護者在 bot 介入後才回覆不同意見：目前的步驟告一段落後再調整。
- 同一步驟 30 分鐘沒有進展：標記為疑似卡住並檢查，不直接重新派工。
- 執行者消失而步驟未結束：確認執行者已停止後才放棄該步驟並重新派工。
- 維護者在監督期間自己改了 `main`：下一份 spec 從最新的 `main` 開始；進行中的 PR 有衝突時停下來等維護者。

## Requirements *(mandatory)*

### Functional Requirements

**流程**

- **FR-001**: bot MUST 依 `sdd-drive` 判定的下一步派工，且 MUST NOT 自行認定步驟或 spec 已完成。
- **FR-002**: spec MUST 依編號一次處理一份；前一份合併後才 MUST 開始下一份。
- **FR-003**: constitution 與 spec 等文件還沒有進入 `main` 時，MUST 先以獨立的 PR 併入，才能開始實作。
- **FR-004**: 每個專案 MUST 有一個長期保留的 bot 專用工作目錄；bot MUST NOT 更動維護者的工作目錄。
- **FR-005**: bot 的追蹤與介入紀錄 MUST NOT 寫入目標專案。

**git**

- **FR-006**: 每份 spec MUST 有自己的分支，從最新的 `main` 開始，並以一個以 `main` 為 base 的 PR 交付。
- **FR-007**: 只有 bot MUST 能 push 與合併；執行步驟的 agent 不得 push。
- **FR-008**: 全域 `CLAUDE.md` 的「只在我明確要求時才 push」MUST 加上例外：交給 bot 監督的專案，由 bot 依合併門檻 push 與合併。一般對話的規定不變。

**合併門檻**

- **FR-009**: bot MUST 在以下條件全部符合時才自動合併：
  1. 對照 spec 沒有漏項。
  2. 測試與所有平台的 CI 都通過。
  3. 沒有意外改動 constitution、既有 spec 或 Spec Kit 檔案，也沒有機密或除錯殘留。
  4. 沒有需要維護者親自驗收的阻斷事項，也不是缺乏測試保護的高風險改動。
  5. 過程中沒有 bot 自行決定的需求取捨或規格邊界。
- **FR-010**: 任一條件不符合時 MUST 保留 PR，並告知維護者原因。

**介入**

- **FR-011**: 流程中斷、單純漏做與明確的測試或工具錯誤，bot MUST 直接處理並記錄；同一個卡點最多 2 次。
- **FR-012**: 其他需要確認的事項，bot MUST 先提問並附推薦答案；滿 3 分鐘沒有回覆時採用推薦答案並記錄。
- **FR-013**: 以下紅線事項 MUST 一律等待維護者，不適用 3 分鐘規則：
  1. 維護者有未提交的改動會受影響。
  2. 保護檔被改動、分支分岔或疑似機密外洩。
  3. 需要修改 spec 或 constitution。
  4. checklist 有未勾選的項目。
  5. `plan-input.md` 有尚未套用或無法判讀的項目。
  6. 用量無法自動恢復，或連續失敗 2 次。

**回報**

- **FR-014**: 監督期間 MUST 每 3 分鐘檢查一次，沒有需要維護者處理的事項時 MUST NOT 打擾。
- **FR-015**: MUST 每小時總回報一次；全部完成後 MUST 結案回報並停止追蹤。
- **FR-016**: 每次介入 MUST 記錄問題、選項、作法與理由；自行裁量的決定 MUST 在結案回報附上考慮過的其他選項。
- **FR-017**: PR 與回報 MUST NOT 含機密、個人信箱或本機路徑。

**共通**

- **FR-018**: 本功能在 Windows 與 Linux MUST 有相同的行為；可自動驗證的部分 MUST 有在兩個平台的 CI 上通過的自動測試。

### Key Entities

- **監督工作**: 維護者交給 bot 的一個專案與其中未完成的 spec。
- **紅線事項**: 只有維護者能決定的情況。
- **介入紀錄**: bot 每次自行處理的問題、選項、作法與理由。
- **合併門檻**: PR 自動合併前必須全部符合的條件。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 沒有紅線事項時，從交給 bot 到全部 spec 合併，維護者需要輸入的次數為 0。
- **SC-002**: 合併門檻沒有全部通過而被合併的 PR 數為 0。
- **SC-003**: 遇到紅線事項而沒有等待維護者的次數為 0。
- **SC-004**: 不以 `main` 為 base，或疊在未合併分支上的 PR 數為 0。
- **SC-005**: 監督期間，維護者工作目錄的變更數為 0。
- **SC-006**: 結案回報中缺少的介入紀錄數為 0。

## Assumptions

- 依賴 `specs/019-sdd-drive-slim`、`specs/021-orca-bot-deploy` 與 `specs/002-global-claude-md`。
- 介入、回報與合併的規則沿用「project 監督者」現有的內容；新增的是 checklist 與 `plan-input.md` 列為紅線事項。
- 模型的選擇由後續功能處理；在那之前，bot 只使用 Claude。
- 不同專案能否同時監督不在本功能範圍內，維持現有行為。
