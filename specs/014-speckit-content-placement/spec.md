# Feature Specification: 技術事項不寫進 spec，並補齊與 Spec Kit 規定的差異

**Feature Branch**: `014-speckit-content-placement`

**Created**: 2026-12-29

**Status**: Draft

**Input**: User description: "由此可知，目前我自訂的 skill 其實某種程度上沒有符合 speckit 的規範，請檢討。" 範圍經維護者確認：技術限制的去處，加上 4 項小修正。

## User Scenarios & Testing *(mandatory)*

Spec Kit 規定 spec 只寫「做什麼」與「為什麼」，技術內容屬於 constitution 或 plan。目前維護者在 `/sdd-grill` 說出的技術限制會被寫進 spec，
重生舊專案時則被略去。檢討的依據與證據見 `docs/speckit-conformance-review.md` 的 F1–F7。

### User Story 1 - 說出的技術限制放到正確的文件 (Priority: P1)

維護者在 `/sdd-grill` 說「一定要用某種技術」。skill 只問這項限制適用整個專案還是這個功能，然後把它放到對的地方：
整個專案的成為 constitution 原則，單一功能的留給 plan。spec 保持沒有技術內容。

**Why this priority**: 這是維護者提出的問題，也是其他文件能否符合規定的前提。

**Independent Test**: 在一次討論中說出一項全專案的限制、一項單一功能的限制與一項偏好，確認產生後三者都在正確的位置，且所有 spec 都沒有提到它們。

**Acceptance Scenarios**:

1. **Given** 維護者說死一項技術限制且沒有說明範圍，**When** skill 處理它，**Then** 只問一題：適用整個專案，還是只有這個功能。
2. **Given** 維護者已說明適用範圍，**When** skill 處理它，**Then** 不再發問，直接依該範圍記錄。
3. **Given** 一項限制適用整個專案，**When** 文件產生完成，**Then** 它是 constitution 的原則，且不出現在任何新 spec 中。
4. **Given** 一項限制只適用一個功能，**When** 文件產生完成，**Then** 它以維護者的原意保存給該功能的 plan，且不出現在 spec 中。
5. **Given** 維護者只表達偏好，或提出還沒有答案的技術問題，**When** skill 處理它，**Then** 不發問，標明「不是限制」後保存給 plan。
6. **Given** 所有決策都有結論，**When** 呈現確認摘要，**Then** 每項技術事項都列出內容、是否為限制，以及將放到哪一份文件。

---

### User Story 2 - plan 依照維護者的技術限制產生 (Priority: P1)

維護者輸入 `/sdd-drive`。進行某份 spec 的 plan 時，先前保存的技術事項會一起交給 Spec Kit，維護者不必記得再說一次。

**Why this priority**: 只保存而沒有交給 plan，技術限制就等於遺失。

**Independent Test**: 對一份保存了一項限制與一項偏好的 spec 執行 `/sdd-drive`，確認產生的 plan 遵守限制，且回報列出這兩項。

**Acceptance Scenarios**:

1. **Given** 一份 spec 保存了技術限制，**When** 產生 plan，**Then** plan 遵守每一項限制，並寫明各項如何滿足。
2. **Given** 一份 spec 保存了偏好或開放的技術問題，**When** 產生 plan，**Then** plan 對每一項寫明採用的決定與理由，可以不採用偏好。
3. **Given** 一項限制與 constitution 或 spec 衝突，或無法遵守，**When** 產生 plan，**Then** 流程停止並指出是哪一項與原因，不改用其他作法繼續。
4. **Given** 一份 spec 沒有保存技術事項，**When** 執行 `/sdd-drive`，**Then** 行為與現在相同。
5. **Given** 維護者要自己執行 `/speckit-plan`，**When** `/sdd-grill` 或 `/sdd-rebuild` 結束，**Then** 回報列出每份 spec 需要提供給 plan 的技術事項。

---

### User Story 3 - 重生舊專案時決定技術細節的去留 (Priority: P2)

舊專案的 spec 含有技術細節。`/sdd-rebuild` 列出它們，由維護者決定是否沿用，而不是直接略去。

**Why this priority**: 只影響重生舊專案；但略去時維護者並不知情。

**Independent Test**: 以一份含有兩項技術細節的舊 spec 重生，沿用一項、捨棄一項，確認沿用的在正確位置，捨棄的不出現在任何文件。

**Acceptance Scenarios**:

1. **Given** 舊 spec 含有技術細節，**When** 進行逐項決定，**Then** 列出全部技術細節，並先問要全部不沿用，還是逐項決定。
2. **Given** 維護者沿用一項，**When** 決定它的去處，**Then** 依 User Story 1 的規則放進 constitution 或留給 plan。
3. **Given** 維護者捨棄一項，**When** 呈現確認摘要，**Then** 它列在捨棄的項目中。
4. **Given** 舊 spec 沒有技術細節，**When** 執行 `/sdd-rebuild`，**Then** 不發問，行為與現在相同。

---

### User Story 4 - 產生的文件通過 Spec Kit 自己的檢查 (Priority: P3)

產生的 constitution 有完整的治理條文，且沒有留下暫時的報告；spec 被修改後，品質檢查的結果仍然正確。

**Why this priority**: 都是較小的差異，部分尚未造成實際問題。

**Independent Test**: 在新專案完成一次 `/sdd-grill`，確認 constitution 含三項治理內容、不含同步報告，且品質檢查與最後的 spec 一致。

**Acceptance Scenarios**:

1. **Given** 這次會建立或修訂 constitution，且缺少修訂程序、版本規則或遵循檢查，**When** 討論治理，**Then** 對缺少的項目提出建議值，由維護者決定。
2. **Given** 維護者已確認這些治理條文，**When** 比對產生的 constitution，**Then** 它們不會被當成沒有依據而移除。
3. **Given** constitution 不修改，**When** 進行 `/sdd-grill`，**Then** 不詢問治理條文。
4. **Given** constitution 產生後帶有同步報告，**When** 交付文件，**Then** 報告的內容已向維護者呈現，且不在檔案中。
5. **Given** skill 移除了 spec 中沒有依據的敘述，**When** 完成該份 spec，**Then** 品質檢查已對修改後的內容重新執行並更新結果。

---

### User Story 5 - 未完成的 checklist 由維護者處理 (Priority: P3)

維護者為某份 spec 建立了 checklist，但還沒有審完。`/sdd-drive` 在實作前停下來告知，而不是讓無法提問的子 session 自行決定。

**Why this priority**: 目前沒有使用自訂 checklist，但發生時會略過維護者的審查。

**Independent Test**: 對一份有兩個未勾選項目的 spec 執行 `/sdd-drive`，確認沒有開始實作、回報列出該 checklist，勾選後再次執行會繼續。

**Acceptance Scenarios**:

1. **Given** 下一步是 implement 且 checklist 有未勾選的項目，**When** 執行 `/sdd-drive`，**Then** 不開始實作，並列出各 checklist 的未完成數量。
2. **Given** 流程因此停止，**When** 查看失敗次數，**Then** 次數沒有增加。
3. **Given** 維護者完成 checklist 並提交，**When** 再次輸入 `/sdd-drive`，**Then** 從 implement 繼續。

### Edge Cases

- 一項限制適用多個但不是全部的功能：分別保存給每一個適用的功能。
- 全專案的限制與現有 constitution 衝突：依 005 的規則指出衝突的原則，由維護者決定修改原則或調整限制。
- 維護者在確認摘要時改變某項的範圍或去處：更新後重新呈現摘要。
- 技術事項含有機密值：不記錄該值，只記錄需要什麼。
- plan 已經存在才加入或修改技術事項：不重做 plan，回報這些事項沒有套用。
- 保存的技術事項無法讀取：`/sdd-drive` 停止並回報，不當成沒有技術事項。
- 中途中斷後接續：已決定的範圍與去處不重問。

## Requirements *(mandatory)*

### Functional Requirements

**技術事項的分類與去處**

- **FR-001**: `/sdd-grill` MUST 把每項技術事項分成「限制」（維護者說死的）與「非限制」（偏好或開放的問題）。
- **FR-002**: 限制沒有說明適用範圍時，MUST 只問一題，由維護者選擇整個專案或這個功能；已說明時 MUST NOT 再問。
- **FR-003**: skill MUST NOT 討論或推薦技術選擇本身，也 MUST NOT 對非限制的事項發問。
- **FR-004**: 適用整個專案的限制 MUST 列為 constitution 原則，並依既有流程經維護者確認。
- **FR-005**: 單一功能的限制與所有非限制的事項 MUST 保存在 spec 之外、隨該 spec 入庫，並標明是否為限制。
- **FR-006**: 產生的 spec MUST NOT 包含技術事項，也 MUST NOT 以「留給 plan 決定」的形式列出它們。
- **FR-007**: 確認摘要 MUST 列出每項技術事項的內容、是否為限制與去處；維護者確認前 MUST NOT 寫入任何一項。
- **FR-008**: 保存的技術事項 MUST NOT 包含機密值。

**交給 plan**

- **FR-009**: `/sdd-drive` 執行 plan 時 MUST 把該 spec 保存的技術事項全部交給 Spec Kit 的 plan 步驟。
- **FR-010**: plan MUST 遵守每一項限制並寫明如何滿足；非限制的事項 MUST 寫明採用的決定與理由。
- **FR-011**: 限制與 constitution 或 spec 衝突，或無法遵守時，MUST 停止並回報是哪一項與原因，MUST NOT 略過它繼續。
- **FR-012**: plan 階段的回報 MUST 列出交給 plan 的技術事項。
- **FR-013**: plan 已存在時 MUST NOT 因技術事項而重做；有未套用的事項時 MUST 回報。
- **FR-014**: 保存的技術事項無法讀取時 MUST 停止並回報，MUST NOT 開始 plan。
- **FR-015**: 執行 plan 的過程 MUST NOT 修改保存的技術事項。
- **FR-016**: `/sdd-grill` 與 `/sdd-rebuild` 結束時 MUST 列出每份 spec 保存的技術事項，並說明自行執行 `/speckit-plan` 時要提供它們。

**重生舊專案**

- **FR-017**: `/sdd-rebuild` MUST 列出舊 spec 中的技術細節，並先問要全部不沿用還是逐項決定；MUST NOT 在未告知的情況下略去。
- **FR-018**: 沿用的技術細節 MUST 依 FR-001 至 FR-008 處理；捨棄的 MUST 列在確認摘要中。

**產生的文件**

- **FR-019**: 建立或修訂 constitution 時，`/sdd-grill` 與 `/sdd-rebuild` 的確認摘要 MUST 涵蓋修訂程序、版本規則與遵循檢查；缺少的項目 MUST 附建議值由維護者決定。
- **FR-020**: 維護者確認過的治理條文 MUST NOT 被當成沒有依據而移除；不修改 constitution 時 MUST NOT 詢問治理條文。
- **FR-021**: constitution 的同步報告 MUST 在提交前移除，且其內容 MUST 先出現在給維護者的回報中。
- **FR-022**: `/sdd-grill` 或 `/sdd-rebuild` 修改剛產生的 spec 後，MUST 重新執行 Spec Kit 的品質檢查並更新結果；仍有不通過的項目時 MUST 回報。

**checklist**

- **FR-023**: `/sdd-drive` 在開始 implement 前 MUST 檢查該 spec 的 checklist；有未勾選的項目時 MUST NOT 開始 implement，並 MUST 回報各 checklist 的名稱與未完成數量。
- **FR-024**: 因 checklist 停止 MUST NOT 計為失敗；skill MUST NOT 替維護者勾選。

**共通**

- **FR-025**: 本功能 MUST NOT 修改 Spec Kit 的檔案，也 MUST NOT 修改既有的 spec。
- **FR-026**: 本功能在 Windows 與 Linux MUST 有相同的行為，且 MUST 有在兩個平台的 CI 上通過的自動測試。
- **FR-027**: 修改過的 skill 文件 MUST 維持英文，其繁體中文 README MUST 同步更新。

### Key Entities

- **技術事項**: 討論或舊 spec 中出現的技術內容；屬性包含內容、是否為限制、適用範圍與去處。
- **技術限制**: 維護者說死、必須遵守的技術事項。
- **保存給 plan 的事項**: 屬於某一份 spec、與它一起入庫的技術事項清單。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 新產生的 spec 中出現的技術事項數量為 0。
- **SC-002**: 維護者說死的技術限制，100% 出現在 constitution 或對應的 plan；遺失的數量為 0。
- **SC-003**: 每項沒有說明範圍的限制，維護者只需回答 1 個問題；非限制的事項為 0 個。
- **SC-004**: 確認摘要之後，維護者為了讓 plan 收到技術事項而需要額外輸入的次數為 0（使用 `/sdd-drive` 時）。
- **SC-005**: 重生舊專案時，未告知維護者就被略去的技術細節數量為 0。
- **SC-006**: 提交的 constitution 中，留有同步報告的數量為 0，缺少任一項治理內容且維護者未曾決定的數量為 0。
- **SC-007**: 品質檢查結果與最後版本的 spec 不一致的數量為 0。
- **SC-008**: checklist 未完成就開始實作的次數為 0。
- **SC-009**: 沒有技術事項也沒有未完成 checklist 的專案，`/sdd-drive` 的步驟與停止點和本功能之前相同。

## Assumptions

- 依賴 005 sdd-grill、008 與 009 sdd-drive、012 sdd-rebuild；沒有提到的行為維持它們的規定。
- 取代 005 FR-008 中「不在追問中討論技術選型」的部分：現在可以問適用範圍，但仍不討論或推薦技術。
- 取代 `/sdd-rebuild` 不把舊 spec 的技術細節帶入、也不告知的作法。
- 既有 7 份 spec 中的技術限制保留為歷史；它的內容已是 constitution 原則 VII。
- 自行執行 `/speckit-plan` 時由維護者提供技術事項，因為本專案不修改 Spec Kit 的 skill。
- 判斷一段話是不是技術限制屬於語意判斷，無法保證每次都正確；確認摘要是維護者更正的機會。
- 不在範圍：plan 產生後等待核可（008 已接受的取捨）、執行 Spec Kit 的一致性分析、改寫既有 spec。
