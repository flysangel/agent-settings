# Feature Specification: 技術限制放到正確的文件

**Feature Branch**: `014-tech-placement`

**Created**: 2026-12-29

**Status**: Draft

**Input**: User description: "依 docs/speckit-conformance-review.md 修正自訂 skill 與 Spec Kit 規範的差異。" 本 spec 處理其中的 F1、F2、F3。

## User Scenarios & Testing *(mandatory)*

Spec Kit 規定 spec 只寫「做什麼」與「為什麼」，技術內容屬於 constitution 或 plan。目前維護者在 `/sdd-grill` 說出的技術限制會寫進 spec，
也沒有另外交給 plan；重生舊專案時，舊 spec 的技術內容則被略去而沒有告知。

本文件的「技術內容」分成兩種：**限制**是維護者說死、必須遵守的；**非限制**是偏好，或還沒有答案的技術問題。

### User Story 1 - 說出的技術內容放到正確的文件 (Priority: P1)

維護者在 `/sdd-grill` 說死一項技術限制。skill 只問它適用整個專案還是這個功能，然後放到對的地方：整個專案的列入 constitution，
單一功能的交給該功能的 plan。偏好與還沒答案的技術問題也交給 plan 參考。spec 保持沒有技術內容。

**Why this priority**: 這是維護者提出的問題；技術內容沒有正確的去處，後面的步驟都無法符合規定。

**Independent Test**: 在一次討論中說出一項整個專案的限制、一項單一功能的限制與一項偏好，確認三者都在正確的位置，且新 spec 都沒有提到它們。

**Acceptance Scenarios**:

1. **Given** 維護者說死一項技術限制且沒有說明範圍，**When** skill 處理它，**Then** 只問一題：整個專案，還是只有這個功能。
2. **Given** 維護者已說明範圍，**When** skill 處理它，**Then** 不發問，直接依該範圍記錄。
3. **Given** 一項限制適用整個專案，**When** 文件產生完成，**Then** 它是 constitution 的原則，且不在任何新 spec 中。
4. **Given** 一項限制只適用一個功能，**When** 文件產生完成，**Then** 它與該 spec 一起入庫、標明是限制，且不在 `spec.md` 中。
5. **Given** 維護者表達偏好，或提出還沒有答案的技術問題，**When** 文件產生完成，**Then** skill 沒有為它發問，它與該 spec 一起入庫、
   標明「不是限制」，且不在 `spec.md` 中。
6. **Given** 所有決策都有結論，**When** 呈現確認摘要，**Then** 列出每項技術內容、是否為限制與去處。
7. **Given** 文件已產生，**When** `/sdd-grill` 結束，**Then** 列出每份 spec 要交給 plan 的內容，讓維護者自己執行 `/speckit-plan` 時可以提供。

---

### User Story 2 - plan 依照保存的技術內容產生 (Priority: P1)

維護者輸入 `/sdd-drive`。進行某份 spec 的 plan 時，保存的技術內容會一起使用。說死的限制做不到時流程停下來，不會改用其他作法繼續。

**Why this priority**: 只保存而沒有交給 plan，技術限制就等於遺失。

**Independent Test**: 對一份保存了一項限制與一項偏好的 spec 執行 `/sdd-drive`，確認 plan 遵守限制，且回報列出這兩項；
再換成一項與 constitution 衝突的限制，確認流程停止並指出它。

**Acceptance Scenarios**:

1. **Given** 一份 spec 保存了技術內容，**When** 產生 plan，**Then** plan 遵守每一項限制、參考每一項非限制，且回報列出交給 plan 的內容。
2. **Given** 一項限制做不到，或與 constitution、spec 衝突，**When** 產生 plan，**Then** 流程停止，回報是哪一項與原因，後面的 spec 不開始。
3. **Given** plan 已產生，**When** 維護者修改或新增保存的技術內容後執行 `/sdd-drive`，**Then** 流程停止並列出還沒套用的內容，
   由維護者決定重做 plan 或維持原樣。
4. **Given** 維護者已決定維持原樣且內容沒有再改變，**When** 再次執行 `/sdd-drive`，**Then** 不再因此停止。
5. **Given** 一份 spec 沒有保存技術內容，**When** 執行 `/sdd-drive`，**Then** 行為與本功能之前相同。

---

### User Story 3 - 重生舊專案時決定技術內容的去留 (Priority: P2)

維護者以 `/sdd-rebuild` 重生舊專案。skill 列出舊 spec 中的技術內容，由維護者決定是否沿用。

**Why this priority**: 只影響重生舊專案，但略去時維護者並不知情。

**Independent Test**: 以含有兩項技術內容的舊 spec 重生，沿用一項、不沿用一項，確認沿用的在正確位置，不沿用的只出現在確認摘要。

**Acceptance Scenarios**:

1. **Given** 舊 spec 含有技術內容，**When** 進行決定，**Then** 列出全部技術內容，並先問一題：全部不沿用，還是逐項決定。
2. **Given** 維護者沿用一項，**When** 文件產生完成，**Then** 它依 User Story 1 的規則列入 constitution 或交給 plan。
3. **Given** 維護者不沿用一項，**When** 呈現確認摘要，**Then** 它列為不沿用，且不在任何產生的文件中。
4. **Given** 舊 spec 沒有技術內容，**When** 執行 `/sdd-rebuild`，**Then** 不為此發問。

### Edge Cases

- 整個專案的限制與現有 constitution 衝突：依 `specs/005-sdd-grill` 處理與既有原則衝突的規則，由維護者取捨。
- 技術內容含有機密值：不記錄該值，只記錄需要什麼。
- 討論中斷後接續：已決定的範圍與去處不重問。
- 維護者決定重做 plan：skill 不自行刪除或覆蓋既有的 plan。

## Requirements *(mandatory)*

### Functional Requirements

**分類與去處**

- **FR-001**: `/sdd-grill` MUST 把每項技術內容標明為限制或非限制。
- **FR-002**: 限制沒有說明適用範圍時，MUST 只問一題，選項為整個專案或這個功能；已說明時 MUST NOT 發問。
- **FR-003**: skill MUST NOT 討論或推薦技術本身，MUST NOT 為非限制的內容發問。
- **FR-004**: 適用整個專案的限制 MUST 列入 constitution 的原則。
- **FR-005**: 單一功能的限制與非限制的內容 MUST 保存在該 spec 的資料夾並入庫，MUST NOT 寫在 `spec.md`。
- **FR-006**: 產生的 spec MUST NOT 列出任何技術內容，包括以「留給 plan 決定」的形式列出。
- **FR-007**: 確認摘要 MUST 列出每項技術內容、是否為限制與去處；維護者確認前 MUST NOT 寫入。
- **FR-008**: `/sdd-grill` 結束時 MUST 列出每份 spec 要交給 plan 的內容。
- **FR-009**: 保存的內容 MUST NOT 包含機密值。

**產生 plan**

- **FR-010**: `/sdd-drive` 產生 plan 時 MUST 使用該 spec 保存的全部技術內容；限制 MUST 遵守，非限制供參考。
- **FR-011**: 限制做不到，或與 constitution、spec 衝突時，MUST 停止整個流程並回報是哪一項與原因，MUST NOT 改用其他作法繼續。
- **FR-012**: plan 階段的回報 MUST 列出交給 plan 的內容。
- **FR-013**: plan 產生後保存的內容有修改或新增時，MUST 停止並回報哪些還沒套用，MUST NOT 自動重做 plan。
- **FR-014**: 維護者決定維持原樣後，MUST NOT 再為同樣的內容停止。
- **FR-015**: 沒有保存技術內容的 spec，`/sdd-drive` 的行為 MUST 與本功能之前相同。

**重生舊專案**

- **FR-016**: `/sdd-rebuild` MUST 列出舊 spec 中的全部技術內容，並先問一題：全部不沿用，還是逐項決定；沒有技術內容時 MUST NOT 發問。
- **FR-017**: 沿用的內容 MUST 依 FR-001 至 FR-009 處理；不沿用的 MUST 列在確認摘要。

**共通**

- **FR-018**: 本功能 MUST NOT 修改既有的 spec 與 Spec Kit 的檔案。
- **FR-019**: 本功能在 Windows 與 Linux MUST 有相同的行為，且 MUST 有在兩個平台的 CI 上通過的自動測試。
- **FR-020**: 修改的 skill 文件 MUST 維持英文，其繁體中文 README MUST 更新以說明本功能。

### Key Entities

- **技術內容**: 討論或舊 spec 中出現的技術事項；屬性包含內容、是否為限制、適用範圍與去處。
- **交給 plan 的內容**: 屬於某一份 spec 並與它一起入庫的技術內容。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 新產生的 spec 中出現的技術內容數量為 0。
- **SC-002**: 維護者說死的限制 100% 列入 constitution 或交給對應的 plan，遺失的數量為 0。
- **SC-003**: 每項沒有說明範圍的限制，維護者需要回答的問題數為 1；非限制的內容為 0。
- **SC-004**: 使用 `/sdd-drive` 時，維護者為了讓 plan 收到技術內容而需要額外輸入的次數為 0。
- **SC-005**: 限制沒有被遵守而流程仍繼續的次數為 0。
- **SC-006**: 重生舊專案時，沒有告知維護者就略去的技術內容數量為 0。

## Assumptions

- 依賴 `specs/005-sdd-grill`、`specs/008-sdd-drive` 與 `specs/012-rebuild-from-specs`；沒有提到的行為維持它們的規定。
- 取代 005 FR-008 中「技術選型不在追問中討論」的規定，只放寬到可以問適用範圍，仍不推薦技術。
- 取代 `/sdd-rebuild` 直接略去舊 spec 技術內容的作法。
- 開放的技術問題也不寫進 spec，比 Spec Kit 的規定更嚴。理由：所有技術內容只有一個去處，規則簡單也容易檢查。
- constitution 1.2.0 對文件內容的規定不追溯既有的 spec。
- 不在範圍：檢討文件的 F4 至 F7，由下一份 spec 處理。
