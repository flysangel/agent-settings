# Feature Specification: 其餘 SDD skill 可在 agy 使用

**Feature Branch**: `020-sdd-skills-agy`

**Created**: 2027-01-01

**Status**: Draft

**Input**: User description: agy 的用途範圍「與 Claude 完全對等」。本 spec 處理其中的 SDD skill。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 只用 agy 完成 SDD (Priority: P1)

Claude 不能使用時，維護者從 agy 導入 Spec Kit、談定需求、產生 spec 並做到完成，過程中不需要 Claude。

**Why this priority**: 這是「完全對等」的意義，也讓維護者在其中一家不能用時仍能工作。

**Independent Test**: 在只能使用 agy 的環境，從空的專案開始完成一份小型 spec，確認全程沒有使用 Claude，
且產生的文件符合 Spec Kit 的規範。

**Acceptance Scenarios**:

1. **Given** 已安裝本專案的 agy，**When** 查看可用的 skill，**Then** 五個 SDD skill 都在。
2. **Given** 維護者在 agy 執行 `/sdd-grill`，**When** 討論需求，**Then** 一次只問一題並附建議選項，確認摘要之前不寫入 constitution 與 spec。
3. **Given** 維護者確認了摘要，**When** 產生文件，**Then** 由 Spec Kit 官方的 skill 產生，結果通過與在 Claude 執行時相同的檢查。
4. **Given** 已確認的 spec，**When** 在 agy 執行 `/sdd-drive`，**Then** 由 agy 的 subagent 完成各步驟，直到 spec 完成。

---

### User Story 2 - 在兩家之間接續 (Priority: P2)

維護者在 Claude 談到一半，改從 agy 繼續，或反過來。已經決定的事項不需要重新回答。

**Why this priority**: 其中一家用量不足時最需要換到另一家。

**Independent Test**: 在一家進行 `/sdd-grill` 到一半後離開，從另一家執行，確認顯示先前的決定並從中斷處繼續。

**Acceptance Scenarios**:

1. **Given** 在 Claude 儲存的討論進度，**When** 在 agy 執行同一個 skill，**Then** 從中斷處接續。
2. **Given** 在 agy 完成的步驟，**When** 在 Claude 執行 `/sdd-drive`，**Then** 已完成的步驟不重做。

---

### User Story 3 - 只由維護者啟動 (Priority: P2)

`/sdd-init`、`/sdd-update`、`/sdd-rebuild` 與 `/sdd-drive` 會大量改動專案或消耗用量，只在維護者要求時執行。

**Why this priority**: 誤啟動會改動專案或消耗大量用量。

**Independent Test**: 在 agy 提出與這些 skill 相關但沒有要求執行的問題，確認沒有啟動。

**Acceptance Scenarios**:

1. **Given** 維護者沒有要求執行，**When** agy 認為某個 skill 適用，**Then** 先向維護者確認，不直接執行。
2. **Given** 在 Claude 使用，**When** 維護者沒有輸入指令，**Then** 與現在相同，不會被啟動。

---

### User Story 4 - 產生 spec 後選擇下一步 (Priority: P3)

`/sdd-grill` 或 `/sdd-rebuild` 完成後，回報列出兩種下一步：自己執行 `/sdd-drive`，或交給 Orca bot 監督。

**Why this priority**: 讓維護者知道有 bot 可用，但不影響文件的產生。

**Independent Test**: 完成一次 `/sdd-grill`，確認回報列出兩種下一步，且沒有自行開始其中任何一種。

**Acceptance Scenarios**:

1. **Given** spec 產生完成，**When** skill 回報，**Then** 列出兩種下一步，並由維護者決定。

### Edge Cases

- agy 沒有提供選項式提問，或提問失敗：改用文字提問，仍然一次一題並附建議。
- 專案只導入過 Claude 的 Spec Kit：在 agy 執行時停止，請維護者執行 `/sdd-update` 補上。
- 兩家同時對同一個專案執行 `/sdd-drive`：後開始的一方被拒絕，並顯示由誰佔用。

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `/sdd-init`、`/sdd-update`、`/sdd-grill`、`/sdd-rebuild` 與 `/sdd-drive` MUST 都能在 agy 使用。
- **FR-002**: 這些 skill 在兩家的提問方式、確認時機、產生的文件與停止條件 MUST 一致。
- **FR-003**: constitution、spec、plan 與 tasks MUST 由 Spec Kit 官方的 skill 產生，不論在哪一家執行。
- **FR-004**: 討論進度與步驟紀錄 MUST 能在兩家之間接續。
- **FR-005**: 在 Claude MUST 維持現有的限制：只能由維護者輸入的 skill 不會自行啟動。
- **FR-006**: 在 agy 無法限制啟動方式時，skill MUST 先確認是維護者要求的，才能執行。
- **FR-007**: 沒有選項式提問可用時，MUST 改用文字提問，仍然一次一題並附建議。
- **FR-008**: 專案缺少 agy 所需的 Spec Kit 檔案時，MUST 停止並請維護者執行 `/sdd-update`，MUST NOT 自行補上。
- **FR-009**: `/sdd-grill` 與 `/sdd-rebuild` 完成後 MUST 列出 `/sdd-drive` 與交給 Orca bot 監督兩種下一步，且 MUST NOT 自行開始。
- **FR-010**: 本功能在 Windows 與 Linux MUST 有相同的行為，且 MUST 有在兩個平台的 CI 上通過的自動測試。
- **FR-011**: 修改的 skill 文件 MUST 維持英文，其繁體中文 README MUST 更新以說明在兩家的用法。

### Key Entities

- **SDD skill**: 本專案提供的五個 skill，包裝 Spec Kit 的導入、更新、討論、重建與執行。
- **討論進度**: `/sdd-grill` 與 `/sdd-rebuild` 儲存的決定，中斷後用來接續。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 只能在其中一家使用的 SDD skill 數量為 0。
- **SC-002**: 只使用 agy 時，能從空的專案完成一份 spec，需要 Claude 的步驟數為 0。
- **SC-003**: 換到另一家接續時，需要重新回答的已決定問題數為 0。
- **SC-004**: 在 agy 產生的文件，未通過與 Claude 相同檢查的數量為 0。
- **SC-005**: 在驗收測試中，維護者沒有要求而自行啟動的次數為 0。

## Assumptions

- 依賴 `specs/017-agy-settings`、`specs/018-speckit-dual-agents`、`specs/019-sdd-drive-slim`、`specs/005-sdd-grill`
  與 `specs/012-rebuild-from-specs`；沒有提到的行為維持它們的規定。
- 在 agy 只能以 skill 的規則限制啟動方式，保證程度低於 Claude；這是已知的差異。
- 交給 Orca bot 監督的流程由後續功能提供；沒有 Orca 時，維護者選擇 `/sdd-drive`。
