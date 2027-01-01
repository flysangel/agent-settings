# Research: Orca bot 入庫並部署

**Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

依據：現有的 `tools/deploy.py` 與測試、Linux 上 Orca 1.4.327 的 CLI 說明與程式，以及維護者機器上的 bot 資料夾（只讀取）。

## Plan input 逐項對照

| 項目 | 標籤 | 如何處理 |
|---|---|---|
| 目錄依對象分成 claude/（原 home/）、agy/、orca/ | constraint | **遵守**。bot 的內容全部放在既有的 `orca/`，不新增頂層目錄，也不改動另外兩個（R1）。與 constitution 原則 VIII 及 spec 一致，沒有衝突 |

## 查證結果（Orca 1.4.327，Linux）

| 問題 | 結果 |
|---|---|
| bot 存放在哪裡 | `~/.orca/bots/<資料夾>/`（`orca bot list --help` 的說明），以家目錄為準，兩個平台相同 |
| 如何辨識 bot | 資料夾內的 `bot.json` 有 `id` 與 `name`；資料夾名稱是另外產生的 |
| 哪些檔案由 Orca 改寫 | `AGENTS.md`、`CLAUDE.md`、`bot.json`；直接修改會被取代 |
| 身分與規則 | `SOUL.md`。建立時只在檔案不存在時寫入；之後的變更會在 bot 的下一輪送給它 |
| bot 的用途說明 | `SOUL.md` 的第一段 |
| skill | `skills/<名稱>/`；`.claude/skills` 與 `.agents/skills` 是指向它的連結，兩家都讀得到 |
| bot 是否會自行修改規則 | 會。Orca 產生的 `AGENTS.md` 要求 bot 在管理者改變工作方式時更新 `SOUL.md` |
| `orca` 指令 | 不一定在 `PATH` 上；查詢 bot 需要 Orca 正在執行 |

沒有查證的部分：Windows 上的實際資料夾。列入 [quickstart.md](./quickstart.md) 的人工驗收。

## R1. 存放位置與部署範圍

- **Decision**: `orca/project-supervisor/` 直接對應 bot 的資料夾，內含 `SOUL.md` 與 `skills/sdd-watch/`。`orca/README.md` 不部署。
- **Rationale**: 相對路徑一致，不需要對應表，也能沿用既有的掃描與安裝程式。只放這兩類檔案，就不會碰到記憶與 Orca 的檔案；
  另以程式檢查來源沒有這些路徑，避免日後誤放（FR-004）。
- **Alternatives considered**: 放進 `~/.claude/skills`，bot 只留指向：維護者在設計討論中已選擇直接部署到 bot 資料夾，spec FR-001 也如此規定。
  做成 Orca plugin：bot 的規則仍在 `SOUL.md`，plugin 不能取代它。

## R2. 尋找目標 bot

- **Decision**: 讀取 `~/.orca/bots/*/bot.json`，`name` 完全相同者為目標。`~/.orca` 不存在視為沒有 Orca。
  超過一個時以結束碼 2 停止，`--replace` 也不繼續。
- **Rationale**: 不依賴 `PATH` 或 Orca 正在執行，兩個平台相同，也能在測試中以檔案模擬。資料夾名稱由 Orca 產生，重建後可能不同，所以不寫死。
  同名時無法判斷對象，spec 要求不猜測。
- **Alternatives considered**: `orca bot list --json`：Orca 沒有執行時會失敗，輸出也沒有資料夾路徑。
  以 `id` 辨識：每台機器、每次重建都不同，也是機器專屬的資料。

## R3. 安裝紀錄的位置

- **Decision**: 放在 bot 資料夾的 `.agent-settings/`，格式與其他部分相同。移除依紀錄尋找，不看 bot 的名稱。
- **Rationale**: bot 被刪除時紀錄一起消失，重建的 bot 不會被誤認為已部署；bot 改名後仍能移除並還原備份。
- **Alternatives considered**: 放在 `~/.orca/`：要處理紀錄與 bot 不同步的情況，也會在 Orca 自己的資料夾增加檔案。

## R4. 衝突的差異與被刪除的檔案

- **Decision**: bot 部分的衝突以標準函式庫 `difflib` 輸出專案版本與 bot 版本的差異。已部署的檔案被刪除時視為衝突。
  疑似機密的行隱藏，樣式與 `sdd-grill` 的 `SECRET_PATTERNS` 相同，在 `deploy.py` 保留一份並以測試確認兩者一致。
- **Rationale**: FR-006 要求列出差異，維護者也要看到內容才能決定是否收回。刪除一個 skill 同樣是「與上次部署的內容不同」，
  既有行為會默默補回，等於丟棄維護者交代過的調整。安裝指令可能由 agent 執行，輸出會進入對話，所以要隱藏疑似機密（原則 V）。
  只用於 bot 部分，Claude 與 agy 的輸出與行為維持 001 與 017 的規定。
- **Alternatives considered**: 只列檔名：看不出改了什麼。與上次部署的版本比較：紀錄只有 hash，要另存一份內容或依賴 clone 的歷史；
  專案同時有新的修改時，差異會包含兩邊，輸出已標明比較的對象。
  由 `deploy.py` 載入 `sdd_grill.py`：部署工具會依賴它要部署的內容。

## R5. 避免遺失 bot 的修改

- **Decision**: 沿用 `backups/`（最初的原檔）與 `discarded/`（部署後的修改）。另外補上一種情況：安裝紀錄遺失但備份仍在時，
  目前的檔案與備份不同，就移到 `discarded/`。
- **Rationale**: 既有程式在這個情況只保留最初的備份，目前的內容會被覆蓋，違反 SC-002 與原則 III。修正放在共用的程式，三個部分都受益。
- **Alternatives considered**: 覆蓋最初的備份：移除時無法還原真正的原檔。

## R6. 規則的內容

- **Decision**: 底稿是「project 監督者」的完整規則，原文存於 [contracts/soul-baseline.md](./contracts/soul-baseline.md)，
  依 [contracts/bot-content.md](./contracts/bot-content.md) 做最小調整。
- **Rationale**: FR-003 指定底稿。該 bot 已由維護者在 Orca 刪除，原文取自本機保存的對話紀錄：bot 收到的最後一版規則，
  與之後設計討論時直接讀取的檔案內容逐字相同，所以確定是完整的最後版本。原文不含機密、信箱或本機路徑。存入 spec 讓實作不依賴本機紀錄。
- **需要維護者知道**: 「Project Supervisor」目前的 `SOUL.md` 已在 spec 撰寫後改寫成精簡版，被截斷的規則與「Never」都已不存在。
  精簡版與底稿有實質差異：

  | 主題 | 底稿（採用） | bot 目前的精簡版 |
  |---|---|---|
  | 直接處理的事項 | 都要記錄 | 不用逐筆記錄 |
  | 回報 | 每小時總回報與結案回報 | 只在卡住、紅線、合併或完成時回報 |
  | 合併門檻 | 五項條件 | CI 通過即合併 |
  | 主要對話 | 沒有指定 | 指定一個對話 |

  採用底稿，因為 FR-003 明確要求，022 的 FR-011、FR-014 到 FR-016 也需要完整紀錄、每小時回報與五項門檻。
  第一次部署會依 FR-006 停止並列出這些差異，維護者可在當時收回要保留的部分，不會被默默覆蓋。
- **Alternatives considered**: 改用精簡版：違反 FR-003。合併兩者：差異互相矛盾，等於替維護者決定需求。

## R7. 入庫的 skill

- **Decision**: 只收錄 `sdd-watch`，改寫為通用內容：英文 `SKILL.md`、繁體中文 README、`check.py` 加上 inline metadata 並以專案路徑分開記錄狀態。
  卡住的門檻由 3 小時改為 30 分鐘。腳本的位置與參數不變。
- **Rationale**: 它是 bot 目前唯一的 skill。現有內容寫死了一個專案的路徑、spec 編號與 session，違反 FR-005。
  FR-002 要求監督所有專案，但現有的單一 `state.json` 會讓多個專案互相覆蓋。30 分鐘是底稿的規定，規則與 skill 不能矛盾。
  原則 VI、VII 規定 skill 用英文、附 README、以 uv 執行。位置不變，既有的 automation 可以繼續使用。
- **Alternatives considered**: 舊 bot 的 `sdd-track`：功能與 `sdd-watch` 重疊，且依賴 019 之前的狀態欄位。
  原樣入庫：違反 FR-005。等 022 再收錄：違反 FR-001，bot 重建後 skill 也會消失。

## R8. 重建 bot 後的恢復

- **Decision**: 重建後執行一次帶 `--replace` 的更新。Orca 為新 bot 產生的 `SOUL.md` 視為既有規則，不特別辨識。
- **Rationale**: SC-003 要求只執行一次更新；spec 的 Edge Case 同時要求既有規則視為衝突、由維護者要求取代。兩者以 `--replace` 一次滿足。
- **Alternatives considered**: 辨識 Orca 的預設內容並自動取代：內容隨 Orca 版本與建立時的描述改變，判斷錯誤就會覆蓋維護者寫的規則。

## R9. 測試

- **Decision**: 在暫存的家目錄建立假的 `~/.orca/bots/`；`deploy.py` 由 Claude 的目標資料夾推得 `.orca` 的位置，與 agy 相同。
- **Rationale**: CI 沒有 Orca，兩個平台也能用同一組測試；開發機上真正的 bot 不會被測試寫入。沒有 Orca 是預設情況，既有測試只多一行 `skipped`。
- **Alternatives considered**: 在 CI 安裝 Orca：需要桌面環境與登入，不可靠。

## R10. 實作時的決定

| 決定 | 理由 |
|---|---|
| 差異的兩行標頭在 `(binary files differ)` 之前仍輸出 | 多個檔案同時有衝突時，才看得出是哪一個 |
| 差異中的控制字元與 BOM 以跳脫形式輸出；檔尾沒有換行時加註 | 只差換行或 BOM 時也看得出差異，也避免檔案內容操作主控台 |
| 私鑰的任一行在兩邊任一份檔案中被判定為機密，兩邊都隱藏；沒有 END 時隱藏到檔尾 | bot 只刪除 BEGIN 行時，其餘內容仍是金鑰（原則 V） |
| 主控台無法顯示的字元在程式進入點統一處理 | 檔名與資料夾名稱同樣可能含中文，不只差異 |
| 來源中不管理的路徑以不分大小寫比對 | Windows 的檔名不分大小寫，兩個平台的結果才相同（原則 II） |
| `check.py` 無法取得 PR（沒有 `gh`、失敗或輸出無法解讀）時視為未知，不中斷 | 沒有 `gh` 時流程停止仍要能喚醒 bot |
| `check.py` 執行 git 時設定 `GIT_OPTIONAL_LOCKS=0` | 避免 git 更新專案的 index，符合「對專案只讀取」 |
| `check.py` 在測試執行期間以 `holder.started_at` 判斷是否卡住 | 這時沒有 `open_step`，但專案仍被佔用 |
| `sdd-watch` 規定沒有回覆不算同意開始下一份 | 契約規定授權從 bot 的 item 取得，不能由逾時推得 |
| 取代途中中斷、內容尚未保留時，再次執行仍視為衝突，不自動備份後繼續 | 中斷後檔案可能又被修改，由維護者再次以 `--replace` 要求取代才符合原則 III |
| 備份先寫到暫存檔再改名 | 複製到一半中斷時，不完整的檔案不會被當成原檔還原 |
| 已不在原處、專案也不再提供的檔案，更新時就還原原檔，不等到移除 | 還原後紀錄才能移除該檔，與 `delete` 的結果相同（FR-008） |
| 紀錄有 `backup` 但備份不在時，不把檔案視為本工具的 | 原檔可能與安裝的內容相同，只比對 hash 會刪除唯一的一份（原則 III） |
| 重新建立檔案時，依 `backups/` 實際有沒有原檔記錄 `backup`，不沿用舊紀錄 | 原處沒有檔案、也沒有備份時已無原檔可保護；沿用舊紀錄會把新寫入的檔案當成原檔，無法更新與移除（FR-008） |
| 移除時保留紀錄以外的備份並說明位置，不自動還原 | 沒有紀錄就無法確認原處的檔案屬於誰，保留才不會遺失 |
