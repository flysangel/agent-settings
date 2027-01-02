# Feature Specification: bot 監督精簡

**Feature Branch**: `030-bot-supervision-trim`

**Created**: 2027-01-02

**Status**: Draft

**Input**: User description: "以過度設計的角度檢視 agent-settings 現有的所有規格與實作並重新設計，去除 AI 產生的過度複雜與重複造輪。"、"要在規則自律與程式可靠取得平衡"、"當我使用 orca bot 時，sdd-drive 到 push PR 都由 bot 完成"。本 spec 處理其中 Orca bot 的監督。

本功能依賴 `specs/028-sdd-drive-trim` 與 `specs/022-bot-supervision`，並取代其中與本 spec 不同的行為。

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 交給 bot 後做到合併，程式只管不能出錯的部分 (Priority: P1)

維護者把專案交給 bot。bot 依序把每份 spec 的步驟派出去，完成後推送、開 PR，門檻全部通過時自動合併，再繼續下一份。推送、開 PR、合併門檻的檢查與合併仍由程式執行，因為它們做錯無法復原；背景巡檢也由程式執行，因為它必須在不喚醒模型的情況下進行。

**Why this priority**: 這是 bot 監督的目的；保留程式的部分正是不能靠自律的部分。

**Independent Test**: 把一份沒有任何需要確認事項的 spec 交給 bot，確認它被推送、開 PR 並自動合併，且合併前三項門檻都被檢查過。

**Acceptance Scenarios**:

1. **Given** 專案已交給 bot 且有尚未完成的 spec，**When** bot 監督，**Then** 每個步驟到推送與開 PR 都由 bot 完成，維護者不需要動手。
2. **Given** 一份 spec 的 PR 已開，且 `sdd-drive` 判定完成、CI 全部通過、受保護的檔案沒有被改，**When** 沒有需要維護者確認的事項，**Then** bot 自動合併並開始下一份 spec。
3. **Given** `sdd-drive` 沒有判定完成，或 CI 沒有全部通過，或受保護的檔案被改，**When** bot 嘗試合併，**Then** 合併被拒絕。
4. **Given** bot 宣稱門檻已通過但實際沒有，**When** 進行合併，**Then** 合併仍被拒絕，因為門檻由程式檢查而不採信 bot 的說法。
5. **Given** bot 沒有被喚醒，**When** 到了巡檢的時間，**Then** 巡檢照常執行。

---

### User Story 2 - 計時、紀錄與回報改由 bot 依規則處理 (Priority: P1)

提問後等多久沒有回覆才自行介入、介入了什麼、每小時與結案時回報什麼、如何交付與撤回一份 spec，都寫在 bot 的規則文件裡，由 bot 自己遵守，不再由程式執行。

**Why this priority**: 這些行為做錯可以復原，也不涉及執行者自評；寫成程式是過度設計的主要來源。

**Independent Test**: 檢視 bot 的規則文件與程式，確認這四類行為只出現在規則文件，程式中沒有對應的指令。

**Acceptance Scenarios**:

1. **Given** bot 向維護者提問，**When** 超過規則訂的時間沒有回覆，**Then** bot 依規則自行介入並記錄，這個計時不是由程式執行。
2. **Given** bot 做了介入，**When** 回報，**Then** 回報含這次介入的問題、選項、採取的作法與理由。
3. **Given** 到了每小時回報或結案的時間，**When** bot 回報，**Then** 內容依規則文件的規定撰寫。
4. **Given** 維護者要交付或撤回一份 spec，**When** 告訴 bot，**Then** bot 依規則處理，沒有對應的程式指令。

---

### User Story 3 - 自行決定的事項決定是否等維護者確認 (Priority: P1)

bot 把每份 spec 實作時自行決定的事項列在 PR 與結案回報。其中有 A 到 D 類（對需求的解讀、對外的介面、保存下來的資料、機密與權限）時，bot 照樣推送並開好 PR，但等維護者確認後才合併；只有 E 到 G 類時照常自動合併。

**Why this priority**: 最難回頭的決定不應該在維護者看到之前合併。

**Independent Test**: 分別交付一份只有 E 到 G 類、與一份含 A 類事項的 spec，確認前者自動合併，後者的 PR 已開但停在等待確認。

**Acceptance Scenarios**:

1. **Given** 一份 spec 有自行決定的事項，**When** bot 開 PR，**Then** PR 列出全部項目與各自的類別。
2. **Given** 其中有 A 到 D 類的任一項，**When** 門檻全部通過，**Then** PR 已推送並開好，bot 不合併，並通知維護者等待確認。
3. **Given** 只有 E 到 G 類，**When** 門檻全部通過，**Then** bot 自動合併。
4. **Given** 有 A 到 D 類的事項，**When** 該 spec 進行中，**Then** 實作與測試照常完成，不因此提前停止。
5. **Given** 維護者確認了等待中的 PR，**When** bot 收到確認，**Then** bot 合併並繼續下一份 spec。
6. **Given** bot 自己也做了裁量，**When** 結案回報，**Then** 執行者自行決定的事項與 bot 自己的裁量分開列出。

---

### User Story 4 - 三份草稿改成三條規則 (Priority: P2)

模型分派、全新 session 與跨家驗證三份 spec 草稿已刪除，不實作。它們要達到的效果改由 bot 規則文件中的三條規則提供：依複雜度派工並在失敗或用量用完時改派；步驟用完 context 時開新的 session 接續；高風險的 PR 先請另一家模型唯讀審查，意見附在 PR，仍由維護者確認後合併。

**Why this priority**: 三份草稿共 39 條需求，來源只有幾句話；規則足以達到原本想要的效果。

**Independent Test**: 檢視 bot 的規則文件有這三條規則，且專案中沒有那三份草稿、也沒有為它們新增程式。

**Acceptance Scenarios**:

1. **Given** 一個機械性的步驟，**When** bot 派工，**Then** 派給 agy；其餘的步驟派給 Claude。
2. **Given** agy 執行的步驟失敗一次，**When** bot 重派，**Then** 改由 Claude 執行同一個步驟。
3. **Given** 其中一家遇到用量上限，**When** bot 派工，**Then** 改派另一家。
4. **Given** 步驟中途用完 context，**When** bot 處理，**Then** 開新的 session 從未完成的任務接續。
5. **Given** 一個高風險的 PR，**When** 門檻通過，**Then** bot 請另一家模型唯讀審查並把意見附在 PR，且等維護者確認後才合併。
6. **Given** 三份草稿已刪除，**When** 查看專案的 spec，**Then** 沒有模型分派、全新 session 與跨家驗證的 spec，也沒有為它們新增的程式。

---

### Edge Cases

- 另一家模型無法使用時的高風險 PR：沒有唯讀審查的意見，PR 照樣等維護者確認，並說明沒有審查的原因。
- 兩家都遇到用量上限：bot 回報並等到用量重置的時間後自動接續一次；仍然失敗才停下來等維護者。
- 一份 spec 沒有自行決定事項的紀錄：視為異常，PR 照樣推送並開好，但等維護者確認後才合併，不自動合併。
- 執行者把應屬 A 到 D 類的事項歸到 E 到 G 類：bot 審閱清單時發現就改以較前面的類別處理。
- 等待確認的 PR 還沒合併時：bot 不開始下一份 spec，因為每份 spec 都從最新的主分支開始。

## Requirements *(mandatory)*

### Functional Requirements

**留在程式**

- **FR-001**: 推送與開 PR MUST 由程式執行。
- **FR-002**: 合併前 MUST 由程式確認三項門檻：`sdd-drive` 判定該 spec 完成、CI 全部通過、受保護的檔案沒有被改；任一項不符 MUST 拒絕合併。
- **FR-003**: 合併門檻 MUST NOT 採信 bot 或執行者的說法。
- **FR-004**: 背景巡檢 MUST 在不喚醒模型的情況下執行。

**改成規則**

- **FR-005**: 提問的計時與逾時後的自行介入 MUST 由 bot 依規則文件處理，MUST NOT 由程式執行。
- **FR-006**: 介入的紀錄、每小時回報與結案回報 MUST 由 bot 依規則文件撰寫，MUST NOT 由程式產生。
- **FR-007**: 交付與撤回一份 spec MUST 由 bot 依規則文件處理，MUST NOT 有對應的程式指令。

**分工**

- **FR-008**: 專案交給 bot 時，從每個步驟到推送與開 PR MUST 都由 bot 完成。
- **FR-009**: 門檻全部通過且沒有需要維護者確認的事項時，bot MUST 自動合併並繼續下一份 spec。

**自行決定的事項**

- **FR-010**: bot MUST 把每份 spec 自行決定的事項列在 PR 與結案回報，並標明類別。
- **FR-011**: 出現 A 到 D 類任一項，或該 spec 沒有自行決定事項的紀錄時，bot MUST 照常推送並開 PR，且 MUST 等維護者確認後才合併。
- **FR-012**: 只有 E 到 G 類時 MUST NOT 影響自動合併。
- **FR-013**: 有 A 到 D 類的事項時，實作與測試 MUST 照常完成。
- **FR-014**: 執行者自行決定的事項與 bot 自己的裁量紀錄 MUST 分開列出，MUST NOT 互相取代。

**三份草稿**

- **FR-015**: 模型分派、全新 session 與跨家驗證三份草稿已刪除，由 FR-016 到 FR-018 的三條規則取代；MUST NOT 為它們新增程式，也 MUST NOT 重新建立它們的 spec。
- **FR-016**: bot 的規則文件 MUST 規定：機械性的步驟派給 agy，其餘派給 Claude；agy 失敗一次改由 Claude；遇到用量上限改派另一家；兩家都遇到用量上限時，等到用量重置的時間後自動接續一次，仍然失敗才停下來等維護者。
- **FR-017**: bot 的規則文件 MUST 規定：步驟用完 context 時，開新的 session 從未完成的任務接續。
- **FR-018**: bot 的規則文件 MUST 規定：高風險的 PR 先請另一家模型唯讀審查並把意見附在 PR。
- **FR-019**: 高風險的實作的 PR MUST 等維護者確認後才能合併；另一家模型的意見只供維護者參考。

**重複與跨平台**

- **FR-020**: bot 監督與 `sdd-drive` 之間重複的部分 MUST 在本功能處理屬於 bot 監督的一側。
- **FR-021**: 本功能在 Windows 與 Linux MUST 有相同的行為。

### Key Entities

- **合併門檻**: 三項由程式確認的條件，決定一個 PR 能不能合併。
- **bot 的規則文件**: bot 自己遵守的規則，包含派工、計時、介入、回報、交付與撤回。
- **自行決定的事項**: 執行者在 implement 時留下的紀錄（定義見 `specs/028-sdd-drive-trim`），依類別決定是否等維護者確認。
- **bot 的裁量紀錄**: bot 自己在監督中做的取捨，與執行者的紀錄分開。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 三項門檻未全部通過卻被合併的 PR 數為 0。
- **SC-002**: 含 A 到 D 類事項或沒有自行決定事項的紀錄、卻沒有經過維護者確認就合併的 PR 數為 0。
- **SC-003**: 只有 E 到 G 類事項、其他門檻都通過，卻停下來等維護者的 PR 數為 0。
- **SC-004**: 高風險的實作沒有經過維護者確認就合併的 PR 數為 0。
- **SC-005**: 計時、介入紀錄、回報、交付與撤回這四類行為，由程式執行的數量為 0。
- **SC-006**: 為三份已刪除的草稿新增的程式行數為 0。
- **SC-007**: 有自行決定的事項、但 PR 沒有列出的 spec 數為 0。

## Assumptions

- 規則由 bot 自律遵守，可靠度低於程式；這是刻意的取捨，只有做錯無法復原、不能採信執行者說法、或必須不喚醒模型的行為才留在程式（constitution 原則 IX）。
- 「機械性」與「高風險」由 bot 判斷；高風險的範圍沿用 constitution 原則 VIII（契約、機密、跨平台、資料遷移，以及無法判斷複雜度的）。
- 另一個分支草擬的分層與去重 spec 已作廢，不與本功能並行。
- 維護者自己使用 `/sdd-drive` 時不經過 bot，推送與 PR 由維護者處理（見 `specs/028-sdd-drive-trim`）。
- 既有的重試上限、不可越界的紅線與一份 spec 一個 PR 的規定沿用 `specs/022-bot-supervision`，不在本功能變更。
