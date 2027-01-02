# Research: 部署工具精簡

依據：[spec.md](./spec.md)、`.specify/memory/constitution.md`（2.0.0）、[plan-input.md](./plan-input.md)，以及現有的
`tools/deploy.py`（995 行）、`tools/setup.sh`、`tools/setup.ps1` 與其測試。

## plan-input 逐項對照

| 項目 | 與 constitution、spec 的比對 | 處理 |
|---|---|---|
| [not-a-constraint] 部署腳本以複製加一份安裝清單實作，不使用 symlink，因為 Windows 建立 symlink 需要額外權限 | 沒有衝突。符合原則 II（兩個平台行為相同），也與 spec 的「安裝清單」一致 | 採用，見 R1 |

## R1. 複製加安裝清單

- **Decision**: 沿用「複製檔案，加上每處一份安裝清單」，不使用 symlink。
- **Rationale**: plan-input 的理由成立。此外 agy 的 `SKILL.md` 部署時要改寫（R8），不能直接連到 repo 的檔案；
  FR-003 與 FR-009 也需要清單才能分辨是誰安裝的。
- **Alternatives considered**: symlink（Windows 權限、agy 的改寫）；整個資料夾鏡像（會刪掉別人的檔案，違反原則 III）；
  以 git 在安裝位置直接 checkout（三處都有使用者自己的檔案）。

## R2. 保留程式的依據（原則 IX）

- **Decision**: 保留 `tools/deploy.py` 與兩支 `setup` 腳本，但只留安裝與更新。
- **Rationale**: 它們在維護者的家目錄覆蓋與刪除檔案，做錯了無法復原；一行指令也必須在不喚醒模型的情況下執行。
  備份、還原、移除、搬遷、差異顯示與機密遮蔽都因 FR-008、FR-010、FR-012、FR-013 刪除。
- **Alternatives considered**: 改寫成 Markdown 規則由模型部署（不可復原的操作不能依賴模型）。

## R3. 誰安裝的：以清單的路徑判定，雜湊只用來找出修改

- **Decision**: 路徑列在該處清單內，就是本工具安裝的，直接覆蓋；不在清單內而已存在，就是衝突。
  清單同時記錄上次寫入內容的 SHA-256，目前內容與它不同、也與 repo 版本不同時，在輸出標示 `modified since install`。
- **Rationale**: FR-006 要求改過仍覆蓋，所以雜湊不能再決定能否覆蓋；FR-007 要求列出改過的檔案，所以仍需要雜湊。
- 內容已經等於 repo 版本時不寫入也不列出：沒有任何內容被覆蓋。bot 的修改收回 repo 後再更新就是這個情況。
- repo 已不再提供的檔案即使被改過也刪除（FR-003），同樣標示 `modified since install`，維護者才知道要去追溯。
- 安裝後被刪除的檔案重新建立，三處相同；舊工具在 bot 把它當成衝突，這點取消。
- **Alternatives considered**: 不記雜湊、把所有更新都列為「可能改過」（不符合 FR-007）。

## R4. 內容相同但不在清單的檔案也是衝突

- **Decision**: 不再「收編」（`adopted`）。只要同名而不在清單內，就停止該處。
- **Rationale**: FR-009 沒有例外。收編後，日後的更新會覆蓋或刪除一個不是本工具安裝的檔案，違反 SC-002。
- **代價**: 清單遺失或損壞時，該處所有檔案都會列為衝突，維護者刪除後再執行。這是安全的方向，不會遺失內容。
- **Alternatives considered**: 保留收編（較方便，但與 FR-009、SC-002 的文字不符）。

## R5. 每處理一個檔案就存一次清單，不做 journal

- **Decision**: 每次寫入或刪除成功後立刻更新清單；檔案與清單都先寫暫存檔再以 `os.replace` 取代。不保留 `status` 與 `previous`。
- **Rationale**: 中斷後清單最多落後一個檔案，再執行就會完成：
  - 剛更新的檔案：內容已等於 repo 版本，只補記雜湊。
  - 剛刪除的檔案：已不存在，只移出清單。
  - 剛新建的檔案：不在清單內，列為一個衝突，由維護者刪除。只在兩次寫入之間被強制終止才會發生。
  一次安裝約數十個檔案，多寫幾次小檔案沒有可感的影響。
- **Alternatives considered**: 先寫清單再寫檔案（中斷後會把別人新放的檔案當成自己的並覆蓋，找不回來）；
  全部完成才寫一次（中斷後所有新檔案都變成衝突）；保留 journal（狀態多，正是要去除的複雜度）。

## R6. 三處各自計畫與寫入

- **Decision**: 依 Claude、agy、bot 的順序，每處先完整檢查再寫入；有衝突的那一處不寫入也不刪除任何檔案，其餘照常。
  任一處有衝突時結束碼為 2。
- **Rationale**: FR-009、FR-011。結束碼仍要反映有工作沒完成。
- 一併視為該處衝突、列出路徑的情況，處理方式都是「由維護者移開後再執行」：
  - 要放檔案的位置是資料夾，或需要資料夾的位置是檔案（本次會刪除的自己的檔案除外）。
  - 失效的 symlink 佔用同名位置。
  - 多個 bot 同名：列出所有資料夾，bot 這一處停止。舊工具因此停止三處，與 FR-011 不符。
- 讀寫失敗（沒有權限、磁碟已滿）不是衝突：以結束碼 1 停止，不再處理後面的部分；再執行會接續（R5）。
- 三處的來源內容在第一次寫入前就全部讀完；repo 缺少來源資料夾時以結束碼 1 停止。
  否則空的來源會被解讀為「repo 已不再提供任何檔案」而刪光。

## R7. 清單的位置與格式沿用，直接讀取現有的清單

- **Decision**: 位置維持 `<安裝位置>/.agent-settings/manifest.json`，仍是 `entries` 陣列，每項只留 `path` 與 `sha256`。
  讀取時忽略舊欄位，下一次有異動時寫成新格式。舊清單的 `status` 不是 `complete` 時視為沒有清單。
- **Rationale**: 已安裝的電腦換成新工具後必須能直接更新，不能全部變成衝突。這不是 FR-013 禁止的搬遷：
  FR-013 指的是舊名稱 `claude-settings` 的安裝。
  舊工具中斷時，清單可能列有尚未取代的別人的檔案，不能當作所有權的依據。
- 已確認本機 Claude 部分的清單是這個格式，`status` 為 `complete`。
- **已知限制**: 舊工具的 `remove` 在還原原檔後、刪除清單前被強制終止時，清單仍會列出已還原的原檔，新工具會把它當成自己的。
  要分辨就必須查看備份資料夾，FR-014 不允許。只有在換成新工具前剛好如此中斷才會發生，先完成舊的 `remove` 即可避免。
- **Alternatives considered**: 新的檔名或格式（要多寫轉換程式，或使現有安裝全部衝突）。

## R8. agy 的改寫保留，執行期的檢查改由測試負責

- **Decision**: 保留 `SKILL.md` 的兩項改寫：移除 frontmatter 的 `disable-model-invocation: true`，以及把 `${CLAUDE_SKILL_DIR}`
  換成安裝後的絕對路徑。刪除執行期對來源的檢查，改由測試檢查 repo 本身：
  - agy 的來源與共用內容沒有同一個目標。
  - 改寫後沒有殘留的 `${CLAUDE_`。
  - `orca/project-supervisor/` 不含 bot 的記憶、狀態或 Orca 的檔案。
- **Rationale**: 沒有這兩項改寫，skill 在 agy 不能用（原則 VIII 的對等）。來源只有本 repo，問題在 CI 就能擋下，不必每次部署都檢查。
  這些測試檢查檔案清單與程式的產出，不是 Markdown 的用詞。
  bot 的記憶在執行期仍受保護：它們不在清單內，來源若誤含同名檔案就是衝突。
- 家目錄路徑含 `"`、`$` 或反引號時不再檢查：本專案只供維護者自己使用（原則 V）。

## R9. 略過的條件不變

- **Decision**: `PATH` 上沒有 `agy` 就略過 agy；`~/.orca/bots/*/bot.json` 沒有 `name` 等於 `Project Supervisor` 的就略過 bot。
  各輸出一行 `skipped` 與原因，結束碼不受影響。已安裝的檔案留在原處。
- **Rationale**: FR-005，現有的判定已可用。

## R10. 沒有參數

- **Decision**: `deploy.py` 不接受任何參數；有參數時輸出用法，以結束碼 1 停止，不寫入。`setup` 腳本仍把參數傳給它。
- **Rationale**: FR-010、FR-012。若忽略參數，習慣輸入 `remove` 的維護者會得到一次安裝。
- `AGENT_SETTINGS_REPO` 環境變數保留，端對端測試靠它使用本機的來源。

## R11. 舊名稱

- **Decision**: 刪除兩支 `setup` 腳本與 `deploy.py` 內所有 `claude-settings` 的處理，以及檢查舊名稱用詞的測試。
- **Rationale**: FR-013。舊安裝的檔案自然成為一般衝突。該測試掃描 README 等 Markdown 的用詞，也違反原則 II。

## R12. 空資料夾

- **Decision**: 刪除檔案後，由內往外移除已經空了的上層資料夾，到安裝位置為止；不再記錄建立過哪些資料夾。
- **Rationale**: 移除整個 skill 後不留空殼。非空的資料夾（例如有 `__pycache__`）保留。受保護的是檔案，空資料夾沒有內容可遺失。

## R13. 輸出路徑

- **Decision**: 三處一律顯示 `~/` 開頭的完整路徑。舊工具的 Claude 部分只顯示相對路徑。
- **Rationale**: 三處各自處理後，每一行都要看得出屬於哪一處；維護者也能直接拿路徑去處理衝突。

## R14. 測試

- **Decision**: 測試指令為 `uv run --with pytest --with pytest-xdist pytest -n auto`。
  三個部署測試檔合併改寫成一個 `tests/unit/test_deploy.py`；端對端測試刪去移除、取代與搬遷的情境。
- **Rationale**: CI 在兩個平台已用 `pytest-xdist` 執行同一套測試。產生本 plan 時，在 8 核心的 Linux 上實測，平行與依序的結果相同（3354 通過、16 略過），時間由約 8 分半降為約 1 分半。
- 保留全套測試而不只跑部署測試：`conftest.py` 由所有測試共用。

## R15. 文件

- **Decision**: 更新根目錄 `README.md`、`orca/README.md`、`agy/README.md`。根目錄 README 加入依清單手動刪除的步驟（FR-012）、
  衝突的處理、bot 的修改要先收回 repo，以及舊備份資料夾由維護者自行處理。
- 不修改 `specs/001`、`016`、`021`：本 spec 已寫明取代其中不同的行為，其他 spec 的資料夾不在本次範圍。
