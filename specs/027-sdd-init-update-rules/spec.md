# Feature Specification: sdd-init 與 sdd-update 改為純規則

**Feature Branch**: `027-sdd-init-update-rules`

**Created**: 2027-01-02

**Status**: Draft

**Input**: User description: "以過度設計的角度檢視 agent-settings 現有的所有規格與實作並重新設計，去除 AI 產生的過度複雜與重複造輪。出發點只是希望透過專案來管理自己的 skill。" 本 spec 處理其中 Spec Kit 的導入與更新。

本功能依賴 `specs/003-sdd-init`、`specs/004-sdd-update` 與 `specs/018-speckit-dual-agents`，並取代它們之中與本 spec 不同的行為。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 在專案導入 Spec Kit，兩家都能用 (Priority: P1)

維護者在一個專案輸入 `/sdd-init`，agent 依規則以 Spec Kit 官方工具把 Spec Kit 導入專案，Claude 與 agy 兩家都能使用。導入的檔案全部由官方工具產生。

**Why this priority**: 沒有導入就無法進行後續任何 SDD 步驟。

**Independent Test**: 在沒有 Spec Kit 的專案執行 `/sdd-init`，確認 Claude 與 agy 都能使用 Spec Kit 的指令。

**Acceptance Scenarios**:

1. **Given** 專案沒有 Spec Kit 且工作區沒有未提交的變更，**When** 維護者輸入 `/sdd-init`，**Then** Spec Kit 由官方工具導入，Claude 與 agy 兩家都能使用。
2. **Given** 專案在其中一個平台導入，**When** 在另一個平台取得同一個專案，**Then** 不需要重新導入就能使用。
3. **Given** 工作區有未提交的變更，**When** 維護者輸入 `/sdd-init`，**Then** agent 停止並請維護者先提交或處理這些變更。
4. **Given** 導入完成，**When** 維護者查看結果，**Then** agent 列出變動的檔案，由維護者檢視後自行提交。

---

### User Story 2 - 更新 Spec Kit，保留自己的修改 (Priority: P1)

維護者輸入 `/sdd-update`，agent 依規則以官方工具把專案內的 Spec Kit 更新到最新穩定版。更新前後的差異由 git 呈現，維護者自己決定哪些修改要保留。constitution 與 `specs/` 不因更新而改動。

**Why this priority**: 專案要能持續跟上 Spec Kit，且維護者的內容不能因更新而遺失。

**Independent Test**: 在已導入舊版的專案修改一個 Spec Kit 的檔案並提交，執行 `/sdd-update`，確認能從 git 的差異看到該檔案的新舊內容，且 constitution 與 `specs/` 沒有變動。

**Acceptance Scenarios**:

1. **Given** 專案已導入 Spec Kit 且工作區沒有未提交的變更，**When** 維護者輸入 `/sdd-update`，**Then** Spec Kit 的檔案由官方工具更新到最新穩定版。
2. **Given** 更新完成，**When** 維護者查看結果，**Then** agent 以 git 列出每個變動的檔案，並指出哪些是維護者先前改過的。
3. **Given** 維護者改過的檔案被更新覆蓋，**When** 維護者想保留自己的修改，**Then** 可以從 git 的差異取回，agent 不替維護者決定。
4. **Given** 更新完成，**When** 比對 constitution 與 `specs/`，**Then** 它們與更新前相同。
5. **Given** 專案原本只有其中一家的 Spec Kit，**When** 維護者輸入 `/sdd-update`，**Then** 另一家的也補上。
6. **Given** 工作區有未提交的變更，**When** 維護者輸入 `/sdd-update`，**Then** agent 停止並請維護者先提交或處理這些變更。

---

### Edge Cases

- 專案不是版本控制的 repository：agent 停止並請維護者先建立，不代為建立或提交。
- 官方工具無法取得或執行失敗：agent 回報官方工具的訊息並停止；工作區的變更由維護者以 git 還原。
- 維護者想移除 Spec Kit：沒有移除功能，以 git 還原或自行刪除。
- 更新後 constitution 或 `specs/` 出現變動：agent 指出這些檔案並提醒維護者還原，不自行處理。

## Requirements *(mandatory)*

### Functional Requirements

**形式**

- **FR-001**: `/sdd-init` 與 `/sdd-update` MUST 各是一份規則文件，MUST NOT 含本專案自己的程式。
- **FR-002**: 導入與更新 MUST 以 Spec Kit 官方工具進行；skill MUST NOT 手寫或修改 Spec Kit 的檔案。
- **FR-003**: 導入與更新 MUST 涵蓋 Claude 與 agy 兩家。

**保護修改**

- **FR-004**: 工作區有未提交的變更時，MUST 停止並請維護者先處理，MUST NOT 開始導入或更新。
- **FR-005**: 完成後 MUST 以 git 列出變動的檔案，由維護者決定保留哪些修改；agent MUST NOT 代為提交或還原。
- **FR-006**: constitution 與 `specs/` MUST NOT 因更新而改動；發現變動時 MUST 指出並提醒維護者。

**取消的功能**

- **FR-007**: MUST NOT 提供移除 Spec Kit 的功能。
- **FR-008**: MUST NOT 記錄自己建立了哪些檔案，也 MUST NOT 把改過的檔案另存新版副本。
- **FR-009**: MUST NOT 代為建立 repository 或初始 commit。

**跨平台與兩家對等**

- **FR-010**: 任一平台導入的專案在另一個平台 MUST 不需要重新導入就能使用。
- **FR-011**: 本功能在 Windows 與 Linux MUST 有相同的行為，在 Claude 與 agy MUST 都能使用。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 導入或更新後，不是由官方工具產生的 Spec Kit 檔案數量為 0。
- **SC-002**: 更新後 constitution 與 `specs/` 被改動的檔案數量為 0。
- **SC-003**: 維護者先前提交的修改，更新後無法從 git 取回的數量為 0。
- **SC-004**: 這兩個 skill 內本專案自己的程式行數為 0。
- **SC-005**: 在一個平台導入後，另一個平台需要額外步驟才能使用的專案數量為 0。

## Assumptions

- 目標專案使用 git；還原與比對都由 git 提供，所以不需要移除功能、檔案紀錄與新版副本。
- 要求乾淨的工作區，是為了讓導入或更新造成的變動能與維護者自己的變動分開檢視。
- 全域 `CLAUDE.md` 中 `/sdd-init` 與 `/sdd-update` 的說明不需要修改。
