# Feature Specification: 專案改名為 agent-settings 並調整結構

**Feature Branch**: `016-rename-agent-settings`

**Created**: 2027-01-01

**Status**: Draft

**Input**: User description: "這個專案要改成 agent-settings，要設計包含 orca bot 與 sdd skill。" 本 spec 處理其中的改名與結構調整。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 既有安裝更新後自動改用新名稱 (Priority: P1)

維護者的機器已用舊名稱 claude-settings 安裝過。更新時，安裝紀錄、備份與本機 clone 自動遷移到新名稱，
已安裝的檔案照常更新，不會因為改名而被當成衝突。

**Why this priority**: 沒有遷移時，工具認不出自己安裝過的檔案，會把它們全部列為衝突而無法更新，也無法還原備份。

**Independent Test**: 在已用舊名稱安裝且有一份備份的環境執行更新，確認更新成功、沒有衝突，之後執行移除，確認原檔還原。

**Acceptance Scenarios**:

1. **Given** 已用舊名稱安裝且檔案沒有被改過，**When** 執行更新，**Then** 安裝紀錄、備份與本機 clone 都改用新名稱，且不回報衝突。
2. **Given** 已用舊名稱安裝且有備份的原檔，**When** 遷移後執行移除，**Then** 原檔還原到原位。
3. **Given** 遷移已經完成，**When** 再執行一次更新，**Then** 沒有任何異動。
4. **Given** 已安裝的檔案被維護者手動改過，**When** 執行更新，**Then** 依既有規則列出並停止，不寫入任何檔案，也不遷移。

---

### User Story 2 - 以新名稱安裝 (Priority: P2)

維護者在一台新機器上，以新名稱的一行指令完成安裝，結果與改名前相同。

**Why this priority**: 之後的文件與指令都使用新名稱，但既有機器能繼續更新比新機器安裝更重要。

**Independent Test**: 在沒有安裝過的環境執行新的安裝指令，確認安裝的內容與改名前相同，且沒有產生使用舊名稱的資料夾。

**Acceptance Scenarios**:

1. **Given** 沒有安裝過的機器，**When** 執行新名稱的安裝指令，**Then** Claude 的設定安裝完成，內容與改名前相同。
2. **Given** 安裝完成，**When** 查看安裝紀錄與本機 clone，**Then** 只使用新名稱。

---

### User Story 3 - 依對象整理的專案內容 (Priority: P3)

維護者打開專案時，能直接分辨哪些內容屬於 Claude、agy 或 Orca bot。

**Why this priority**: 這是之後加入 agy 與 Orca bot 內容的前提，本身不改變使用者看到的行為。

**Independent Test**: 檢視專案內容與說明文件，確認三個對象各有自己的位置，且 Claude 的內容全部在 Claude 的部分。

**Acceptance Scenarios**:

1. **Given** 調整後的專案，**When** 維護者尋找某個對象的設定，**Then** 該對象的內容集中在同一個部分。
2. **Given** agy 與 Orca bot 的內容還沒有提供，**When** 執行安裝，**Then** 只安裝 Claude 的部分，且不回報錯誤。

### Edge Cases

- 同一台機器同時有舊名稱與新名稱的安裝紀錄或本機 clone：停止並回報，不寫入任何檔案。
- 遷移中途失敗：再次執行能繼續完成，備份的原檔不遺失。
- 既有 spec 內的舊名稱：視為歷史，不修改。

## Requirements *(mandatory)*

### Functional Requirements

**改名**

- **FR-001**: 專案的名稱、說明文件與安裝指令 MUST 使用 agent-settings。
- **FR-002**: 本機 clone 與安裝紀錄（包含備份）MUST 使用新名稱。
- **FR-003**: 改名 MUST 在原 repo 進行，並保留 git 歷史、既有 spec 與測試。
- **FR-004**: 既有 spec 的內容 MUST NOT 因改名而修改。

**遷移**

- **FR-005**: 更新時 MUST 自動偵測舊名稱的安裝，並把安裝紀錄、備份與本機 clone 遷移到新名稱。
- **FR-006**: 由舊名稱安裝且沒有被改過的檔案 MUST NOT 因改名被當成衝突。
- **FR-007**: 遇到衝突時 MUST 停止、回報，且 MUST NOT 寫入任何檔案。
- **FR-008**: 遷移後，移除 MUST 仍能還原遷移前備份的原檔。
- **FR-009**: 重複執行更新 MUST 得到相同結果。
- **FR-010**: 完成遷移時 MUST 回報遷移了哪些內容。

**結構**

- **FR-011**: 專案內容 MUST 依對象分成 Claude、agy 與 Orca bot 三部分。
- **FR-012**: Claude 部分安裝後的內容 MUST 與調整前相同。
- **FR-013**: 某個對象還沒有內容時，安裝 MUST 照常完成其他部分。

**共通**

- **FR-014**: 本功能在 Windows 與 Linux MUST 有相同的行為，且 MUST 有在兩個平台的 CI 上通過的自動測試。

### Key Entities

- **安裝紀錄**: 記載哪些檔案由本專案安裝，以及被取代的原檔備份在哪裡。
- **本機 clone**: 安裝指令取得的專案副本。
- **對象**: 設定的使用者，分為 Claude、agy 與 Orca bot。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 以舊名稱安裝且未改過檔案的機器，更新時因改名而出現的衝突數為 0。
- **SC-002**: 遷移後無法還原的備份數為 0。
- **SC-003**: 維護者只需執行一次更新指令就完成遷移，不需要手動搬移任何檔案。
- **SC-004**: 改名前後，安裝到 Claude 的內容差異數為 0。
- **SC-005**: 被修改的既有 spec 數量為 0。

## Assumptions

- 依賴 `specs/001-deploy-tool`；沒有提到的安裝、衝突、備份與移除行為維持它的規定。
- GitHub 上的改名由維護者操作，不在本功能範圍內。新的安裝指令在維護者完成改名後才能使用。
- agy 與 Orca bot 的實際內容由後續功能提供，不在本功能範圍內。
