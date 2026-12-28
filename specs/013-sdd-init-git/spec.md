# Feature Specification: sdd-init 補上 git repository 的建立

**Feature Branch**: `013-sdd-init-git`

**Created**: 2026-12-28

**Status**: Draft

**Input**: User description: "speckit 的流程與現在的流程做出對應，補其 speckit 進行 git init 的部份。由 /sdd-init 執行，初始 commit 只含導入的檔案。"

## User Scenarios & Testing *(mandatory)*

本功能修訂 003 sdd-init 對「專案不是 git repository」的處理；003 的 spec 保留為歷史，不修改。

Spec Kit 1.5.1 的導入指令本身不建立 repository。建立 repository 屬於官方選用的 git extension，
它在執行 constitution 之前建立 repository，並把目錄內所有檔案做成初始 commit。`/sdd-init` 沒有安裝這個 extension，
所以本專案的流程少了這一步。兩邊的對應如下：

| 階段 | Spec Kit 官方（含 git extension） | 本專案目前的流程 | 差異 |
|---|---|---|---|
| 導入 | `specify init` | `/sdd-init` | 無 |
| 建立 repository | constitution 之前自動執行 `speckit.git.initialize` | 無，維護者自行處理 | **本功能補上** |
| constitution | `/speckit-constitution` | `/sdd-grill` 或 `/sdd-rebuild` 呼叫它 | 無 |
| 功能分支 | specify 之前自動執行 `speckit.git.feature` | `/sdd-drive` 開始做每份 spec 時建立 | 時機不同，維持現狀 |
| spec | `/speckit-specify`，一次一份 | `/sdd-grill` 或 `/sdd-rebuild` 呼叫它，一次可多份 | 維持現狀 |
| plan、tasks、implement、converge | 各自的 `/speckit-*` 指令 | `/sdd-drive` 由子 session 依序執行 | 維持現狀 |
| 各階段的 commit | `speckit.git.commit`，預設關閉 | `/sdd-drive` 的子 session 進行 | 維持現狀 |

### User Story 1 - 在全新目錄一個指令完成導入與版本控制 (Priority: P1)

維護者在還不是 git repository 的目錄輸入 `/sdd-init`。導入完成後，專案已是 git repository，
並有一個只包含導入檔案的初始 commit。

**Why this priority**: 這是本功能的目的；之後的 `/sdd-drive` 需要 repository 才能建立分支與判斷變更。

**Independent Test**: 在空目錄執行 `/sdd-init`，確認目錄成為 repository、只有一個 commit、
工作區乾淨，且 commit 的檔案集合等於導入紀錄的檔案加上紀錄本身。

**Acceptance Scenarios**:

1. **Given** 不在任何 repository 內的空目錄，**When** 執行 `/sdd-init`，
   **Then** 導入完成、建立 repository 並產生一個初始 commit，回報說明這兩件事與 commit 的識別碼。
2. **Given** 不在任何 repository 內、已有維護者檔案的目錄，**When** 執行 `/sdd-init`，
   **Then** 初始 commit 只含 `/sdd-init` 建立的檔案；維護者的檔案內容不變、維持未追蹤，
   回報說明還有未提交的檔案，需由維護者自行提交。
3. **Given** 上述初始 commit，**When** 在另一個平台 clone，
   **Then** 不需額外步驟就能執行 Spec Kit 的腳本。
4. **Given** 已完成導入與初始 commit，**When** 再次執行 `/sdd-init`，**Then** 沒有任何異動，也沒有新的 commit。

---

### User Story 2 - 既有 repository 不受影響 (Priority: P1)

維護者在既有 repository 執行 `/sdd-init`，行為與現在完全相同。

**Why this priority**: 替維護者在既有歷史上 commit，或在 repository 內再建一個，都會造成難以察覺的損害。

**Independent Test**: 分別在 repository 根目錄、其子目錄、worktree 與尚無 commit 的 repository 執行，
確認沒有新的 repository、commit 與分支。

**Acceptance Scenarios**:

1. **Given** 目錄在 repository 內（根目錄、子目錄或 worktree），**When** 執行 `/sdd-init`，
   **Then** 不建立 repository、不 commit，其餘行為與 003 相同。
2. **Given** 維護者已建立 repository 但還沒有任何 commit，**When** 執行 `/sdd-init`，
   **Then** 同樣不 commit。
3. **Given** 無法確定目錄是否在 repository 內（例如 git 因擁有者不符而拒絕讀取），**When** 執行 `/sdd-init`，
   **Then** 不建立 repository，並回報原因。

---

### User Story 3 - 移除時保留版本歷史 (Priority: P2)

維護者在由 `/sdd-init` 建立 repository 的專案執行 `/sdd-init remove`，歷史完整保留。

**Why this priority**: repository 建立後可能已有維護者自己的 commit，刪除無法復原。

**Independent Test**: 導入並加入一個維護者的 commit 後執行移除，確認所有 commit 仍在。

**Acceptance Scenarios**:

1. **Given** repository 由 `/sdd-init` 建立，**When** 執行移除，
   **Then** 依 003 的規則刪除導入的檔案，repository 與所有 commit 保留；
   回報說明 repository 被保留，檔案的刪除尚未提交。

### Edge Cases

- 已建立 repository 但初始 commit 失敗（例如沒有設定作者身分、簽章失敗或 git hook 拒絕）：導入的檔案與 repository 都保留，
  回報原因與維護者可自行執行的步驟；不代為設定身分，也不略過簽章或 hook。
- 建立 repository 失敗：導入的檔案保留，回報原因與處理方式。
- 導入本身失敗：不建立 repository。
- 專案先前已導入、但仍不在 repository 內：再次執行 `/sdd-init` 時補上 repository 與初始 commit。
  導入後被維護者修改過的檔案不放入初始 commit，並逐一列出。
- 導入時被略過的既有檔案不屬於 `/sdd-init`，不放入初始 commit。

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 導入成功且能確定專案不在任何 git repository 內時，`/sdd-init` MUST 在專案目錄建立 repository。
- **FR-002**: 建立 repository 後 MUST 產生一個初始 commit，內容 MUST 只有 `/sdd-init` 建立且未被修改的檔案與導入紀錄。
- **FR-003**: 維護者原有的檔案、被略過的檔案與導入後被修改過的檔案 MUST NOT 被 commit 或加入暫存區。
- **FR-004**: 初始 commit 內的 Spec Kit 腳本 MUST 帶有執行權限，在任一平台導入皆然。
- **FR-005**: 專案已在 repository 內時（含子目錄、worktree、尚無 commit），MUST NOT 建立 repository、
  MUST NOT commit，其餘行為 MUST 與 003 相同。
- **FR-006**: 無法確定是否在 repository 內時，MUST NOT 建立 repository，並 MUST 回報原因。
- **FR-007**: MUST 使用維護者既有的 git 設定（作者身分、預設分支名稱、簽章、hook），MUST NOT 修改或繞過它們。
- **FR-008**: 建立 repository 或初始 commit 失敗時，MUST 保留已導入的檔案，並回報失敗的步驟、原因與維護者的下一步；
  MUST NOT 自動重試。
- **FR-009**: 回報 MUST 說明是否建立了 repository、是否產生初始 commit，以及是否還有未提交的檔案。
- **FR-010**: 重複執行 MUST NOT 產生額外的 commit 或異動。
- **FR-011**: 移除 MUST NOT 刪除 repository、改寫歷史或產生 commit；repository 由 `/sdd-init` 建立時 MUST 在回報中說明它被保留。
- **FR-012**: MUST NOT 安裝 Spec Kit 的 git extension；功能分支 MUST 仍只由 `/sdd-drive` 建立。
- **FR-013**: MUST NOT 設定遠端或 push。
- **FR-014**: 專案的 README 與 sdd-init 的 README MUST 說明新行為；專案的 README MUST 包含 Spec Kit 官方流程與本專案流程的對照。
- **FR-015**: 以上行為與回報內容在 Windows 與 Linux MUST 相同，且 MUST 有自動測試並在兩個平台的 CI 通過。

### Key Entities

- **初始 commit**: 由 `/sdd-init` 建立的 repository 的第一個 commit，只含導入的檔案與導入紀錄。
- **導入紀錄**: 003 定義的檔案清單與內容識別資訊；判斷哪些檔案可放入初始 commit 的唯一依據。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 在全新目錄，維護者以一個指令就得到已導入且有初始 commit 的專案，額外的手動步驟為 0。
- **SC-002**: 初始 commit 中不是由 `/sdd-init` 建立的檔案數量為 0。
- **SC-003**: 在既有 repository 執行後，新增的 commit、分支與 repository 數量為 0。
- **SC-004**: 移除後，遺失的 commit 數量為 0。
- **SC-005**: 失敗時，維護者只讀回報內容就知道原因與下一步。

## Assumptions

- 維護者已決定（2026-12-28）：由 `/sdd-init` 執行，不安裝官方 git extension；初始 commit 只含導入的檔案，
  不採官方「提交目錄內所有檔案」的做法，以免提交機密。
- 不安裝官方 extension 的原因：它會在每次 specify 之前強制建立分支，與 `/sdd-grill` 一次產生多份 spec、
  `/sdd-drive` 自行建立分支的流程重疊。
- 本功能取代 003 的 Edge Case「專案不是 git repository」與其設計文件中「不 commit、不建立 repository」的條文，但只限專案不在任何
  repository 內的情況；也修訂 003 SC-004：移除後，由 `/sdd-init` 建立的 repository 會留下。
- 初始 commit 位於維護者設定的預設分支。這是 repository 的起點，不違反「不直接 commit 到 `main`」的個人規則。
- 目錄內還有維護者未提交的檔案時，執行 `/sdd-drive` 前仍需由維護者自行提交。
- `/sdd-update` 不建立 repository，行為不變。
- 初始 commit 的訊息、失敗時的結束碼與如何記錄 repository 由誰建立，由 plan 決定。
