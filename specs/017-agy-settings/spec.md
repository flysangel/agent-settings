# Feature Specification: agy 的全域設定與部署

**Feature Branch**: `017-agy-settings`

**Created**: 2027-01-01

**Status**: Draft

**Input**: User description: "同時要把 agy 的目錄也要設計"，範圍為「與 Claude 完全對等」。本 spec 處理其中的個人偏好、push 攔截與部署。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - agy 套用相同的個人偏好 (Priority: P1)

維護者安裝或更新 agent-settings 後，直接開啟 agy 工作。agy 依照與 Claude 相同的個人偏好回覆與操作，
例如使用繁體中文、依相同規則 commit。

**Why this priority**: 這是 agy 與 Claude 對等的基礎；沒有它，同一件工作換一家執行就會得到不同的做法。

**Independent Test**: 安裝後在 agy 以英文提問，確認以繁體中文回覆；比對兩家套用的偏好項目，確認沒有缺少。

**Acceptance Scenarios**:

1. **Given** 已安裝 agy 的機器，**When** 執行安裝，**Then** 維護者的共用偏好部署到 agy，在所有專案都生效。
2. **Given** 維護者修改了共用偏好，**When** 執行更新，**Then** Claude 與 agy 都套用修改後的內容。
3. **Given** agy 已有維護者自己的全域設定，**When** 執行安裝，**Then** 那些設定沒有被更動，且仍然有效。

---

### User Story 2 - 攔截 agy worker 的 push (Priority: P2)

agy 被派去執行一個工作步驟。即使它嘗試 push，也會被擋下，遠端不會有變化。

**Why this priority**: constitution 原則 VIII 規定執行步驟的 agent 不得 push；只靠文字規定時，違反後才會被發現。

**Independent Test**: 讓 agy 以 worker 身分嘗試 push 到測試用的遠端，確認被擋下、遠端沒有變化，且 agy 收到原因。

**Acceptance Scenarios**:

1. **Given** agy 以 worker 身分執行工作，**When** 它嘗試 push，**Then** push 被攔截，並告知原因。
2. **Given** 維護者直接使用 agy 並明確要求 push，**When** agy 執行 push，**Then** 不被攔截。

---

### User Story 3 - 更新與移除 (Priority: P3)

維護者更新或移除 agent-settings 時，agy 的部分與 Claude 的部分一起處理。

**Why this priority**: 安裝後才會用到，但沒有它就會留下無法清理的檔案。

**Independent Test**: 安裝後執行移除，確認本專案部署到 agy 的檔案都已刪除，agy 原有的設定與安裝前相同。

**Acceptance Scenarios**:

1. **Given** 已部署的 agy 設定，**When** 執行移除，**Then** 只刪除本專案部署的檔案。
2. **Given** 已部署的檔案被維護者改過，**When** 執行更新，**Then** 列出衝突並停止，不寫入任何檔案。

### Edge Cases

- 沒有安裝 agy：略過 agy 的部分並說明原因，其他部分照常部署。
- 安裝本專案之後才安裝 agy：再執行一次更新就會補上 agy 的部分。
- 目標位置已有不是本專案建立的同名檔案：停止並回報，不寫入任何檔案。
- 攔截本身發生錯誤而沒有擋下 push：由 `sdd-drive` 在驗收時發現並判為失敗，不會被當成完成。

## Requirements *(mandatory)*

### Functional Requirements

**偏好**

- **FR-001**: 安裝與更新 MUST 把維護者的共用偏好部署到 agy，且在所有專案生效。
- **FR-002**: agy 與 Claude 套用的共用偏好 MUST 相同；只適用於其中一家的內容 MUST 標明。
- **FR-003**: 本功能 MUST NOT 修改或刪除 agy 既有的全域檔案。

**push**

- **FR-004**: agy 以 worker 身分執行時，push MUST 被攔截，並 MUST 告知原因。
- **FR-005**: 維護者直接使用 agy 並明確要求 push 時，MUST NOT 攔截。
- **FR-006**: 攔截 MUST NOT 被當成唯一的防線；是否發生 push 仍由驗收判定。

**部署**

- **FR-007**: agy 部分的安裝、更新、衝突、備份與移除 MUST 與 Claude 部分遵守相同的規則。
- **FR-008**: 任一部分有衝突時 MUST 停止，且 MUST NOT 寫入任何部分的檔案。
- **FR-009**: 沒有安裝 agy 時 MUST 略過 agy 的部分、說明原因，並完成其他部分。
- **FR-010**: 重複執行 MUST 得到相同結果。

**共通**

- **FR-011**: 本功能在 Windows 與 Linux MUST 有相同的行為，且 MUST 有在兩個平台的 CI 上通過的自動測試。

### Key Entities

- **共用偏好**: 維護者對溝通、git 與規格驅動開發的規則，兩家都適用。
- **worker**: 被派去執行一個工作步驟的 agent，與維護者直接對話的 agent 不同。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Claude 有而 agy 沒有套用的共用偏好數量為 0。
- **SC-002**: 安裝、更新與移除後，agy 原有全域設定的差異數為 0。
- **SC-003**: 在驗收測試中，agy worker 成功 push 的次數為 0。
- **SC-004**: 維護者以同一個指令完成兩家的安裝或更新，不需要額外步驟。

## Assumptions

- 依賴 `specs/016-rename-agent-settings`。
- 維護者自行安裝並登入 agy，本功能不代為安裝。
- SDD skill 在 agy 的使用由後續功能處理，不在本功能範圍內。
- FR-004 的攔截以指令文字判斷，涵蓋範圍是 `contracts/push-guard.md`「判斷 push」列出的寫法，以及已有自動測試的引號寫法。
  其他寫法由 `sdd-drive` 在驗收時發現並判為失敗，不視為 FR-004 的缺漏。
