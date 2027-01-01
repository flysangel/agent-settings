# Feature Specification: 依任務複雜度切換 Claude 與 agy

**Feature Branch**: `023-model-routing`

**Created**: 2027-01-01

**Status**: Draft

**Input**: User description: "我還希望以後 bot 能判別任務複雜度切換 claude 或 antigravity 的模型"、"設計 orca bot 來驅動兩家 agent 的模型"。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 依複雜度選擇執行者 (Priority: P1)

bot 派出每個步驟前，先判斷複雜度，再決定交給 Claude 或 agy，以及使用哪個等級的模型。維護者能從回報看到選擇與理由。

**Why this priority**: 這是本功能的目的：把較強的模型留給需要判斷的工作，機械性的工作交給 agy。

**Independent Test**: 準備機械性、一般與高風險的 implement 各一份，在 Claude 用量充足時執行，確認分別交給 agy、中階 Claude 與較強的 Claude，
且回報列出理由。

**Acceptance Scenarios**:

1. **Given** Claude 用量充足，**When** 派出 plan 或對照檢查，**Then** 使用較強的 Claude 模型。
2. **Given** Claude 用量充足，**When** 派出 tasks，**Then** 使用中階 Claude 模型。
3. **Given** implement 是機械性的工作，**When** 派工，**Then** 交給 agy。
4. **Given** implement 涉及契約、機密、跨平台或資料遷移，**When** 派工，**Then** 使用較強的 Claude 模型。
5. **Given** 任何一個步驟，**When** 派工完成，**Then** 紀錄含有選擇的 agent、模型與理由。

---

### User Story 2 - 用量偏低時自動分流 (Priority: P1)

Claude 剩餘用量變少時，bot 把一般的實作改派給 agy；更少時，需要較強模型的步驟改用 agy 提供的 Claude Opus。流程不必停下來等重置。

**Why this priority**: 用量不足會讓整個流程停住，特別是維護者不在場時。

**Independent Test**: 模擬剩餘用量為 60%、40% 與 10%，確認一般實作與 plan 的派工對象符合規則。

**Acceptance Scenarios**:

1. **Given** Claude 剩餘未滿 50%，**When** 派出一般的 implement，**Then** 改派給 agy。
2. **Given** Claude 剩餘未滿 20%，**When** 派出 plan、對照檢查或高風險的 implement，**Then** 改用 agy 提供的 Claude Opus。
3. **Given** Claude 剩餘未滿 20% 且 agy 提供的 Claude Opus 也不足，**When** 派出這些步驟，**Then** 等待重置，不改派給 Gemini。
4. **Given** 查不到 Claude 的剩餘用量，**When** 派工，**Then** 視為偏低。

---

### User Story 3 - agy 失敗時由 Claude 接手 (Priority: P1)

agy 完成的步驟沒有通過驗收，bot 改由 Claude 接手，不再讓 agy 重試。

**Why this priority**: 避免在不適合的模型上反覆重試，浪費時間與用量。

**Independent Test**: 讓 agy 留下未完成的任務，確認下一次由 Claude 接手，且已完成的任務不重做。

**Acceptance Scenarios**:

1. **Given** agy 執行的步驟驗收失敗，**When** bot 重新派工，**Then** 由 Claude 執行，並記錄原因。
2. **Given** Claude 已接手 agy 失敗的步驟，**When** 再次失敗，**Then** 接手計為同一卡點的一次修補，不重新計數。

---

### User Story 4 - 實測通過才啟用 (Priority: P2)

正式切換之前，先讓 agy 實際做完一份機械性的 implement，通過 `sdd-drive` 驗收後才啟用。

**Why this priority**: agy 的實作品質還沒有實際驗證過。

**Independent Test**: 在沒有實測紀錄時交辦工作，確認全部由 Claude 執行；實測通過後再交辦，確認開始分派給 agy。

**Acceptance Scenarios**:

1. **Given** 還沒有通過實測，**When** bot 派工，**Then** 全部由 Claude 執行。
2. **Given** 實測沒有通過，**When** bot 回報，**Then** 說明原因並維持只用 Claude。
3. **Given** 實測通過，**When** 之後派工，**Then** 依切換規則選擇。
4. **Given** 維護者沒有要求實測，**When** bot 派工，**Then** 不自行開始實測。
5. **Given** 實測通過後更換了 agy 的模型，**When** bot 派工，**Then** 在重新實測通過之前只使用 Claude。

---

### User Story 5 - 指定專案只用 Claude (Priority: P2)

某個專案的內容不適合交給 agy 時，維護者指定它只用 Claude。

**Why this priority**: 派給 agy 代表程式碼會傳給另一家供應商，維護者必須能排除特定專案。

**Independent Test**: 指定一個專案只用 Claude，在 Claude 用量偏低時執行，確認沒有任何步驟派給 agy。

**Acceptance Scenarios**:

1. **Given** 專案被指定只用 Claude，**When** Claude 用量偏低或不足，**Then** 仍然不派給 agy，也不使用 agy 提供的 Claude。

### Edge Cases

- 沒有安裝或沒有登入 agy：全部由 Claude 執行並在回報中說明。
- 一份 implement 同時含有機械性與高風險的任務：以風險較高的為準，整個步驟交給同一個執行者。
- 步驟執行中用量才變低：不中途更換，下一個步驟才重新判斷。
- 無法判斷複雜度：視為高風險。
- Gemini 用量用完：機械性與一般的 implement 改由 Claude 執行；Claude 也不足時等待重置。

## Requirements *(mandatory)*

### Functional Requirements

**分工**

- **FR-001**: bot MUST 在每個步驟派工前判斷複雜度，並以步驟為單位選擇一個執行者。
- **FR-002**: Claude 用量充足時 MUST 依下表選擇：

  | 步驟 | 執行者 |
  |---|---|
  | plan、對照檢查 | 較強的 Claude 模型 |
  | tasks | 中階 Claude 模型 |
  | implement：機械性 | agy 的 Gemini |
  | implement：一般 | 中階 Claude 模型 |
  | implement：高風險 | 較強的 Claude 模型 |

- **FR-003**: 涉及契約、機密、跨平台或資料遷移的 implement MUST 視為高風險；設計已在 plan 寫清楚且不屬於高風險的視為一般；
  文件、改名與照既有樣式補測試等視為機械性。
- **FR-004**: 每次派工 MUST 記錄 agent、模型與理由，並列入回報。

**用量**

- **FR-005**: 每次派工前 MUST 檢查 Claude 的剩餘用量，取 5 小時與每週兩者中較少的一個。
- **FR-006**: 剩餘未滿 50% MUST 視為偏低，未滿 20% MUST 視為不足；查不到時 MUST 視為偏低。
- **FR-007**: 偏低或不足時，一般的 implement MUST 改派給 agy 的 Gemini；Gemini 用量用完時依 FR-016。
- **FR-008**: 不足時，plan、對照檢查與高風險的 implement MUST 改用 agy 提供的 Claude Opus；兩邊都不足時 MUST 等待重置，
  且 MUST NOT 改派給 Gemini。

**失敗與啟用**

- **FR-009**: agy 執行的步驟失敗一次後，MUST 改由 Claude 接手同一步驟；接手 MUST 計入 `specs/022-bot-supervision` 同一卡點最多 2 次的修補上限，
  MUST NOT 重新計數。
- **FR-010**: 在 agy 實際完成一份機械性的 implement 並通過驗收之前，MUST 只使用 Claude；唯一的例外是實測本身。
  實測 MUST 由維護者明確要求才開始，結果 MUST 記在 bot 端；更換 agy 的模型後 MUST 重新實測。
- **FR-011**: 實測沒有通過時 MUST 維持只使用 Claude，並說明原因。

**專案**

- **FR-012**: 交給 bot 監督的專案預設 MUST 可以派給 agy。
- **FR-013**: 維護者 MUST 能指定某個專案只用 Claude；指定後 MUST NOT 把該專案的任何步驟交給 agy。

**共通**

- **FR-014**: 不論選擇哪一個執行者，驗收標準與合併門檻 MUST 相同。
- **FR-015**: 本功能在 Windows 與 Linux MUST 有相同的行為；可自動驗證的部分 MUST 有在兩個平台的 CI 上通過的自動測試。

**Gemini 用量用完**

- **FR-016**: Gemini 用量用完時，機械性與一般的 implement MUST 改由 Claude 執行；Claude 剩餘未滿 20% 時 MUST 等待重置。

### Key Entities

- **複雜度**: implement 的分級，分為機械性、一般與高風險。
- **剩餘用量**: Claude 在 5 小時與每週期間內還能使用的比例。
- **派工紀錄**: 每個步驟選擇的 agent、模型與理由。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 沒有記錄理由的派工次數為 0。
- **SC-002**: 高風險的 implement 派給 Gemini 的次數為 0。
- **SC-003**: 被指定只用 Claude 的專案，派給 agy 的步驟數為 0。
- **SC-004**: 同一個步驟由 agy 連續失敗兩次的次數為 0。
- **SC-005**: agy 仍有用量時，因 Claude 用量偏低而停下來等待的一般 implement 次數為 0。

## Assumptions

- 依賴 `specs/018-speckit-dual-agents`、`specs/019-sdd-drive-slim` 與 `specs/022-bot-supervision`。
- 只適用於 Orca bot 監督的工作；維護者直接使用 `/sdd-drive` 時，仍然全程使用啟動它的那一家。
- agy 提供的 Claude 與維護者自己的 Claude 分開計算用量；它的版本可能較舊，實際品質還沒有驗證。
- 50% 與 20% 是維護者確認的起始值，還沒有實測依據。
- 派給 agy 代表專案內容會傳給另一家供應商，維護者已接受以此為預設。
