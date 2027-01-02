# Feature Specification: sdd-grill 改為純規則並併入從舊專案重生

**Feature Branch**: `029-sdd-grill-rules`

**Created**: 2027-01-02

**Status**: Draft

**Input**: User description: "以過度設計的角度檢視 agent-settings 現有的所有規格與實作並重新設計，去除 AI 產生的過度複雜與重複造輪。出發點只是希望透過專案來管理自己的 skill。" 本 spec 處理其中的需求追問與從舊專案重生。

本功能依賴 `specs/028-sdd-drive-trim`、`specs/005-sdd-grill` 與 `specs/012-rebuild-from-specs`，並取代它們之中與本 spec 不同的行為。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 只靠規則完成追問與產生文件 (Priority: P1)

維護者輸入 `/sdd-grill` 並描述需求。agent 依規則一次問一題並附上建議，直到每個決策都有結論；呈現摘要，維護者確認後才交給 Spec Kit 產生 constitution 與 spec，然後停止。整個過程沒有本專案自己的程式參與。

**Why this priority**: 這是 `sdd-grill` 的核心價值，而它完全來自對話與規則，不需要程式。

**Independent Test**: 以一段模糊的需求執行 `/sdd-grill`，確認一次只問一題、確認摘要前沒有產生任何 constitution 或 spec，且過程沒有執行本專案的程式。

**Acceptance Scenarios**:

1. **Given** 維護者提供一段需求，**When** 輸入 `/sdd-grill`，**Then** agent 一次只問一題，每題都附上建議的答案與理由。
2. **Given** 還有未決定的事項，**When** 討論進行中，**Then** constitution 與任何 spec 都沒有被寫入或修改。
3. **Given** 維護者確認了摘要，**When** 產生文件，**Then** constitution 與 spec 由 Spec Kit 產生，不是手寫。
4. **Given** 文件都產生完成，**When** agent 回報，**Then** 它停止，不開始 plan 或實作。
5. **Given** 維護者提供了密碼或金鑰之類的機密，**When** agent 記錄決定，**Then** 只記錄用途，不記錄機密的值。

---

### User Story 2 - 以舊專案為起點重生 (Priority: P1)

維護者在新專案輸入 `/sdd-grill` 並給一個舊專案的路徑。agent 讀舊專案的 constitution 與 spec，逐項詢問要保留、修改、合併還是捨棄，也可以加入新需求；確認摘要後在新專案產生文件。舊專案完全不被寫入。不再有獨立的 `/sdd-rebuild`。

**Why this priority**: 重生本質上是追問的另一種起點；併入後少一個 skill，也不必維護兩套相近的規則。

**Independent Test**: 在新專案以一個有 constitution 與 spec 的舊專案路徑執行 `/sdd-grill`，確認每一項都被詢問去留，且舊專案的檔案沒有任何變動。

**Acceptance Scenarios**:

1. **Given** 維護者給了舊專案的路徑，**When** 輸入 `/sdd-grill`，**Then** agent 讀它的 constitution 與 spec，逐項詢問保留、修改、合併或捨棄。
2. **Given** 重生的討論進行中，**When** 維護者提出舊專案沒有的新需求，**Then** 它與舊內容一起討論並列入摘要。
3. **Given** 重生完成，**When** 比對舊專案，**Then** 它的檔案沒有任何變動。
4. **Given** 維護者輸入 `/sdd-rebuild`，**When** 查看可用的指令，**Then** 這個指令已不存在，說明文件指向 `/sdd-grill` 加上舊專案路徑。

---

### User Story 3 - 中斷後從筆記接續 (Priority: P2)

討論中的決定記在專案內一份筆記。維護者可以直接打開閱讀或修改；下次輸入 `/sdd-grill` 時 agent 讀這份筆記，從上次停下的地方接續，已決定的事項不再重問。

**Why this priority**: 較大的需求會跨多次對話或換另一家模型；沒有筆記就要重答。

**Independent Test**: 回答幾題後結束對話，開新的對話輸入 `/sdd-grill`，確認 agent 列出已決定的事項且不重問。

**Acceptance Scenarios**:

1. **Given** 維護者回答了一題，**When** 查看專案，**Then** 筆記已記下這個決定。
2. **Given** 有一份先前的筆記，**When** 維護者輸入 `/sdd-grill`，**Then** agent 先列出已決定的事項，再詢問要接續還是重新開始。
3. **Given** 維護者直接修改了筆記，**When** 接續討論，**Then** agent 以修改後的內容為準。
4. **Given** 筆記的內容不清楚或互相矛盾，**When** 接續討論，**Then** agent 向維護者釐清，不因格式而拒絕。
5. **Given** 有筆記，**When** 查看版本控制的狀態，**Then** 筆記不會被提交。

---

### User Story 4 - 技術內容寫成文件並列出對照 (Priority: P2)

維護者在討論中提到的技術內容不寫進 spec。摘要列出每一項技術內容與它的去處；產生文件後，agent 把技術內容寫到每份 spec 旁的文件，再把每份文件的內容列出來讓維護者與摘要對照。

**Why this priority**: spec 不能含技術內容，但技術限制必須傳到 plan；列出對照是沒有程式檢查時防止遺漏的方法。

**Independent Test**: 在討論中提出兩項技術限制，確認摘要列出它們與去處、spec 不含它們，且產生後列出的文件內容與摘要一致。

**Acceptance Scenarios**:

1. **Given** 維護者提到一項技術內容，**When** 呈現摘要，**Then** 摘要列出這一項、是否為硬性限制，以及它的去處。
2. **Given** 文件已產生，**When** 查看 spec，**Then** spec 不含技術內容。
3. **Given** 技術內容的文件已寫入，**When** agent 回報，**Then** 它列出每份文件的內容，供維護者與摘要對照。
4. **Given** 整個專案都要遵守的技術限制，**When** 呈現摘要，**Then** 它的去處是 constitution，不是單一 spec 的文件。

---

### Edge Cases

- 舊專案沒有 constitution 或沒有正規的 spec：agent 說明缺少什麼，從舊專案既有的內容導出需求，並把導出的內容標明為待維護者確認。
- 舊專案的路徑不存在或無法讀取：agent 回報並停止，不進行討論。
- 維護者在摘要確認後想改決定：文件還沒產生時回到討論；已經產生時說明現況並詢問如何處理。
- 專案還沒有導入 Spec Kit：agent 請維護者先執行 `/sdd-init`，不自行建立 Spec Kit 的檔案。
- spec 旁已有內容不同的技術內容文件：agent 不覆蓋，列出差異請維護者決定。

## Requirements *(mandatory)*

### Functional Requirements

**形式**

- **FR-001**: `sdd-grill` MUST 只由規則文件構成，MUST NOT 含本專案自己的程式。
- **FR-002**: MUST 一次只問一題，並附上建議的答案與理由。
- **FR-003**: 維護者確認摘要之前，MUST NOT 寫入或修改 constitution 與任何 spec。
- **FR-004**: constitution 與 spec MUST 由 Spec Kit 產生，MUST NOT 手寫。
- **FR-005**: 產生文件後 MUST 停止，MUST NOT 開始 plan 或實作。
- **FR-006**: MUST NOT 記錄機密的值，只記錄它的用途。

**從舊專案重生**

- **FR-007**: `sdd-grill` MUST 接受一個舊專案的路徑作為起點，讀取它的 constitution 與 spec。
- **FR-008**: 舊專案的每一項內容 MUST 逐項詢問保留、修改、合併或捨棄。
- **FR-009**: MUST NOT 寫入舊專案。
- **FR-010**: MUST 取消獨立的 `/sdd-rebuild`；全域 `CLAUDE.md` 與 README 的說明 MUST 改為以 `/sdd-grill` 加上舊專案路徑進行。

**中斷後接續**

- **FR-011**: 每個決定 MUST 記在專案內的一份筆記；筆記 MUST 是人可以直接閱讀與修改的形式。
- **FR-012**: 筆記 MUST NOT 被提交到版本控制。
- **FR-013**: 有先前的筆記時，MUST 先列出已決定的事項，且 MUST NOT 重問已決定的事項。
- **FR-014**: MUST NOT 因筆記的格式而拒絕接續；內容不清楚時 MUST 向維護者釐清。

**技術內容**

- **FR-015**: spec MUST NOT 含技術內容。
- **FR-016**: 摘要 MUST 列出每一項技術內容、是否為硬性限制，以及它的去處。
- **FR-017**: 單一功能的技術內容 MUST 寫到該 spec 旁的文件；整個專案的硬性限制 MUST 寫進 constitution。
- **FR-018**: 技術內容的文件寫入後，MUST 把每份文件的內容列給維護者，供與摘要對照。

**跨平台與兩家對等**

- **FR-019**: 本功能在 Windows 與 Linux MUST 有相同的行為，在 Claude 與 agy MUST 都能使用。

### Key Entities

- **筆記**: 討論中已決定與延後的事項、技術內容與目前的進度，不入庫，維護者可以直接修改。
- **摘要**: 產生文件的唯一依據，含 constitution 的決定、每個功能的決定、延後的事項、技術內容與功能的順序。
- **技術內容的文件**: 每份 spec 旁的一份文件，記載只屬於該功能的技術內容，供 plan 使用。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `sdd-grill` 內本專案自己的程式行數為 0。
- **SC-002**: 摘要確認前被寫入或修改的 constitution 與 spec 數量為 0。
- **SC-003**: 接續討論時，被重問的已決定事項數量為 0。
- **SC-004**: 重生後舊專案被變動的檔案數量為 0。
- **SC-005**: 摘要列出的技術內容，沒有出現在對應文件或 constitution 的數量為 0。
- **SC-006**: 產生的 spec 中含有技術內容的數量為 0。

## Assumptions

- 產生後不再由程式比對文件與摘要；是否一致由 agent 依規則比對並由維護者審閱。
- `sdd-drive` 原本使用的、來自 `sdd-grill` 程式的功能，已在 `specs/028-sdd-drive-trim` 處理，所以本功能排在它之後。
- 舊專案沒有正規 spec 時的導出方式沿用 `specs/012-rebuild-from-specs`。
- 先前以程式保存的進度檔不再被讀取；本功能完成時若有未完成的舊進度，由維護者重新開始討論（待確認：討論中沒有決定）。
