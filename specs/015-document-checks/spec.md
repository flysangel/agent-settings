# Feature Specification: 補齊 Spec Kit 對產生文件的檢查

**Feature Branch**: `015-document-checks`

**Created**: 2026-12-29

**Status**: Draft

**Input**: User description: "依 docs/speckit-conformance-review.md 修正自訂 skill 與 Spec Kit 規範的差異。" 本 spec 處理其中的 F4 至 F7。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 產生的 constitution 符合 Spec Kit 的要求 (Priority: P1)

維護者以 `/sdd-grill` 或 `/sdd-rebuild` 建立或修訂 constitution。Spec Kit 要求的治理條文都在，且都經過維護者確認；
供人審閱的同步報告（Sync Impact Report）先在回報中看到，不會留在提交的檔案裡。

**Why this priority**: constitution 約束之後的每一份文件；目前 Spec Kit 補上的治理條文可能被當成沒有依據而刪除。

**Independent Test**: 在沒有 constitution 的專案完成一次 `/sdd-grill`，過程中不提治理，確認摘要列出三項建議條文、
產生的 constitution 含有它們，且提交的檔案沒有同步報告。

**Acceptance Scenarios**:

1. **Given** 要建立或修訂 constitution，且缺少修訂程序、版本規則或遵循檢查，**When** 呈現確認摘要，
   **Then** 列出缺少項目的建議條文並標明是建議值，過程中沒有為此另外發問。
2. **Given** 維護者確認了摘要，**When** constitution 產生完成，**Then** 這些條文都在其中，沒有被當成沒有依據而刪除。
3. **Given** 維護者在摘要中修改了建議條文，**When** constitution 產生完成，**Then** 採用修改後的內容。
4. **Given** constitution 不修改，**When** 呈現確認摘要，**Then** 不列出治理條文的建議。
5. **Given** constitution 產生後帶有同步報告，**When** 提交文件，**Then** 報告的內容已在回報中呈現，且不在提交的檔案中。

---

### User Story 2 - 未完成的 checklist 會擋下實作 (Priority: P2)

維護者為某份 spec 建立了 checklist，但還沒有審完。輸入 `/sdd-drive` 後，流程在實作前停下來告知，由維護者決定先審完還是仍要繼續。

**Why this priority**: Spec Kit 此時會詢問使用者，但 `/sdd-drive` 的子 session 不能提問，維護者的審查可能被略過。目前還沒有發生過。

**Independent Test**: 對一份有兩個未勾選項目、下一步是實作的 spec 執行 `/sdd-drive`，確認沒有開始實作且列出未完成數量；
表示仍要繼續後確認實作開始；補做時確認再次停止。

**Acceptance Scenarios**:

1. **Given** 下一步是實作且 checklist 有未勾選的項目，**When** 執行 `/sdd-drive`，**Then** 不開始實作，並列出各 checklist 與未完成數量。
2. **Given** 流程因此停止，**When** 查看失敗次數，**Then** 次數沒有增加，checklist 也沒有被改動。
3. **Given** 維護者勾選了全部項目，**When** 再次執行 `/sdd-drive`，**Then** 開始實作。
4. **Given** 維護者明確表示仍要繼續，**When** 流程繼續，**Then** 這一次開始實作。
5. **Given** 上一次選擇了仍要繼續，**When** 之後再次輸入 `/sdd-drive` 而要進入實作（包括中斷後接續與補做），且仍有未勾選的項目，
   **Then** 再停止一次。
6. **Given** 維護者已選擇仍要繼續，**When** 實作碰到用量上限並由 `/sdd-drive` 自動接續，**Then** 不重新停止。

---

### User Story 3 - 品質檢查與最後的 spec 一致 (Priority: P3)

skill 比對剛產生的 spec 後，移除了沒有依據的敘述。品質檢查會對修改後的內容重新執行，讓結果與檔案一致。

**Why this priority**: 影響較小，目前沒有查到實際發生的例子。

**Independent Test**: 讓產生的 spec 含有一段沒有依據的敘述，確認 skill 移除它之後，品質檢查已重新執行並更新結果。

**Acceptance Scenarios**:

1. **Given** skill 修改了剛產生的 spec，**When** 完成該份 spec，**Then** 品質檢查已對修改後的內容重新執行並更新結果。
2. **Given** 重新執行後仍有不通過的項目，**When** skill 回報，**Then** 列出這些項目。
3. **Given** skill 沒有修改剛產生的 spec，**When** 完成該份 spec，**Then** 不重新執行品質檢查。

### Edge Cases

- 三項治理條文只缺一部分：只列出缺少的項目，既有條文不改變。
- 一份 spec 有多個 checklist：全部檢查，任何一個有未勾選的項目就停止。
- 一份 spec 沒有 checklist，或全部已勾選：不停止，行為與本功能之前相同。

## Requirements *(mandatory)*

### Functional Requirements

**constitution**

- **FR-001**: `/sdd-grill` 與 `/sdd-rebuild` 建立或修訂 constitution 時，MUST 檢查是否缺少修訂程序、版本規則或遵循檢查。
- **FR-002**: 有缺少的項目時，MUST 以 Spec Kit 的內容為底稿提出建議條文，列在確認摘要並標明是建議值；MUST NOT 為此另外發問。
- **FR-003**: 維護者確認摘要即為同意建議條文；確認過的條文 MUST NOT 被當成沒有依據而刪除。
- **FR-004**: constitution 不修改時，MUST NOT 列出治理條文的建議。
- **FR-005**: 同步報告的內容 MUST 在回報中呈現，並 MUST 在 commit 前從檔案移除。

**checklist**

- **FR-006**: `/sdd-drive` 開始實作前 MUST 檢查該 spec 的所有 checklist；有未勾選的項目時 MUST 停止，並列出各 checklist 與未完成數量。
- **FR-007**: 因 checklist 停止 MUST NOT 計為失敗；skill MUST NOT 替維護者勾選。
- **FR-008**: 維護者 MUST 能勾選後再執行，或明確表示仍要繼續。
- **FR-009**: 仍要繼續 MUST 只對這一次有效；之後每次輸入 `/sdd-drive` 而要進入實作時，仍有未勾選的項目 MUST 再停止一次。
- **FR-010**: 用量上限後由 `/sdd-drive` 自動接續的實作 MUST 視為同一次，MUST NOT 重新停止。

**品質檢查**

- **FR-011**: `/sdd-grill` 與 `/sdd-rebuild` 修改剛產生的 spec 後，MUST 重新執行 Spec Kit 的品質檢查並更新結果；仍有不通過的項目時 MUST 回報。

**共通**

- **FR-012**: 本功能 MUST NOT 修改既有的 spec 與 Spec Kit 的檔案。
- **FR-013**: 本功能在 Windows 與 Linux MUST 有相同的行為，且 MUST 有在兩個平台的 CI 上通過的自動測試。
- **FR-014**: 修改的 skill 文件 MUST 維持英文，其繁體中文 README MUST 更新以說明本功能。

### Key Entities

- **治理條文**: constitution 中的修訂程序、版本規則與遵循檢查。
- **同步報告**: 產生 constitution 時供人審閱的暫時內容，不屬於 constitution。
- **checklist**: 屬於某一份 spec、由維護者審查的項目清單。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 建立或修訂後的 constitution，缺少任一項治理條文而維護者沒有在摘要中看到的數量為 0。
- **SC-002**: 維護者確認過卻沒有出現在 constitution 的治理條文數量為 0。
- **SC-003**: 為了補齊治理條文，維護者需要另外回答的問題數為 0。
- **SC-004**: 提交的 constitution 中留有同步報告的數量為 0。
- **SC-005**: checklist 有未勾選的項目，且維護者沒有表示仍要繼續時，開始實作的次數為 0。
- **SC-006**: 品質檢查結果與最後版本的 spec 不一致的數量為 0。

## Assumptions

- 依賴 `specs/005-sdd-grill`、`specs/008-sdd-drive` 與 `specs/012-rebuild-from-specs`；沒有提到的行為維持它們的規定。
- 治理條文在確認摘要中同意後才寫入，與 Spec Kit 推斷後直接寫入不同。理由：constitution 原則 IV 要求先確認再寫入。
- 仍要繼續只對一次有效，與 Spec Kit 每次執行都重新詢問一致。
- 自動接續不重新停止的理由：維護者當時可能不在，停止會讓 `specs/008-sdd-drive` 的自動接續失去作用。
- 不在範圍：技術內容的去處，由 `specs/014-tech-placement` 處理。
