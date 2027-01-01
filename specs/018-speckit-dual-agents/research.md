# Research: Spec Kit 同時導入 Claude 與 agy

實測日期 2027-01-01，Linux，`specify-cli` 1.5.1（當時的最新穩定版），另以 1.2.6 與 1.4.3 對照。
所有實測都在暫存目錄進行，以 `uv tool run --from specify-cli==<版本> specify …` 執行。Windows 沒有在本機實測，由 CI 的真實工具測試涵蓋。

## Plan input 逐項對照

| 標籤 | 項目 | 處理 |
|---|---|---|
| not-a-constraint | 以 Spec Kit 官方的 agy integration 與 claude 並存 | **採用**，見 R1 |
| not-a-constraint | 1.5.1 實測需要 `--force` | **採用**，重新實測相符，見 R1 |
| not-a-constraint | 只新增 `.agents/skills/speckit-*` 並更新 `.specify/integration.json` | **採用，並補正一點**：實測還會新增 `.specify/integrations/agy.manifest.json`。它是官方工具的檔案，一併導入，見 R1 |

這一項已與 constitution 及 spec 比對，沒有衝突：檔案由官方工具產生（原則 I、FR-002），
刻意啟用並存的理由已寫在 spec 的 Assumptions（原則 I 要求寫明理由）。

## R1. 產生兩家檔案的方式

**Decision**: 在專案外的同一個暫存目錄，以同一個版本依序執行兩個官方指令：

1. `specify init --here --non-interactive --ignore-agent-tools --integration claude --script sh`（現有做法，不變）
2. `specify integration install agy --script sh --force`

**Rationale**: 實測結果：

- 不加 `--force` 時第 2 步以結束碼 1 拒絕，且不改動任何檔案；加上後成功，預設 integration 仍是 `claude`。
- 第 2 步新增 9 個 `.agents/skills/speckit-*/SKILL.md`（與 Claude 的 9 個名稱相同）與 `.specify/integrations/agy.manifest.json`，
  只改寫 `.specify/integration.json`。Claude 的 skill、範本、腳本與 `init-options.json` 逐位元組不變。
- `PATH` 上沒有 agy 與 claude 時第 2 步仍然成功，不需要 `--ignore-agent-tools`（它也沒有這個選項），符合 FR-004。
- 沒有在家目錄寫入 uv 以外的檔案。1.2.6 與 1.4.3 也支援同樣的指令。

因為 `--force` 只在暫存目錄使用，它的作用只有允許並存，不會覆蓋專案內的任何檔案。

**Alternatives considered**:

- 在專案內直接執行 `integration install`：無法在寫入前判斷衝突，也無法保證失敗時不改動專案（FR-010、FR-011）。
- 兩個暫存目錄各執行一次 `specify init`：得到兩份不同的 `integration.json`、`init-options.json` 與 manifest，必須由本專案合併，等於手寫官方檔案。
- 把 `.claude/skills` 的檔案複製成 agy 的：兩家的 frontmatter 不同，也違反 FR-002。

## R2. 判斷兩家能否並存

**Decision**: 第 2 步之後、寫入專案之前檢查，任一項不成立就停止：

1. 第 2 步的結束碼是 0。
2. 第 1 步產生的檔案都還在，且除了 `.specify/integration.json` 之外內容不變。
3. `.specify/integration.json` 的 `installed_integrations` 同時包含 `claude` 與 `agy`。
4. 兩家的 `speckit-*` skill 名稱集合相同且不為空。

**Rationale**: 第 1、2 項對應「拒絕並存」與「互相衝突」（FR-010），第 4 項直接保證 SC-001。檢查的是產出，不解析官方工具的訊息文字，未來改版時不易誤判。
結束碼沿用 4（官方工具執行失敗，專案沒有異動），但輸出專屬的摘要，不說成網路問題。逾時或 `uv` 無法啟動時仍用原本的訊息。

**Alternatives considered**: 新增結束碼：呼叫端的處理相同，只需要原因不同，不值得增加。只看結束碼：第二步若覆寫了共用檔案就察覺不到。

## R3. 導入紀錄如何表示兩家

**Decision**: `schema` 維持 1，`init_options` 有兩個合法值：

- 只有 Claude：`{"integration": "claude", "script": "sh"}`（既有格式，原樣保留）
- 兩家：`{"integrations": ["claude", "agy"], "script": "sh"}`

每個檔案屬於哪一家由路徑決定（見 [data-model.md](./data-model.md)），不另存欄位。

**Rationale**: 既有紀錄不需要轉換就能讀取，未更新的專案紀錄位元組不變。是否導入兩家由紀錄判定，不看檔案是否存在：
維護者自己的 agy skill 不會被誤認為已導入，維護者刪掉檔案也不會讓每次執行都重新補上。
舊版 sdd-init 讀到新格式時，依既有規則停止且不改動專案。路徑已經唯一決定歸屬，另存欄位只會多一種不一致的可能。

**Alternatives considered**: `schema` 升為 2：兩種格式都要支援，效果相同但分支更多。每筆加 `agent` 欄位：理由如上。

## R4. 只導入過 Claude 的專案

**Decision**: `/sdd-update` 負責補上 agy；即使版本相同，也走與一般更新相同的規劃與套用流程。
`/sdd-init` 對已完整導入、只有 Claude 的專案不改動 Spec Kit 檔案，只多輸出一行請維護者執行 `/sdd-update`。
被中斷、只有 Claude 的導入，`/sdd-init` 仍以原版本完成 Claude 的部分，再輸出同一行。

**Rationale**: 補上 agy 必須改寫 `.specify/integration.json`，而 `/sdd-init` 保證不改寫既有檔案（003、FR-003）；`/sdd-update` 本來就負責改寫未被修改的檔案。
共用同一個流程，改過的檔案自然依既有規則保留並附比對副本（US2 情境 4）。

版本相同時 Claude 的 manifest 因為含產生時間而會列為 `updated`；這是官方工具的產出，與一般更新相同，不特別處理。

專案比最新穩定版還新時不補，只說明原因：以最新穩定版產生等於降版，並使兩家版本不同（004 的不降版、SC-002）。等最新穩定版追上後再執行即可。

**Alternatives considered**: 讓 `/sdd-init` 也能補：需要放寬「不改寫」的保證。版本相同時只寫 agy 的檔案：`integration.json` 仍要改，會多出一套規則。

## R5. 中途失敗時還原

**Decision**: 寫入階段發生 `OSError` 或 `KeyboardInterrupt` 時，把專案還原到這次執行前的狀態，再回報失敗（結束碼 1；`KeyboardInterrupt` 還原後照常往外拋）。

- 寫入前把將被取代或刪除的檔案（含舊的比對副本與紀錄）備份到專案外的暫存目錄，並記下相關路徑的 index 項目。
- 還原時只刪除這次確實建立的檔案與目錄；index 以 `git update-index --index-info` 恢復記下的項目。紀錄最後還原。
- 還原本身也失敗時，保留狀態為 `applying` 的紀錄、列出無法還原的路徑，並說明再次執行會完成。
- 程序被強制結束或斷電時無法還原，沿用既有的 `applying` 紀錄，由下一次執行完成。

**Rationale**: FR-011 與「補上 agy 的途中失敗」要求不留下一部分，003 與 004 目前是保留部分檔案、等下次補齊，因此這一點由本 spec 取代。
還原涵蓋導入與更新兩個指令，兩者共用一份程式。導入已完成、只有建立 repository 或 commit 失敗（結束碼 5）不是部分導入，維持 013 的規定，不還原。

**Alternatives considered**: 只靠 `applying` 紀錄：不符合 FR-011。先建立整份新目錄再一次換上：`.specify/` 與兩個 skill 目錄都含有維護者的檔案，無法整個換掉。

## R6. 被強制結束的補上作業

**Decision**: 更新期間的 `applying` 紀錄保留原本的版本與 `init_options`。紀錄是 `applying`、版本等於最新版、只有 Claude，
但已列有 `.agents/` 的項目時，`/sdd-update` 視為「補上 agy 被中斷」並直接重新判定；沒有 `.agents/` 項目時才是被中斷的導入，維持請維護者執行 `/sdd-init`。

**Rationale**: 只有 Claude 的導入不會寫入 `.agents/` 項目，所以能明確分辨。導入被中斷時 constitution 可能還沒建立，而更新不碰 `.specify/memory/`，必須由 `/sdd-init` 完成。

## R7. 路徑範圍與既有的 agy skill

**Decision**: 紀錄與官方產出的合法範圍加上 `.agents/skills/speckit-*/`，可記錄的目錄加上 `.agents` 與 `.agents/skills`。
`.agents/` 的其他內容一律不讀不寫。同名檔案依既有規則：導入時 `skipped`，更新時 `kept` 並附比對副本，移除時不刪除。

規劃時若兩個要寫入的路徑解析後是同一個實際位置（例如 `.agents/skills` 是指向 `.claude/skills` 的符號連結），停止並回報，不寫入。

**Rationale**: 沒有這項檢查時，兩家會寫到同一個檔案而互相覆蓋，正是 FR-010 要避免的情況。

## R8. 測試

**Decision**: `uv run --with pytest pytest`，沿用現有的三層測試與 CI，不改 CI 設定。

- 單元測試以假的官方產出測試兩步的流程、衝突、還原與既有格式的紀錄。可替換的入口 `run_official` 改為接受第三個參數（integration 名稱），兩步各呼叫一次。
- 既有的「失敗後留下 `applying`」測試改為驗證還原；另以不會被攔截的例外模擬強制結束，保留「下次執行完成」的驗證。
- 真實工具的整合測試與跨平台 e2e 加上 agy：skill 名稱集合相同、沒有 agy 的機器仍可導入、只有 Claude 的專案補上後與直接導入相同。

**Rationale**: CI 的 runner 沒有安裝 agy，剛好驗證 FR-004。agy 是否載入 skill 需要帳號與模型，不放進自動測試，由 [quickstart.md](./quickstart.md) 手動確認。

## R9. 不在本 spec 處理

- `sdd-*` skill 在 agy 提供、`claude/CLAUDE.md` 中「SDD skill 目前只在 Claude 提供」的說明，以及 `sdd-drive` 派工內容對 `.agents/` 的保護：屬於 019 與 020。
- 本 repo 自己補上 `.agents/skills/speckit-*`：部署新版 skill 後由維護者執行 `/sdd-update`，不在實作中手動建立。

## R10. 實作時的決定

- **同位置檢查的範圍**：檢查官方產出要放的所有路徑（更新時另加紀錄內的檔案、比對副本與紀錄），不只這次會寫入的。
  只有 Claude 的專案若以符號連結共用 skill 目錄，agy 的路徑看起來「已存在」，只檢查寫入項目會漏掉，並導致 agy 拿到 Claude 的檔案。
- **只解析目錄的連結**：檔案本身是連結時不會被寫穿，依既有規則略過或保留，因此不算衝突。
- **還原失敗時的紀錄**：一律改寫為 `applying`，即使中斷發生在寫入 `complete` 之後，下次執行才會補完。
- **還原時的 Ctrl+C**：還原成功時不另外輸出；還原失敗時先列出路徑，再把 `KeyboardInterrupt` 往外拋。
- **`git add` 的失敗**：維持 003 的規定，只提示而不算寫入失敗，因此不觸發還原。
