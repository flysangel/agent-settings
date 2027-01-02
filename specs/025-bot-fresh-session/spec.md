# Feature Specification: bot 監督時每份 spec 使用新的 session

**Feature Branch**: `025-bot-fresh-session`

**Created**: 2027-01-01

**Status**: Draft

**Input**: User description: "當 orca bot 執行時，每個 spec 是一個 pr ，那每個 spec 會是新的一個 session 嗎? 避免多個 spec 一個 session 造成 context 爆掉"。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 每個步驟都從全新的 session 開始 (Priority: P1)

維護者把多份 spec 交給「Project Supervisor」。bot 每派出一個步驟就開一個全新的 session，前一個步驟或前一份 spec 的對話
不會帶進來，所以 spec 再多，context 也不會跨步驟或跨 spec 累積。

**Why this priority**: 這是本功能的目的。共用 session 時，做越多份 spec，context 越容易用完。

**Independent Test**: 把有兩份小型 spec 的測試專案交給 bot，確認每個步驟各有自己的 session，且沒有任何 session 做過兩個步驟。

**Acceptance Scenarios**:

1. **Given** 一份未完成的 spec，**When** bot 依序派出 plan、tasks、implement 與對照檢查，**Then** 四個步驟各使用一個全新的 session。
2. **Given** 前一份 spec 已完成，**When** bot 開始下一份，**Then** 不使用前一份 spec 的任何 session。
3. **Given** 一個步驟需要重做，**When** bot 重新派工，**Then** 使用全新的 session，不沿用原本的。
4. **Given** 新的 session 開始一個步驟，**When** 它需要知道目前進度，**Then** 從檔案與 `sdd-drive` 的紀錄取得，不需要先前的對話。

---

### User Story 2 - 大型步驟用完 context 後能接續 (Priority: P1)

單一步驟太大，session 在做完前就用完 context。bot 開新的 session 從未完成的任務接續，維護者不需要介入；
完全沒有進展時才算失敗，避免無限重試。

**Why this priority**: 每個步驟使用新的 session 仍不能保證單一步驟放得進一個 session，少了接續，大型 spec 會停住。

**Independent Test**: 準備一個在中途用完 context 的 implement，分別模擬有進展與沒有進展，確認前者接續到完成，後者在達到上限後停下來等維護者。

**Acceptance Scenarios**:

1. **Given** implement 中途用完 context 且該輪至少多完成一項任務，**When** bot 處理，**Then** 開新的 session 從未完成的任務接續，且不計為失敗。
2. **Given** 已有部分任務完成，**When** 新的 session 接續，**Then** 已完成的任務不重做。
3. **Given** 該輪沒有多完成任何任務，**When** bot 處理，**Then** 計入同一卡點最多 2 次的上限。
4. **Given** 同一卡點已達上限，**When** 再次沒有進展，**Then** 停下來等維護者。

---

### User Story 3 - session 不堆積，失敗的仍可查看 (Priority: P2)

通過驗收的步驟，它的 session 立刻關閉。失敗或未結束的 session 停止執行但保留到 PR 合併或關閉，讓維護者能查看原因。

**Why this priority**: 每份 spec 至少有 4 個 session，不關閉就會堆積；但全部立刻關閉會讓失敗的原因無從查看。

**Independent Test**: 讓一份 spec 的其中一個步驟失敗一次後完成，確認通過的 session 都已關閉、失敗的仍可查看，且 PR 合併或關閉後全部關閉。

**Acceptance Scenarios**:

1. **Given** 步驟通過驗收，**When** bot 登記結果，**Then** 立刻關閉該步驟的 session。
2. **Given** 步驟失敗或未結束，**When** bot 處理，**Then** 停止該 session 的執行但保留它。
3. **Given** 一份 spec 有保留的 session，**When** 它的 PR 合併或關閉，**Then** 關閉這些 session。

### Edge Cases

- plan、tasks 或對照檢查用完 context：這些步驟沒有完成任何任務，視為沒有進展，計入同一卡點的上限。
- 執行者說步驟已完成但驗收不符：視為失敗，保留該 session，重做時開新的。
- PR 一直沒有合併也沒有關閉：保留的 session 繼續保留，直到 PR 合併或關閉。

## Requirements *(mandatory)*

### Functional Requirements

**使用新的 session**

- **FR-001**: bot 派出的每個步驟（plan、tasks、implement、對照檢查）MUST 使用全新的 session。
- **FR-002**: 一個 session MUST 只執行一份 spec 的一個步驟，步驟結束後 MUST NOT 再用於其他步驟或其他 spec。
- **FR-003**: 重做或接續步驟時 MUST 使用全新的 session。
- **FR-004**: 進度 MUST 以檔案與 `sdd-drive` 的紀錄為準，MUST NOT 依賴先前 session 的對話。

**用完 context**

- **FR-005**: 步驟中途用完 context 時，bot MUST 開新的 session 從未完成的任務接續，且 MUST NOT 重做已完成的任務。
- **FR-006**: 該輪至少多完成一項任務時 MUST NOT 計為失敗；沒有任何進展時 MUST 計入同一卡點最多 2 次的上限，超過時 MUST 停下來等維護者。
  有進展而接續時 MUST 由同一家執行，不適用 `specs/024-model-routing` 的失敗接手；該家用量用完時依它的用量規則。

**結束後的處理**

- **FR-007**: 步驟通過驗收後，bot MUST 立刻關閉它的 session。
- **FR-008**: 步驟失敗或未結束時，bot MUST 停止該 session 的執行並保留它，在該 spec 的 PR 合併或關閉後 MUST 關閉。

**共通**

- **FR-009**: 維護者直接使用 `/sdd-drive` 時的行為 MUST NOT 改變。
- **FR-010**: 本功能在 Windows 與 Linux MUST 有相同的行為；可自動驗證的部分 MUST 有在兩個平台的 CI 上通過的自動測試。

### Key Entities

- **步驟的 session**: 執行一份 spec 的一個步驟的對話，狀態為執行中、已停止但保留，或已關閉。
- **進展**: 一輪執行後，比開始時多完成的任務。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: bot 監督期間，執行過兩個以上步驟的 session 數為 0。
- **SC-002**: 接續時重做的已完成任務數為 0。
- **SC-003**: 有進展卻因用完 context 而停下來等維護者的次數為 0。
- **SC-004**: 一份 spec 的 PR 合併或關閉後，仍未關閉的該 spec session 數為 0。
- **SC-005**: PR 合併或關閉前，維護者能查看的失敗或未結束 session 比例為 100%。

## Assumptions

- 依賴 `specs/022-bot-supervision` 與 `specs/024-model-routing`；同一卡點最多 2 次的上限與停下來等維護者的規則沿用 `specs/022-bot-supervision`。
- 只適用於 Orca bot 監督的工作。
