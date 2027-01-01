# Research: agy 的全域設定與部署

**Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

依據：現有的 `tools/deploy.py` 與測試、agy 1.6.7 內建的文件（`agy-customizations` skill 的 `plugins.md`、`rules.md`、`hooks.md`）與
changelog，以及在 Linux 的暫存 workspace 以真的 agy 實測。實測沒有寫入 `~/.gemini/config`，暫存 workspace 已刪除。

## Plan input 逐項對照

| 項目 | 標籤 | 如何處理 |
|---|---|---|
| 目錄依對象分成 claude/（原 home/）、agy/、orca/ | constraint | **遵守**。016 已建立三個目錄；agy 專用的檔案都放在 `agy/`，Claude 的留在 `claude/`，不新增第四個目錄（R1、R2）。與 constitution 原則 VIII 及 spec 一致，沒有衝突 |
| agy 的設定包成一個獨立 plugin，放在 ~/.gemini/config/plugins/ 下，不改既有的全域 hooks.json | not-a-constraint | **採用**。plugin 名稱為 `agent-settings`；這也是滿足 FR-003 最直接的方式（R1） |
| 以 agy 的 PreToolUse hook 攔截 push；hook 出錯時可能放行，不能當成唯一防線 | not-a-constraint | **採用**。實測可攔截並把原因交給 agent；文件確認使用者的 hook 出錯時放行，所以驗收仍由 `sdd-drive` 判定（R4、R7） |

## 實測結果（agy 1.6.7，Linux）

| 問題 | 結果 |
|---|---|
| plugin 的 `rules/AGENTS.md` 是否載入 | 是。agent 答出只寫在該檔案的暗號 |
| `PreToolUse` 回傳 `deny` | 指令沒有執行，agent 收到 `tool call denied by pre-tool hook: <原因>`；測試用的遠端沒有變化。與既有的全域 hook 同時存在時仍有效 |
| 啟動 agy 時的環境變數是否傳到 hook | 是，主 agent 與它的 subagent 都收到 |
| 如何辨識 subagent | 主 agent 的 `conversationId` 等於 `rootConversationId`；subagent 的不同 |
| hook 的工作目錄 | plugin 的根目錄，可用相對路徑執行腳本 |
| 共用 server（`--server`） | 只支援互動 session，且預設不使用；沒有實測互動 session 下環境變數的傳遞 |

沒有實測的部分：Windows、從 `~/.gemini/config/plugins/` 載入（依內建文件，這是標準位置）、互動 session。列入 [quickstart.md](./quickstart.md) 的人工驗收。

## R1. 部署位置與形式

- **Decision**: 部署到 `~/.gemini/config/plugins/agent-settings/`，內含 `plugin.json`、`rules/AGENTS.md`、`hooks.json`、`hooks/block_push.py`。
  安裝紀錄、備份與捨棄的修改放在 `~/.gemini/config/.agent-settings/`。
- **Rationale**: plugin 是獨立資料夾，不需要寫入 `hooks.json`、`AGENTS.md`、`GEMINI.md` 或 `config.json`（FR-003、SC-002），並在所有專案生效。
  安裝紀錄不放在 plugin 內，避免備份的規則或 hook 被 agy 當成 plugin 的內容。
  維護者若在 agy 停用這個 plugin，記錄在 agy 的 `config.json`；本工具不改它，更新後仍維持停用。
- **Alternatives considered**: 直接寫 `~/.gemini/config/AGENTS.md` 與 `hooks.json`：後者可能已有其他工具的內容，會衝突或要合併。
  以 `agy plugin install` 安裝：衝突、備份與移除的規則由 agy 決定，無法符合 FR-007。

## R2. 共用偏好只有一份來源

- **Decision**: `claude/CLAUDE.md` 是唯一的來源。`deploy.py` 把它的內容原樣部署成 plugin 的 `rules/AGENTS.md`，repo 內不存第二份。
  兩家不同之處直接在同一份文件標明：提問工具寫成「Claude：`AskUserQuestion`；agy：`ask_question`」，
  規格驅動開發一段的前言加上「SDD skill 目前只在 Claude 提供；使用 agy 時請我改在 Claude 執行」。
- **Rationale**: 同一份位元組部署到兩處，SC-001 的差異必然為 0，更新時兩家也一起改變。該前言由 020 在 agy 提供 skill 後移除。
  規則數與段落不變，仍符合 002 的結構契約。檔案遠小於 agy 每個規則檔 24,000 bytes 的上限，以測試確認；
  agy 會展開 `@[label](path)`，所以測試也確認內容沒有這種語法。
- **Alternatives considered**: 在 `agy/` 另存一份並以測試比對：每次要改兩個檔案。搬到共用目錄：違反 constraint 的三個目錄。
  拆成共用與專用兩個檔案：目前只有兩處差異，不值得，且會改變 Claude 端的載入方式。

## R3. deploy.py 支援多個部分

- **Decision**: 一個「部分」包含名稱、來源檔案、目標資料夾與安裝紀錄。執行分成三步：
  先規劃所有部分 → 任何一個有衝突就全部列出並停止 → 沿用 016 的遷移，再依序套用 Claude、agy。
  `remove` 也先規劃所有部分，再移除。兩個部分各有自己的 manifest，格式與 `schema` 不變。
  agy 的來源是 `agy/plugins/` 加上 R2 的規則檔；`agy/README.md` 不部署。
- **Rationale**: 所有會造成停止的檢查（包括資料夾擋住檔案）都在第一次寫入之前，符合 FR-008。沿用同一套分類與寫入程式，
  衝突、備份、中斷後繼續與重複執行的規則自然相同（FR-007、FR-010）。
  寫入途中的 I/O 錯誤無法跨資料夾回復；此時以結束碼 1 停止，再執行一次會依各自的紀錄完成，與 001 的規定相同。
- **Alternatives considered**: 共用一份 manifest：既有安裝要轉換格式，路徑也不再相對於同一個資料夾。
  另寫一支 agy 的部署腳本：無法在寫入前知道另一部分的衝突，也違反 SC-004。

## R4. 如何辨識 worker

- **Decision**: 符合任一條件就是 worker：
  1. 環境變數 `AGENT_SETTINGS_WORKER` 為 `1`。由派工的一方在啟動 agy 時設定。
  2. 這次呼叫來自 subagent，也就是 `rootConversationId` 存在且不等於 `conversationId`。
- **Rationale**: 第 1 項涵蓋 `agy -p` 與 Orca 派出的 session；第 2 項涵蓋從 agy 啟動 SDD 時由主 agent 派出的 subagent（constitution 原則 VIII），
  它與維護者的對話在同一個 process，環境變數無法區分。維護者直接對話的主 agent 兩項都不符合，不會被攔截（FR-005）。
  維護者要求 push 而主 agent 交給 subagent 時會被擋；拒絕的原因會請它回報主 agent，由主 agent 執行，所以維護者的要求仍能完成。
- **派工方的責任**: 派工由 019、022 實作，本功能只提供 [契約](./contracts/push-guard.md)。互動 session 附加到既有的共用 server 時，
  hook 可能拿到 server 的環境變數，因此契約要求派工時加上 `--no-server`。
- **Alternatives considered**: 一律攔截：違反 FR-005。判斷 `lastUserInput` 是否要求 push：自然語言無法可靠判斷，subagent 的值也是空的。
  以提示詞中的標記辨識：後續訊息會使標記消失。以 Orca 的環境變數辨識：維護者在 Orca 直接使用 agy 時也有。

## R5. 如何辨識 push

- **Decision**: matcher 為 `run_command|send_command_input`。檢查工具參數中的文字（不含 `toolSummary`、`toolAction` 這類說明），
  以正規表示式找 `git`（或 `git.exe`）、零或多個全域選項、再接 `push`，不分大小寫；`git send-pack` 與 `git subtree push` 也算。
  `git stash push` 不算。指令的文字內含「git push」（例如 commit 訊息）時也會擋，拒絕的原因會說明可以改寫文字。
- **Rationale**: 正規表示式能涵蓋 `cd x && git push`、`bash -c "git push"`、`git -C path push` 與 PowerShell，不必分別解析各種 shell。
  只對 worker 生效，寧可多擋；誤擋時改寫文字即可，漏擋則違反原則 VIII。
- **已知的限制**: 腳本內部、git alias 或變數組成的 push 看不出來，這些由驗收發現（R7）。
- **Alternatives considered**: 完整解析 shell：三種 shell 的語法不同，成本高且仍看不到腳本內部。
  以 `GIT_CONFIG_*` 改寫 push 位址：無法向 agent 說明原因，也需要派工方為每個遠端設定。

## R6. hook 的執行方式

- **Decision**: `hooks.json` 的指令為 `uv run --quiet hooks/block_push.py`，timeout 30 秒。腳本只用標準函式庫。
  不攔截時輸出 `{}`，攔截時輸出 `decision` 為 `deny` 與 `reason`，一律以結束碼 0 結束。
  已知是 worker（環境變數）而輸入無法解析時，輸出 `deny`；不確定是 worker 時輸出 `{}`。
- **Rationale**: 同一行指令在 `sh -c` 與 `cmd /c` 都能執行（FR-011），也符合原則 VII。
  `{}` 交回 agy 正常的權限檢查；若輸出 `allow` 會略過維護者原本的確認。hook 的名稱取 `agent-settings-push-guard`，不與其他 hook 混淆。
- **Alternatives considered**: shell 腳本：兩個平台要寫兩份。直接呼叫 `python`：Windows 與 Linux 的名稱不同，且不一定已安裝。

## R7. 攔截不是唯一的防線

- **Decision**: 不修改 `sdd-drive`。它現有的 `pushed` 檢查在每個步驟結束時比對遠端分支，與 hook 無關；README 說明攔截只是第一層。
- **Rationale**: uv 不在 `PATH`、逾時或 plugin 被停用時，agy 會放行（FR-006、Edge Case）。既有的檢查已涵蓋「發生 push 就判為失敗」，
  agy 執行步驟時如何進入這個檢查屬於 019 的範圍。

## R8. 判斷是否安裝 agy

- **Decision**: 安裝與更新時以 `shutil.which("agy")` 判斷。找不到時輸出一行 `skipped` 與原因，Claude 部分照常，結束碼不變。
  先前部署過但現在找不到時也略過，不刪除已部署的檔案。`remove` 不看 agy 是否存在，只依安裝紀錄。
- **Rationale**: 指令存在才代表可以使用。以 `~/.gemini` 是否存在判斷，會在移除 agy 之後或只裝桌面版時誤判。
  之後安裝 agy 再更新一次就會補上（Edge Case）；移除 agy 的人仍能清理本專案的檔案。
- **Alternatives considered**: 另外檢查已知的安裝路徑：各平台的位置會改變，維護成本高。輸出的原因已說明要讓 `agy` 在 `PATH` 上。

## R9. 輸出

- **Decision**: Claude 部分的檔案維持現有寫法（相對於 `~/.claude`）；agy 部分的檔案加上 `~/.gemini/config/` 前綴。摘要合併兩部分的數量，仍是一行。
- **Rationale**: 001 與 016 的輸出契約不變，同時能分辨是哪一部分。

## R10. 測試

- **Decision**:
  - 單元測試以暫存家目錄測試兩個部分的安裝、更新、衝突、備份、中斷與移除，並以既有的 agy 全域檔案比對 SC-002。
  - 攔截測試把實測得到的 payload 格式送入 `hooks.json` 內的真實指令，由平台的 shell 執行，兩個平台都涵蓋。
  - 測試以假的 `agy` 執行檔與受控的 `PATH` 決定是否安裝，不依賴機器上的 agy。
  - 真的 agy 需要登入與用量，不在 CI 執行，列為 quickstart 的人工驗收（SC-003）。
- **Rationale**: CI 沒有 agy 的帳號；repo 是公開的，不存放憑證。既有的 `test` job 已在兩個平台執行全部測試，不必改 CI。

## 實作時的決定

| 決定 | 理由 |
|---|---|
| 規劃時也檢查「檔案擋住資料夾」（例如 `~/.gemini/config/plugins` 是檔案），以結束碼 1 停止；該檔案是本工具安裝且這次會刪除時除外 | 原本只檢查資料夾擋住檔案，這種情況會在 Claude 部分寫入後才失敗，違反 FR-008 |
| 規劃安裝時也檢查安裝紀錄、`backups/`、`discarded/` 與這次要寫的備份位置是否被擋住，不論有沒有 `--replace` 都檢查，以結束碼 1 停止 | 紀錄與備份也是寫入，擋住時同樣會在 Claude 部分寫入後才失敗；一律檢查可讓結果不受參數影響 |
| 規劃移除時也檢查要還原備份的位置、`backups/` 與 `discarded/` 是否被擋住，不論有沒有 `--replace` 都檢查，以結束碼 1 停止；沒有備份要還原的檔案不檢查 | 還原與清理也是異動，擋住時會在 Claude 部分移除後才失敗；`backups/` 或 `discarded/` 是檔案時，即使沒有手動修改，最後的清理也會失敗。沒有備份時不需要寫入該位置，保留使用者放的內容即可 |
| `skipped` 只在安裝或更新成功時輸出，位置在摘要前一行；有衝突時不輸出 | 有衝突時沒有任何部分被處理，略過的說明會混淆 |
| agy 部分有衝突時，也不進行 016 的舊名稱遷移 | 遷移也是寫入，須在所有檢查之後 |
| push 的正規表示式只用不回溯的寫法（atomic group、possessive quantifier） | hook 逾時會放行，很長的指令也要很快判斷完 |
| 全域選項逐一比對並記住走過的位置，不以單一正規表示式一次比對 | 單一正規表示式在每個 `git` 都會重走後面所有的選項，時間與長度的平方成正比，約 8 萬字元就接近 30 秒的 timeout；判斷結果不變 |
| 正規表示式無法處理巢狀，所以除了原文，也檢查逐層拿掉 `$(...)`（最多 10 層）與解開 `\"`（最多 3 層）之後的文字，任一種含 push 就攔截 | `\"` 在 Windows 路徑是結尾、在 bash 是值的一部分，無法只選一種解讀；原文一律先檢查，所以原本會攔截的都不變。限制層數讓時間不隨巢狀深度增加；`$(...)` 內的引號含不成對的括號時仍可能看不出來，由驗收發現（R7） |
| 再檢查一種把 `$'...'`、反引號的內容與引號外的 `\'` 換掉之後的文字，原文的各種解讀仍先檢查 | `'it'\''s x'` 這類值無法直接比對；`\'` 在 Windows 路徑可能是結尾，反引號在 PowerShell 是跳脫字元，所以只增加解讀，原本會攔截的都不變。仍看不出來的引號寫法由驗收發現（R7），例如前面的文字有不成對的反引號或 `$'`（``echo "it's `"; git -C "`basename "$PWD/a b"`" push``、`echo "a $'b"; git -C 'it'\''s x' push`），會與後面的配成一對，使 push 前的值被誤認 |
| `toolCall.args` 不存在或不是物件時，視為無法解析的輸入 | 沒有可檢查的內容，不能當成「沒有 push」 |
| 測試的受控 `PATH` 以連結（Windows 為複製）保留與 `agy` 同一資料夾的 `uv`、`git`、`bash` | `uv` 常與 `agy` 裝在同一個資料夾 |
