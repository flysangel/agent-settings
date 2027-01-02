# Feature Specification: sdd-drive 精簡並記錄自行決定的事項

**Feature Branch**: `028-sdd-drive-trim`

**Created**: 2027-01-02

**Status**: Draft

**Input**: User description: "以過度設計的角度檢視 agent-settings 現有的所有規格與實作並重新設計，去除 AI 產生的過度複雜與重複造輪。"、"我希望 sdd 過程能在實作的過程中，持續記錄遇到、但提示詞裡沒提到的品味與設計決策，最後輸出給我，並附上針對每一項考慮過的其他選項。" 本 spec 處理其中的 `sdd-drive`。

本功能依賴 `specs/019-sdd-drive-slim`，並取代其中與本 spec 不同的行為。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 登記與驗收照舊，附加功能移除 (Priority: P1)

維護者輸入 `/sdd-drive`，每份 spec 依序完成 plan、tasks、implement、測試與對照檢查。步驟仍要先登記、後驗收，是否完成只看檔案、版本紀錄與測試結果，不採信執行者的說法。與驗收無關的附加功能不再存在。

**Why this priority**: 驗收是 `sdd-drive` 存在的理由；移除附加功能時不能削弱它。

**Independent Test**: 以一份 spec 走完所有步驟，確認每一步都經過登記與驗收、測試由 `sdd-drive` 親自執行，且已移除的附加功能不再出現。

**Acceptance Scenarios**:

1. **Given** 有一份尚未完成的 spec，**When** 維護者輸入 `/sdd-drive`，**Then** 它依 plan、tasks、implement、測試、對照檢查的順序完成。
2. **Given** 執行者宣稱完成但檔案狀態不符，**When** 驗收該步驟，**Then** 判為失敗並說明原因。
3. **Given** 執行者改動了 constitution、spec 或其他受保護的檔案，**When** 驗收該步驟，**Then** 判為失敗。
4. **Given** 有一個步驟尚未結束，**When** 嘗試開始另一個步驟，**Then** 被拒絕。
5. **Given** 任務全部完成且測試通過，但對照檢查沒有做過，**When** 判定該 spec，**Then** 不算完成。
6. **Given** 技術內容的文件在 plan 完成後被修改，**When** 維護者輸入 `/sdd-drive`，**Then** `sdd-drive` 不追蹤也不阻擋，是否重做 plan 由維護者決定。

---

### User Story 2 - 實作時記下自行決定的事項 (Priority: P1)

執行 implement 的 agent 遇到文件都沒有規定、換一個人做可能會選不一樣的地方時，在做出決定的當下記下來：決定了什麼、文件哪裡沒規定、實際比較過哪些做法、為什麼這樣選、屬於哪一類。紀錄留在該 spec 的資料夾並隨步驟提交，換 session 或換另一家模型都不會遺失。

**Why this priority**: 維護者需要知道哪些地方不是自己決定的，才能在難以回頭之前調整。

**Independent Test**: 以一份刻意留下空白的 spec 執行 implement，確認該 spec 的資料夾出現紀錄，每一項都有規定的內容，且已隨步驟提交。

**Acceptance Scenarios**:

1. **Given** implement 中遇到文件沒有規定、有多種合理做法的地方，**When** 執行者做出決定，**Then** 當下記進該 spec 資料夾的紀錄。
2. **Given** 某個地方只有一種合理做法、照專案既有慣例做，或文件已經規定，**When** 執行者處理它，**Then** 不記錄。
3. **Given** 執行者沒有比較過其他做法，**When** 記錄該項，**Then** 照實寫明沒有比較，不事後補上。
4. **Given** 執行者遇到需要自行決定的地方，**When** 做出決定，**Then** 記下後繼續，不停下來詢問維護者。
5. **Given** 唯一可行的做法會違反 spec 或 constitution，**When** 執行者發現，**Then** 停止並回報，不當成自行決定記錄後繼續。
6. **Given** implement 結束時沒有任何自行決定的事項，**When** 查看紀錄，**Then** 寫明沒有，不湊數。
7. **Given** implement 步驟結束，**When** 查看該步驟的提交，**Then** 紀錄已包含在內。

---

### User Story 3 - 結束時看到完整的清單 (Priority: P2)

`/sdd-drive` 結束時，維護者看到每份 spec 自行決定的事項，以繁體中文列出，最難回頭的類別排在最前面。維護者自己輸入 `/sdd-drive` 時，它做到實作完成與提交就停，推送與 PR 由維護者接手。

**Why this priority**: 紀錄要被看到才有用；排序讓維護者先看最重要的。

**Independent Test**: 執行完一份有多類紀錄的 spec，確認結束時的回報依規定的順序列出全部項目，且沒有任何推送或 PR。

**Acceptance Scenarios**:

1. **Given** 有多類自行決定的事項，**When** `/sdd-drive` 結束，**Then** 回報先列 A 到 D 類，再列 E、F 類，最後列 G 類且每項一行。
2. **Given** 處理了多份 spec，**When** `/sdd-drive` 結束，**Then** 每份 spec 的項目分開列出。
3. **Given** 維護者自己輸入 `/sdd-drive`，**When** 全部完成，**Then** 變更已提交，沒有推送也沒有開 PR。

---

### Edge Cases

- implement 中途中斷後由另一個 session 接續：先前記下的項目保留，新的項目接在後面。
- 同一個決定影響多個檔案：記一項並列出相關的檔案（待確認：討論中沒有決定，這是預設的處理方式）。
- 執行者不確定某項屬於哪一類：歸入較前面（較難回頭）的類別（待確認：討論中沒有決定，這是預設的處理方式）。
- 既有專案中任務已全部勾選的 spec：與其他 spec 相同處理，不再有特殊認定。
- 紀錄檔被執行者以外的步驟改動：不屬於受保護的檔案，不因此判為失敗（待確認：討論中沒有決定，這是預設的處理方式）。

## Requirements *(mandatory)*

### Functional Requirements

**保留**

- **FR-001**: `sdd-drive` MUST 保留查詢狀態、登記開始、回報結束、執行測試、放棄步驟與步驟紀錄。
- **FR-002**: 步驟是否完成、測試是否通過與 spec 是否完成 MUST 由 `sdd-drive` 判定，MUST NOT 採信執行者的說法。
- **FR-003**: 測試 MUST 由 `sdd-drive` 親自執行。
- **FR-004**: 受保護的檔案被執行者改動時 MUST 判為失敗。
- **FR-005**: 同一時間 MUST 只有一個未結束的步驟。
- **FR-006**: 對照檢查沒有做過的 spec MUST NOT 判為完成。

**移除**

- **FR-007**: MUST 移除技術內容文件的套用追蹤，以及記下「plan 維持原樣」的功能。
- **FR-008**: MUST 移除每個步驟的模型與選擇理由的紀錄。
- **FR-009**: MUST 移除既有基準的特殊認定；所有 spec 以相同的標準判定完成。

**自行決定的事項**

- **FR-010**: implement 的執行者遇到 spec、plan、tasks 與 constitution 都沒有規定、換一個人做可能會選不一樣的地方時，MUST 在做出決定的當下記錄。
- **FR-011**: 只有一種合理做法的、照專案既有慣例做的、文件已經規定的 MUST NOT 記錄。
- **FR-012**: 紀錄 MUST 放在該 spec 資料夾的一個檔案，並隨步驟一起提交。
- **FR-013**: 每一項 MUST 寫明：決定了什麼與所在的檔案；文件哪裡沒有規定；當時實際比較過的其他做法；選擇的理由；所屬類別。
- **FR-014**: 沒有比較過其他做法時 MUST 照實寫明，MUST NOT 事後補上。
- **FR-015**: 每一項 MUST 歸入下列七類之一：
  - A 對需求的解讀：spec 有兩種讀法，或沒有提到的情況
  - B 對外的介面：指令名稱與參數、輸出欄位、結束碼、設定欄位
  - C 保存下來的資料：紀錄的格式與位置、檔案命名
  - D 機密與權限：機密的認定、驗證資訊、會影響外部的行為
  - E 預設值與錯誤處理
  - F 測試的取捨
  - G 內部結構
- **FR-016**: 執行者 MUST NOT 因自行決定的事項停下來詢問，記下後繼續。
- **FR-017**: 唯一可行的做法會違反 spec 或 constitution 時 MUST 停止並回報，MUST NOT 當成自行決定的事項。
- **FR-018**: 沒有任何一項時 MUST 寫明沒有，MUST NOT 湊數。
- **FR-019**: plan 步驟 MUST NOT 另外要求這項紀錄。

**回報與範圍**

- **FR-020**: `/sdd-drive` 結束時 MUST 以繁體中文列出每份 spec 的全部項目：A 到 D 類在前，E、F 類其次，G 類在最後且每項一行。
- **FR-021**: 維護者自己輸入 `/sdd-drive` 時，`sdd-drive` MUST 只做到實作完成與提交，MUST NOT 推送或開 PR。

**跨平台與兩家對等**

- **FR-022**: 本功能在 Windows 與 Linux MUST 有相同的行為，在 Claude 與 agy MUST 都能使用。

### Key Entities

- **步驟紀錄**: `sdd-drive` 自己保存的紀錄，記載每份 spec 的步驟是否開始、結束與結果，是判定下一步與是否完成的依據。
- **自行決定的事項**: implement 執行者的紀錄，每份 spec 一份，每一項含決定、位置、文件的空白、比較過的做法、理由與類別。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 執行者宣稱完成但實際不符、卻被判為完成的步驟數為 0。
- **SC-002**: 沒有做過對照檢查就被判為完成的 spec 數為 0。
- **SC-003**: 缺少任一規定內容（決定與檔案、文件的空白、比較過的做法、理由、類別）的紀錄項目數為 0。
- **SC-004**: implement 步驟結束後，沒有隨步驟提交的紀錄數為 0。
- **SC-005**: 維護者自己輸入 `/sdd-drive` 時，由它進行的推送與 PR 數為 0。
- **SC-006**: 結束時的回報中，G 類排在 A 到 F 類之前的次數為 0。

## Assumptions

- plan 階段的決定、理由與其他做法已由 Spec Kit 的 plan 產出記錄，所以只要求 implement 記錄。
- 紀錄由執行者自己撰寫；它是給維護者的資訊，不是驗收的依據，`sdd-drive` 不判定它的內容是否正確。
- 類別的用途是排序，以及讓監督者決定是否等維護者確認（見 bot 監督精簡的 spec）。
- 技術內容的文件仍然存在並由做 plan 的 agent 閱讀；只是不再追蹤 plan 是否套用了每一項。
