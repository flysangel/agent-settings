# Feature Specification: Orca bot 入庫並部署

**Feature Branch**: `021-orca-bot-deploy`

**Created**: 2027-01-01

**Status**: Draft

**Input**: User description: "我同時希望將這個專案設計成個人化 AI 設定，包含 sdd skill 與 orca bot。" 本 spec 處理其中 bot 的存放與部署。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - bot 的規則由專案管理 (Priority: P1)

維護者在專案中維護監督 bot 的身分、規則與 skill。安裝或更新 agent-settings 後，Orca 中的「Project Supervisor」就使用專案中的版本。

**Why this priority**: 目前規則只存在 bot 自己的資料夾，沒有版本紀錄；bot 遺失或重建時規則也會消失。

**Independent Test**: 修改專案中的一條規則並執行更新，確認「Project Supervisor」依新規則回答，且它的記憶沒有改變。

**Acceptance Scenarios**:

1. **Given** Orca 中已有「Project Supervisor」，**When** 執行安裝並取代原有規則，**Then** 它的身分、規則與 skill 都是專案中的版本，原檔已備份。
2. **Given** 部署完成，**When** 維護者修改專案中的規則並更新，**Then** bot 使用新的規則。
3. **Given** bot 已累積記憶與日誌，**When** 執行更新或移除，**Then** 這些內容沒有改變。

---

### User Story 2 - bot 自行修改的規則不會遺失 (Priority: P1)

維護者曾口頭要求 bot 調整工作方式，bot 因此改了自己的規則。下次部署時停下來列出差異，由維護者決定如何處理。

**Why this priority**: 直接覆蓋會讓維護者交代過的調整失效，也違反 constitution 原則 III。

**Independent Test**: 部署後改動 bot 的一條規則再執行更新，確認沒有寫入任何檔案且列出差異；選擇以專案版本取代後，確認修改已備份。

**Acceptance Scenarios**:

1. **Given** bot 的規則或 skill 與上次部署的不同，**When** 執行更新，**Then** 停止、不寫入任何檔案，並列出差異。
2. **Given** 已列出差異，**When** 維護者把修改收回專案後再更新，**Then** 更新成功且修改保留。
3. **Given** 已列出差異，**When** 維護者選擇以專案版本取代，**Then** 先備份再取代。

---

### User Story 3 - 沒有 Orca 也能安裝 (Priority: P2)

維護者在沒有 Orca，或還沒有建立 bot 的機器上安裝。bot 的部分被略過，其他部分照常完成。

**Why this priority**: constitution 原則 VIII 規定沒有 Orca 時基礎功能仍能使用。

**Independent Test**: 在沒有 Orca 的環境執行安裝，確認其他部分完成，並說明略過 bot 的原因。

**Acceptance Scenarios**:

1. **Given** 沒有 Orca 的機器，**When** 執行安裝，**Then** 略過 bot 並說明原因，其他部分照常完成。
2. **Given** 有 Orca 但沒有「Project Supervisor」，**When** 執行安裝，**Then** 略過 bot、說明需要先建立，且不自行建立。
3. **Given** 之後建立了 bot，**When** 再執行一次更新，**Then** 補上 bot 的部分。

### Edge Cases

- 第一次部署時，bot 已有不是本專案建立的規則：視為衝突並停止；維護者要求取代時先備份。
- Orca 自己管理的檔案：不部署也不修改。
- 有多個同名的 bot：停止並回報，不猜測要部署到哪一個。

## Requirements *(mandatory)*

### Functional Requirements

**內容**

- **FR-001**: bot 的身分、規則與 skill MUST 存放在專案中，並直接部署到該 bot 的資料夾。
- **FR-002**: 部署的目標 MUST 是「Project Supervisor」，由它監督所有專案。
- **FR-003**: 規則 MUST 以「project 監督者」現有的完整規則為底稿，並取代「Project Supervisor」被截斷的規則與「未經允許不得變更」那一條。
- **FR-004**: bot 的記憶、日誌與狀態 MUST NOT 提交到專案，且部署與移除 MUST NOT 更動它們。
- **FR-005**: 提交到專案的規則與 skill MUST NOT 含機密、個人信箱、機器專屬路徑或特定專案的名稱。

**衝突**

- **FR-006**: bot 的規則或 skill 與上次部署的內容不同時，MUST 停止、列出差異，且 MUST NOT 寫入任何檔案。
- **FR-007**: 維護者 MUST 能把修改收回專案，或以專案版本取代；取代前 MUST 先備份。
- **FR-008**: 重複執行 MUST 得到相同結果；移除 MUST 只刪除本專案部署的檔案，並還原備份的原檔。

**略過**

- **FR-009**: 沒有 Orca 或目標 bot 不存在時，MUST 略過 bot 的部分、說明原因，並完成其他部分。
- **FR-010**: 本功能 MUST NOT 自行建立、改名或刪除 bot。

**共通**

- **FR-011**: 本功能在 Windows 與 Linux MUST 有相同的行為，且 MUST 有在兩個平台的 CI 上通過的自動測試。

### Key Entities

- **監督 bot**: Orca 中名為「Project Supervisor」的 bot。
- **bot 的規則**: 說明 bot 的身分與工作方式，由專案管理。
- **bot 的記憶**: bot 在工作中累積的事實、日誌與狀態，只存在 bot 自己的資料夾。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 部署後，bot 使用的規則與專案中的版本差異數為 0。
- **SC-002**: 部署、更新與移除後，遺失的 bot 記憶與未備份的規則修改數為 0。
- **SC-003**: 重建 bot 後，維護者只需執行一次更新就能恢復全部規則與 skill。
- **SC-004**: 在沒有 Orca 的機器上，因 bot 而失敗的安裝次數為 0。

## Assumptions

- 依賴 `specs/016-rename-agent-settings` 與 `specs/001-deploy-tool`；沒有提到的部署行為維持它們的規定。
- 「project 監督者」由維護者在 Orca 刪除，它的記憶不搬移。
- bot 監督 SDD 的具體行為由後續功能提供，本功能只處理存放與部署。
