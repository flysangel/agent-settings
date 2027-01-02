# Feature Specification: 部署工具精簡

**Feature Branch**: `026-simplify-deploy`

**Created**: 2027-01-02

**Status**: Draft

**Input**: User description: "以過度設計的角度檢視 agent-settings 現有的所有規格與實作並重新設計，去除 AI 產生的過度複雜與重複造輪。出發點只是希望透過專案來管理自己的 skill。" 本 spec 處理其中的部署工具：只留安裝與更新。

本功能依賴 `specs/001-deploy-tool`、`specs/016-rename-agent-settings` 與 `specs/021-orca-bot-deploy`，並取代它們之中與本 spec 不同的行為。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 一行指令安裝，重新執行就是更新 (Priority: P1)

維護者在一台電腦上執行一行指令，個人化 AI 設定就安裝到 Claude、agy 與 Orca bot 三處。之後 repo 有變動時，再執行同一行指令就更新到最新內容；repo 已不再提供的舊檔案會一併刪除。

**Why this priority**: 這是部署工具存在的唯一目的，其他行為都建立在它之上。

**Independent Test**: 在乾淨的環境執行一次指令，確認三處都有 repo 的內容；修改 repo 後再執行一次，確認三處與 repo 一致。

**Acceptance Scenarios**:

1. **Given** 三處都沒有安裝過，**When** 維護者執行安裝指令，**Then** 三處都有 repo 提供的檔案，且內容與 repo 相同。
2. **Given** 已經安裝過且 repo 之後有檔案變動，**When** 維護者再執行同一行指令，**Then** 變動的檔案更新為 repo 的版本。
3. **Given** 已經安裝過且 repo 之後移除了某個檔案，**When** 維護者再執行同一行指令，**Then** 本工具先前安裝的那個檔案被刪除。
4. **Given** 已經安裝過且 repo 沒有變動，**When** 維護者再執行同一行指令，**Then** 不產生任何異動。
5. **Given** 電腦上沒有安裝 agy，或 Orca 沒有對應的 bot，**When** 維護者執行安裝指令，**Then** 該處略過並說明原因，其餘照常安裝。

---

### User Story 2 - 被改過的檔案直接覆蓋並列出 (Priority: P1)

本工具安裝的檔案在安裝後被維護者或 bot 改過時，更新會直接把它覆蓋成 repo 的版本，並列出每個被改過的檔案路徑。維護者需要舊內容時從 git 追溯，工具不保留任何副本。

**Why this priority**: 這是精簡的核心：備份、還原、另存與差異顯示都因此不再需要。

**Independent Test**: 安裝後修改一個已安裝的檔案，再執行更新，確認檔案回到 repo 的版本、輸出列出該路徑，且沒有產生任何副本。

**Acceptance Scenarios**:

1. **Given** 本工具安裝的檔案在安裝後被修改，**When** 維護者執行更新，**Then** 該檔案被覆蓋為 repo 的版本，且輸出列出它的路徑。
2. **Given** 上述情況，**When** 更新完成，**Then** 沒有產生備份或另存的副本，輸出也不顯示內容差異。
3. **Given** bot 修改了自己的規則，**When** 維護者執行更新，**Then** bot 的修改被覆蓋並列出路徑；要保留時維護者必須在更新前先把它收回 repo。
4. **Given** 有多個檔案被改過，**When** 維護者執行更新，**Then** 更新不因此停止，每個被改過的檔案各列出一次。

---

### User Story 3 - 不覆蓋別人的檔案 (Priority: P2)

安裝位置有不是本工具安裝的同名檔案時，工具停止並列出路徑，不覆蓋它。維護者自己把該檔案搬走或刪除後，再執行一次。

**Why this priority**: 不是本工具安裝的檔案不在 git 裡，覆蓋後找不回來。

**Independent Test**: 在安裝位置先放一個同名檔案再執行安裝，確認該檔案內容不變、輸出列出路徑。

**Acceptance Scenarios**:

1. **Given** Claude 的安裝位置有不是本工具安裝的同名檔案，**When** 維護者執行安裝指令，**Then** Claude 這一處不寫入任何檔案，並列出衝突的路徑。
2. **Given** 上述情況且 agy 與 bot 兩處沒有衝突，**When** 維護者執行安裝指令，**Then** agy 與 bot 兩處照常安裝。
3. **Given** 有衝突，**When** 維護者查看可用的選項，**Then** 沒有強制取代的選項。
4. **Given** 維護者已自行處理衝突的檔案，**When** 再執行一次安裝指令，**Then** 該處正常安裝。

---

### Edge Cases

- 電腦仍停在舊名稱 `claude-settings` 的安裝：工具不特別處理，舊版安裝的檔案就是一般的衝突，停止並列出路徑。
- 先前版本留下的備份資料夾：原地保留，工具不讀取、不刪除、不還原。
- 同一處同時有被改過的已安裝檔案與不是本工具安裝的同名檔案：依衝突處理，該處停止並列出衝突的路徑。
- 維護者想移除安裝：沒有移除指令，依 README 的說明對照安裝清單手動刪除。

## Requirements *(mandatory)*

### Functional Requirements

**安裝與更新**

- **FR-001**: 維護者 MUST 能以一行指令把 repo 提供的內容安裝到 Claude、agy 與 Orca bot 三處。
- **FR-002**: 重新執行同一行指令 MUST 把三處更新為 repo 目前的內容。
- **FR-003**: 更新時 MUST 刪除本工具先前安裝、而 repo 已不再提供的檔案。
- **FR-004**: repo 沒有變動時重新執行 MUST NOT 產生任何異動。
- **FR-005**: 沒有安裝 agy，或沒有對應的 Orca bot 時，MUST 略過該處並說明原因，其餘照常安裝。

**覆蓋**

- **FR-006**: 本工具安裝過的檔案 MUST 直接覆蓋為 repo 的版本，即使安裝後被維護者或 bot 改過。
- **FR-007**: 每個被改過而遭覆蓋的檔案 MUST 列出路徑；MUST NOT 因此停止。
- **FR-008**: 覆蓋時 MUST NOT 備份、另存或還原，也 MUST NOT 顯示內容差異。

**衝突**

- **FR-009**: 安裝位置有不是本工具安裝的同名檔案時，MUST 停止該處的安裝並列出路徑，MUST NOT 覆蓋。
- **FR-010**: MUST NOT 提供強制取代的選項。
- **FR-011**: Claude、agy 與 bot 三處 MUST 各自處理：有衝突的那一處停止，其餘照常安裝。

**取消的功能**

- **FR-012**: MUST NOT 提供移除指令；README MUST 說明如何依安裝清單手動刪除。
- **FR-013**: MUST NOT 自動搬遷舊名稱 `claude-settings` 的安裝。
- **FR-014**: 先前版本留下的備份資料夾 MUST 原地保留，工具 MUST NOT 讀取、刪除或還原它們。

**跨平台**

- **FR-015**: 本功能在 Windows 與 Linux MUST 有相同的行為。

### Key Entities

- **安裝清單**: 記錄本工具在每一處安裝了哪些檔案，用來分辨「自己安裝的」與「別人的」，以及找出 repo 已不再提供的舊檔案。
- **安裝位置**: Claude、agy 與 Orca bot 各自的資料夾，三處各自處理。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 更新完成後，本工具安裝的檔案與 repo 內容不一致的數量為 0。
- **SC-002**: 不是本工具安裝的檔案被覆蓋或刪除的次數為 0。
- **SC-003**: 被改過而遭覆蓋的檔案，沒有列出路徑的數量為 0。
- **SC-004**: 更新後新產生的備份或另存副本數量為 0。
- **SC-005**: repo 沒有變動時重新執行，被寫入或刪除的檔案數量為 0。

## Assumptions

- 需要舊內容時由 git 追溯：從本專案部署的內容在 repo 都有一份。
- bot 會修改自己的規則；要保留這些修改，維護者在更新前先把它收回 repo。這與 `specs/021-orca-bot-deploy`「bot 自行修改的規則不會遺失」不同，以本 spec 為準。
- 延後：本專案自己的開發流程是否放寬（修改 Markdown 規則不走 spec）。維護者決定維持現狀，所有改動仍走完整的 Spec Kit。
- 延後：既有的 spec 資料夾（含已被取代的 `specs/006-sdd-export`）是否刪除。沒有討論，原樣保留。
- 延後：`sdd-drive` 的步驟登記是否移除。維護者決定保留。
