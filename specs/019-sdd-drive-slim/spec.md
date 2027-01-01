# Feature Specification: sdd-drive 瘦身為判定與驗收

**Feature Branch**: `019-sdd-drive-slim`

**Created**: 2027-01-01

**Status**: Draft

**Input**: User description: "sdd skill 有無需要調整或修改，將用新的架構一起評估"、"sdd-drive 瘦身"。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 同一套判定與驗收，換誰執行都一樣 (Priority: P1)

維護者輸入 `/sdd-drive`，或由 Orca bot 監督。`sdd-drive` 說明下一步是什麼、登記開始並給出工作說明；執行者做完後，
由 `sdd-drive` 驗收並親自執行測試。執行者可以是 Claude 的 subagent、agy 的 subagent 或 Orca bot 派出的 worker，標準完全相同。

**Why this priority**: 這是 Orca bot 與 agy 能參與 SDD 流程的前提，也是瘦身的核心。

**Independent Test**: 對一份 spec，分別由不同的執行者完成各步驟，確認每一步的判定、驗收與完成條件相同；
再讓執行者謊報完成，確認被判為失敗。

**Acceptance Scenarios**:

1. **Given** 一份還沒有 plan 的 spec，**When** 查詢下一步，**Then** 得到 plan，且結果只依專案內的檔案與紀錄決定。
2. **Given** 下一步已知，**When** 登記開始，**Then** 切換到該 spec 的分支，記錄執行的 agent、模型與理由，並提供工作說明。
3. **Given** 執行者宣稱完成但任務沒有全部勾選，**When** 驗收，**Then** 判為失敗並說明哪裡不符。
4. **Given** 執行者改動了 constitution、任一份 spec 或任一家的 Spec Kit 檔案，**When** 驗收，**Then** 判為失敗並列出檔案。
5. **Given** 執行期間發生 push，**When** 驗收，**Then** 判為失敗。
6. **Given** 任務全部完成，**When** 進入測試，**Then** 由 `sdd-drive` 親自執行測試，不採信執行者的說法。

---

### User Story 2 - 不用 Orca 也能做完 (Priority: P1)

維護者沒有使用 Orca，直接輸入 `/sdd-drive`。主 session 依序派自己的 subagent 執行每個步驟，直到全部 spec 完成或需要停止。

**Why this priority**: constitution 原則 VIII 規定沒有 Orca 時仍能單獨做完。

**Independent Test**: 在沒有 Orca 的環境，對兩份小型 spec 執行一次 `/sdd-drive`，確認兩份都完成，且過程只使用啟動它的那一家。

**Acceptance Scenarios**:

1. **Given** 有兩份未完成的 spec，**When** 輸入一次 `/sdd-drive`，**Then** 依編號做完兩份，不需要再次輸入。
2. **Given** 執行到一半關閉終端機，**When** 再次輸入 `/sdd-drive`，**Then** 從檔案狀態接續，已完成的步驟不重做。
3. **Given** 某個步驟失敗，**When** 流程回報，**Then** 停止整個流程，不開始後面的步驟或 spec。

---

### User Story 3 - 未結束的步驟不會被重複執行 (Priority: P2)

派出的執行者消失，或 Orca 關閉，步驟停在「已開始、未結束」。`sdd-drive` 保持佔用，直到 bot 或維護者明確結束或放棄它。

**Why this priority**: `sdd-drive` 無法得知執行者是否仍在改檔案；重複開始會讓兩個執行者同時改同一份程式。

**Independent Test**: 登記開始後不回報，確認無法開始任何新步驟；放棄後確認可以重新開始，失敗次數沒有增加，變更也還在。

**Acceptance Scenarios**:

1. **Given** 有未結束的步驟，**When** 嘗試開始任何步驟，**Then** 被拒絕，並顯示由誰、何時開始。
2. **Given** 有未結束的步驟，**When** 明確放棄，**Then** 可以重新開始，且不計為失敗。
3. **Given** 放棄時有未提交的變更，**When** 查詢狀態，**Then** 變更保留在原處並被列出。

---

### User Story 4 - 平行執行任務 (Priority: P3)

implement 時，標 `[P]` 且不改同一檔案的任務同時執行，縮短時間。

**Why this priority**: 已有的能力，只簡化數量的決定方式。

**Independent Test**: 對一份有 6 個可平行任務的 spec 執行 implement，確認同時執行的數量不超過 5，且改同一檔案的任務沒有同時執行。

**Acceptance Scenarios**:

1. **Given** 有 6 個可平行的任務，**When** 執行 implement，**Then** 同時執行的任務最多 5 個。
2. **Given** 執行 implement 的 agent 不能分派任務，**When** 執行，**Then** 改為依序執行，結果相同。

### Edge Cases

- 沒有登記開始就回報結束：拒絕。
- 對照檢查找到漏做：附加為未勾選的任務，下一步回到 implement，之後重新測試與檢查。
- `plan-input.md` 有尚未套用的項目，或 checklist 有未勾選的項目：依既有規則停止，由維護者決定，不計為失敗。
- 開始前有未提交的變更：不開始，也不捨棄或代為提交。
- 遇到用量上限：該步驟視為未結束；沒有自動接續，由維護者或 bot 決定。

## Requirements *(mandatory)*

### Functional Requirements

**定位**

- **FR-001**: `sdd-drive` MUST 只負責判定下一步、登記步驟、提供工作說明、驗收與執行測試。
- **FR-002**: `sdd-drive` MUST NOT 自行啟動模型。
- **FR-003**: Claude 的 subagent、agy 的 subagent 與 Orca bot 的 worker MUST 使用同一套介面與相同的驗收標準。

**步驟**

- **FR-004**: 下一步 MUST 依專案內的檔案與紀錄判定，順序是 plan、tasks、implement、測試、對照檢查。
- **FR-005**: 登記開始時 MUST 切換到與該 spec 同名的分支，並提供該步驟的工作說明。
- **FR-006**: 每個步驟 MUST 記錄執行的 agent、模型與選擇理由。
- **FR-007**: 測試 MUST 由 `sdd-drive` 親自執行。

**驗收**

- **FR-008**: 執行者宣稱完成但檔案狀態不符時，MUST 判為失敗並說明原因。
- **FR-009**: constitution、任一份 spec、`plan-input.md`、checklist 或兩家的 Spec Kit 檔案被執行者改動時，MUST 判為失敗。
- **FR-010**: 步驟期間發生 push，或結束時有未提交的變更，MUST 判為失敗。
- **FR-011**: 任務全部完成、測試通過且對照檢查沒有找到漏做時，才 MUST 判定 spec 完成；既有基準的認定維持 008 的規定。
- **FR-012**: 步驟失敗時 MUST 停止，MUST NOT 開始後面的步驟或 spec。

**未結束的步驟**

- **FR-013**: 有未結束的步驟時 MUST 拒絕開始任何新步驟，並顯示由誰、何時開始。
- **FR-014**: 沒有登記開始的步驟 MUST 拒絕回報結束。
- **FR-015**: 維護者與 bot MUST 能明確放棄未結束的步驟；放棄 MUST NOT 計為失敗，且 MUST 保留未提交的變更。

**單獨使用**

- **FR-016**: 從 Claude 啟動時 MUST 全程使用 Claude，從 agy 啟動時 MUST 全程使用 agy。
- **FR-017**: 維護者輸入一次 MUST 依編號處理所有未完成的 spec，直到完成或需要停止。

**平行執行**

- **FR-018**: 標 `[P]` 且不改同一檔案的任務 MAY 同時執行，同時執行的數量 MUST NOT 超過 5。
- **FR-019**: 平行任務 MUST 由執行 implement 的 agent 分派；不能分派時 MUST 改為依序執行。

**移除**

- **FR-020**: MUST 移除自行啟動子 session、背景等待、用量上限後自動接續、依用量決定平行數量與逐批紀錄。

**共通**

- **FR-021**: 本功能在 Windows 與 Linux MUST 有相同的行為，且 MUST 有在兩個平台的 CI 上通過的自動測試。

### Key Entities

- **步驟**: plan、tasks、implement、測試或對照檢查其中之一，屬於某一份 spec。
- **執行者**: 完成一個步驟的 agent，不負責判定結果。
- **工作說明**: 交給執行者的目標、限制與不得改動的內容。
- **步驟紀錄**: 步驟由誰、何時、以什麼模型與理由執行，以及結果。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 同一個步驟的結果，因執行者不同而得到不同判定的次數為 0。
- **SC-002**: 執行者謊報完成而被判定通過的次數為 0。
- **SC-003**: 兩個執行者同時處理同一個專案的次數為 0。
- **SC-004**: 中斷後接續時，重做的已完成步驟數為 0。
- **SC-005**: 放棄步驟後遺失的未提交變更數為 0。
- **SC-006**: 維護者輸入一次就能處理所有未完成的 spec，不需要逐份輸入。

## Assumptions

- 依賴 `specs/008-sdd-drive`、`specs/009-sdd-drive-parallel-tasks`、`specs/014-tech-placement` 與 `specs/015-document-checks`；
  沒有提到的行為維持它們的規定。
- 本功能取代 008 與 009 中關於自行啟動子 session、背景等待、自動接續、依用量決定平行數量與逐批紀錄的需求。
  015 中「自動接續不重新停止」因此不再適用。
- 移除自動接續的依據：3 個專案的 81 次步驟中只碰到 1 次用量上限，自動接續沒有成功過。
- 無人值守由 Orca bot 負責，不在本功能範圍內。
- 在 agy 上提供 `/sdd-drive` 由後續功能處理，本功能只確保介面不限於某一家。
- 以舊版做到一半的專案，沿用既有的測試與對照檢查紀錄，已完成的 spec 不需要重做；執行中的舊 session 紀錄不沿用。
