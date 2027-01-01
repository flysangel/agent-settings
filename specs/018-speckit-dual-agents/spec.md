# Feature Specification: Spec Kit 同時導入 Claude 與 agy

**Feature Branch**: `018-speckit-dual-agents`

**Created**: 2027-01-01

**Status**: Draft

**Input**: User description: "sdd 必須符合 speckit 規範"，並與 Claude 及 agy「完全對等」。本 spec 處理其中 Spec Kit 的導入、更新與移除。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 導入一次，兩家都能用 (Priority: P1)

維護者在專案執行一次 `/sdd-init`。之後不論從 Claude 或 agy 開啟這個專案，都能使用 Spec Kit 官方的 skill。

**Why this priority**: constitution 原則 VIII 規定兩家都要依 Spec Kit 官方的 skill 進行；agy 找不到這些 skill 時，後續功能都無法成立。

**Independent Test**: 在空的專案執行 `/sdd-init`，分別從兩家查看可用的 skill，確認 Spec Kit 的每個 skill 在兩家都存在。

**Acceptance Scenarios**:

1. **Given** 還沒有導入的專案，**When** 執行 `/sdd-init`，**Then** 兩家都能使用同一版本 Spec Kit 的全部 skill。
2. **Given** 導入完成，**When** 比對檔案來源，**Then** 兩家的 Spec Kit 檔案都由官方工具產生，沒有手寫或修改的內容。
3. **Given** 已經導入兩家的專案，**When** 再次執行 `/sdd-init`，**Then** 沒有任何異動。
4. **Given** 在一個平台導入並提交的專案，**When** 在另一個平台取得，**Then** 兩家都能直接使用，不需要重新導入。

---

### User Story 2 - 更新時補上 agy (Priority: P1)

維護者有一些只導入過 Claude 的專案。執行 `/sdd-update` 後，agy 也能使用，兩家維持在同一版本。

**Why this priority**: 維護者現有的專案都屬於這種情況。

**Independent Test**: 在只導入過 Claude 的專案執行 `/sdd-update`，確認 agy 的 skill 已補上、兩家版本相同，且 constitution 與 specs 沒有改變。

**Acceptance Scenarios**:

1. **Given** 只導入過 Claude 的專案，**When** 執行 `/sdd-update`，**Then** 補上 agy 的部分並回報新增的檔案。
2. **Given** 只導入過 Claude 且已是最新版的專案，**When** 執行 `/sdd-update`，**Then** 仍然補上 agy 的部分。
3. **Given** 兩家都已導入且有新版，**When** 執行 `/sdd-update`，**Then** 兩家一起更新到同一版本。
4. **Given** 維護者改過其中一家的檔案，**When** 執行 `/sdd-update`，**Then** 該檔案保留不動，並依既有規則提供新版內容供比對。

---

### User Story 3 - 一併移除 (Priority: P3)

維護者執行 `/sdd-init remove` 時，兩家的 Spec Kit 檔案一起移除，改過的檔案保留。

**Why this priority**: 較少使用，但缺少時會在專案留下無法清理的檔案。

**Independent Test**: 導入兩家後改動其中一個檔案再移除，確認只留下改過的檔案與 specs。

**Acceptance Scenarios**:

1. **Given** 導入兩家且檔案沒有改過，**When** 移除，**Then** 兩家由本專案導入的檔案都被刪除。
2. **Given** 其中有維護者改過的檔案，**When** 移除，**Then** 該檔案保留並列在回報中。

### Edge Cases

- 專案中已有維護者自己的 agy skill：不覆蓋、不刪除；同名時依既有規則略過或停止並回報。
- 補上 agy 的途中失敗：不留下只有一部分的導入，且原本 Claude 的部分仍可使用。
- 未來版本的 Spec Kit 使兩家的檔案互相衝突或拒絕並存：停止並回報，不改動專案。
- 機器沒有安裝 agy：專案仍然導入兩家，讓專案在其他機器也能使用。

## Requirements *(mandatory)*

### Functional Requirements

**導入**

- **FR-001**: `/sdd-init` MUST 一次導入 Claude 與 agy，且兩家 MUST 使用同一版本的 Spec Kit。
- **FR-002**: 兩家的 Spec Kit 檔案 MUST 都由 Spec Kit 官方工具產生，MUST NOT 手寫或修改。
- **FR-003**: 導入 MUST NOT 覆蓋既有檔案，且重複執行 MUST 得到相同結果。
- **FR-004**: 機器沒有安裝 agy 時，MUST 仍然導入兩家。

**更新與移除**

- **FR-005**: `/sdd-update` MUST 一起更新兩家。
- **FR-006**: 只導入過 Claude 的專案執行 `/sdd-update` 時，MUST 補上 agy，即使 Spec Kit 已是最新版。
- **FR-007**: 維護者改過的檔案 MUST 在更新與移除時保留，並在回報中列出。
- **FR-008**: 更新 MUST NOT 更動 constitution 與 `specs/`。
- **FR-009**: 移除 MUST 一併處理兩家，且只刪除由本專案導入、沒有被改過的檔案。

**失敗**

- **FR-010**: Spec Kit 的版本使兩家無法並存時，MUST 停止並回報原因，且 MUST NOT 改動專案。
- **FR-011**: 中途失敗時 MUST NOT 留下只有一部分的導入。

**共通**

- **FR-012**: 本功能在 Windows 與 Linux MUST 有相同的行為，且 MUST 有在兩個平台的 CI 上通過的自動測試。

### Key Entities

- **導入紀錄**: 記載哪些檔案由本專案導入，以及屬於哪一家。
- **Spec Kit 官方 skill**: 由 Spec Kit 官方工具產生、執行每個步驟的 skill。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 導入或更新後，只有其中一家可用的 Spec Kit skill 數量為 0。
- **SC-002**: 兩家的 Spec Kit 版本不一致的專案數為 0。
- **SC-003**: 維護者只需一個指令，就能讓只導入過 Claude 的專案支援 agy。
- **SC-004**: 更新與移除後，遺失的維護者修改數為 0。

## Assumptions

- 依賴 `specs/016-rename-agent-settings`、`specs/003-sdd-init`、`specs/004-sdd-update` 與 `specs/013-sdd-init-git`；沒有提到的行為維持它們的規定。
- **刻意與 Spec Kit 不同**：Spec Kit 沒有把 Claude 與 agy 的並存標為安全，預設會拒絕。本專案仍要求並存，
  理由是兩家必須對等，而且兩家的檔案放在不同位置、不會互相覆蓋。
- 兩家的 Spec Kit 檔案都提交到專案中，與現有 Claude 的做法相同。
