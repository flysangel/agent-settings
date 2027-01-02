# Feature Specification: 高風險實作由另一家模型驗證並記錄

**Feature Branch**: `026-cross-vendor-verification`

**Created**: 2027-01-01

**Status**: Draft

**Input**: User description: "每個 session 是否使用另一家模型進行驗證或檢驗避免單一模型自己說自己完成"、"應該以任務難易度來區隔，如果偏難的任務則需要別家對應的模型進行驗證，同時要記錄"。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 高風險的 spec 合併前由另一家驗證 (Priority: P1)

高風險的 spec 通過測試與對照檢查後，bot 再交給另一家的模型，對照 spec 審查實際改動。通過後才可能自動合併。
一般與機械性的 spec 不多做這一道。

**Why this priority**: 這是本功能的目的：出錯代價最大的改動，不由同一家模型自己判定完成。

**Independent Test**: 準備高風險、一般與機械性的 spec 各一份，確認只有高風險的那份由另一家驗證，且驗證通過前沒有合併。

**Acceptance Scenarios**:

1. **Given** 由 Claude 實作的高風險 spec 已通過測試與對照檢查，**When** bot 準備交付，**Then** 由 Gemini 較強的模型在全新的 session 驗證。
2. **Given** 高風險的 spec 由 agy 提供的 Claude 實作，**When** 選擇驗證者，**Then** 仍視為 Claude 實作，由 Gemini 驗證。
3. **Given** 一般或機械性的 spec，**When** bot 準備交付，**Then** 不做這道驗證，合併門檻不變。
4. **Given** 高風險的 spec 還沒有通過驗證，**When** 其他合併門檻都已通過，**Then** 不自動合併。

---

### User Story 2 - 找到問題後修正並重驗 (Priority: P1)

驗證者指出每個問題的改動位置與違反的需求。實作方同意就修正並重驗；兩家意見不同時由 bot 依證據判斷。

**Why this priority**: 驗證只有在問題會被處理時才有用，而驗證者也可能誤報，需要明確的處理方式。

**Independent Test**: 在高風險 spec 的改動中放入一個錯誤，確認它被指出、修正並重驗通過；再模擬誤報與連續不通過，確認分別由 bot 判斷並記錄，以及停下來等維護者。

**Acceptance Scenarios**:

1. **Given** 驗證找到問題且實作方同意，**When** bot 處理，**Then** 修正後重跑測試與對照檢查，再由另一家重驗。
2. **Given** 已修正並重驗 2 輪仍不通過，**When** bot 檢查，**Then** 保留 PR 等維護者。
3. **Given** 兩家對一個問題意見不同，**When** bot 判斷，**Then** 依證據決定並記錄理由。
4. **Given** 爭議涉及需求取捨或規格邊界，**When** bot 判斷，**Then** 保留 PR 等維護者確認，不自動合併。

---

### User Story 3 - 另一家無法驗證時不自動合併 (Priority: P2)

另一家不能使用時，由同一家的全新 session 驗證，並保留 PR 等維護者確認。只是用量暫時用完時，等重置後繼續。

**Why this priority**: 指定只用 Claude 的專案仍要能完成，但少了跨家驗證的高風險改動不能直接進入 `main`。

**Independent Test**: 分別在指定只用 Claude 的專案與 agy 用量用完時執行高風險的 spec，確認前者保留 PR 等維護者，後者在重置後繼續驗證。

**Acceptance Scenarios**:

1. **Given** 專案被指定只用 Claude、agy 沒有安裝或登入，或尚未通過實測，**When** 高風險的 spec 需要驗證，**Then** 由同一家的全新 session 驗證並記錄原因，PR 等維護者確認後才合併。
2. **Given** 另一家的用量暫時用完，**When** 高風險的 spec 需要驗證，**Then** 保留 PR，重置後自動繼續驗證。
3. **Given** 另一家的用量無法自動恢復，**When** bot 檢查，**Then** 停下來等維護者。

---

### User Story 4 - 事後能查到誰驗證了什麼 (Priority: P2)

維護者從 PR 與回報就能知道一份 spec 為何是高風險、由誰實作、由誰驗證，以及每個問題如何處理。

**Why this priority**: 爭議由 bot 判斷，維護者必須能事後檢查。

**Independent Test**: 完成一份有問題與爭議的高風險 spec，確認 PR、每小時總回報與結案回報都列出完整的驗證紀錄，且目標專案沒有多出紀錄檔。

**Acceptance Scenarios**:

1. **Given** 一份高風險的 spec 已驗證，**When** 維護者查看 PR 或回報，**Then** 看得到高風險的理由、兩邊使用的模型、結果與每個問題的處理方式。
2. **Given** 沒有由另一家驗證，**When** 維護者查看 PR 或回報，**Then** 看得到原因。

### Edge Cases

- 無法判斷複雜度：依 `specs/024-model-routing` 視為高風險，需要驗證。
- 驗證者改動了專案：違反只審查的限制，該次驗證不算通過。
- 驗證者只說有問題，沒有指出位置或違反的需求：不算有效的問題，需要重新驗證。

## Requirements *(mandatory)*

### Functional Requirements

**何時驗證**

- **FR-001**: 高風險的 spec 通過測試與對照檢查後，bot MUST 再交由另一家模型驗證；高風險的定義沿用 `specs/024-model-routing`。
- **FR-002**: 一般與機械性的 spec MUST NOT 增加這道驗證；原有的對照檢查 MUST 維持不變。
- **FR-003**: 驗證通過 MUST 是高風險的 spec 自動合併的額外條件。

**由誰驗證**

- **FR-004**: 是否為另一家 MUST 以模型本身所屬的廠商判斷，MUST NOT 以使用的工具判斷；Claude 實作的 MUST 由 Gemini 驗證，包含 agy 提供的 Claude。
- **FR-005**: 驗證 MUST 使用另一家較強的模型，並在全新的 session 進行。
- **FR-006**: 驗證者 MUST 對照 spec 審查實際改動，找出漏做與錯誤，且 MUST NOT 修改專案。

**發現問題**

- **FR-007**: 每個問題 MUST 指出改動位置與違反的需求。
- **FR-008**: 實作方同意的問題 MUST 修正，重跑測試與對照檢查，再由另一家重驗；最多 2 輪，超過時 MUST 保留 PR 等維護者。
- **FR-009**: 兩家意見不同時，bot MUST 依證據判斷並記錄理由；爭議涉及需求取捨或規格邊界時，MUST 保留 PR 等維護者確認。

**無法由另一家驗證**

- **FR-010**: 專案指定只用 Claude、agy 沒有安裝或登入，或尚未通過實測時，MUST 由同一家的全新 session 驗證並記錄原因，且 PR MUST 等維護者確認後才能合併。
- **FR-011**: 另一家的用量暫時用完時，MUST 保留 PR，並在重置後自動繼續驗證；無法自動恢復時 MUST 停下來等維護者。

**紀錄**

- **FR-012**: 每次驗證 MUST 記錄判定為高風險的理由、實作與驗證各使用哪一家與哪個模型、結果、每個問題的處理方式、爭議的判斷理由，以及沒有由另一家驗證的原因。
- **FR-013**: 紀錄 MUST 列在 PR、每小時總回報與結案回報，且 MUST NOT 寫入目標專案。

**共通**

- **FR-014**: 本功能在 Windows 與 Linux MUST 有相同的行為；可自動驗證的部分 MUST 有在兩個平台的 CI 上通過的自動測試。

### Key Entities

- **跨家驗證**: 由與實作者不同家的模型，對照 spec 審查實際改動。
- **問題**: 驗證者指出的漏做或錯誤，含改動位置、違反的需求與處理方式。
- **驗證紀錄**: 一份高風險 spec 的驗證過程與結果。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 沒有通過另一家驗證，也沒有經過維護者確認就合併的高風險 spec 數為 0。
- **SC-002**: 一般與機械性的 spec 因本功能增加的驗證次數為 0。
- **SC-003**: 缺少驗證紀錄的高風險 spec 數為 0。
- **SC-004**: 被指定只用 Claude 的專案，交給另一家驗證的次數為 0。
- **SC-005**: 由 bot 判斷而沒有記錄理由的爭議數為 0。

## Assumptions

- 依賴 `specs/022-bot-supervision`、`specs/024-model-routing` 與 `specs/025-bot-fresh-session`。
- 合併門檻、停下來等維護者與回報的規則沿用 `specs/022-bot-supervision`。
- 只適用於 Orca bot 監督的工作。
