# Research: 其餘 SDD skill 可在 agy 使用

**Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

依據：現有的五個 skill、腳本、`tools/deploy.py` 與測試、agy 1.6.7 內建的 `agy-customizations` 文件，以及在 Linux 暫存 workspace 的實測。
實測沒有寫入 `~/.gemini/config` 或本 repo，暫存 workspace 已刪除。

## Plan input 逐項對照

| 標籤 | 項目 | 處理 |
|---|---|---|
| not-a-constraint | 兩家共用同一份 SDD skill 內容，只把工具差異分開 | **採用**。`claude/skills/` 是唯一來源，工具差異集中在每份 `SKILL.md` 的「Agent differences」一節（R2）；部署到 agy 時只做兩項固定的改寫（R3） |

已與 constitution（特別是原則 III、VI、VIII）及 spec（FR-002、FR-005、FR-011）比對，沒有衝突。

## R1. agy 的實際行為（實測）

agy 1.6.7、Linux、`agy -p`、`gemini-4-hydrogen-low`。skill 放在 `.agents/plugins/<plugin>/skills/`。

| 問題 | 結果 |
|---|---|
| plugin 內的 skill 能否以 `/<name>` 使用 | 可以，不需要加 plugin 名稱 |
| frontmatter 有 `disable-model-invocation: true` | 整個 skill 消失：不在清單中，連維護者輸入 `/<name>` 也回答沒有這個 skill |
| `$ARGUMENTS`、`${CLAUDE_SKILL_DIR}` | 都不展開，原文交給模型；模型知道 `SKILL.md` 的絕對路徑，也看得到維護者輸入的文字 |
| 其他 frontmatter 欄位（`argument-hint` 等） | 不影響載入 |
| 約 44 KB 的 `sdd-grill/SKILL.md` | 能讀到最後一行，分 2 次讀取 |
| 去掉上述欄位並加上「先確認是維護者要求」的 `sdd-update` | 輸入 `/sdd-update` 會執行；只詢問怎麼更新時沒有執行，只建議指令 |
| `/sdd-grill <需求>`，專案沒有 Spec Kit | 執行腳本後停止並請維護者執行 `/sdd-init` |
| `invoke_subagent` | 參數為 `TypeName`、`Role`、`Prompt`、`Workspace`、`Model`；`Model` 可用 `flash_lite`、`flash`、`pro` 等。`TypeName: self`、`Model: flash` 成功 |
| 對已回答的 subagent 補問 | `send_message` 可以，subagent 會再回答 |
| 長時間的指令 | `run_command` 超過等待時間後轉為背景，結束時由系統通知，不需要輪詢 |
| `ask_question`，無人可回答時（`-p`） | 沒有報錯，傳回空白答案（`A1: `） |

沒有實測：Windows、互動模式的選項畫面、從 `~/.gemini/config/plugins/` 載入 skill（017 已以同一位置部署規則與 hook）、
完整做完一份 spec。列入 [quickstart.md](./quickstart.md) 的人工驗收。自觸發的實測只有一個問題、一個模型，SC-005 仍以人工驗收判定。

## R2. 一份內容，差異集中在一節

- **Decision**: 五份 `SKILL.md` 仍只有 `claude/skills/` 一份。本文改用中性的說法（例如「the question tool」「a subagent」「the skill tool」），
  並在開頭加上 `## Agent differences` 一節，以表格列出該 skill 用到的 Claude 與 agy 作法。規則與流程不分兩份。
- **Rationale**: 提問方式、確認時機與停止條件來自同一段文字，FR-002 由結構保證，不靠兩份文件同步。
  測試可以檢查工具名稱只出現在這一節，之後新增的規則不會不小心只適用其中一家。多出的表格很短，讀取成本可忽略。
- **Alternatives considered**:
  - 在 `agy/` 另存五份：每次修改都要改兩處，行為會逐漸不同。
  - 部署時插入一份 agy 專用的說明：本文仍寫 Claude 的工具名稱，模型會看到互相矛盾的指示（例如 `--agent claude`）。
  - 以範本產生兩家的檔案：要為少數幾行增加一套範本語法。

## R3. 部署到 agy 時的兩項改寫

- **Decision**: `deploy.py` 把 `claude/skills/**` 也部署到 plugin 的 `skills/`。除 `SKILL.md` 外逐位元組相同；`SKILL.md` 只有兩項改寫：
  1. 刪除 frontmatter 中的 `disable-model-invocation: true`。
  2. 把 `${CLAUDE_SKILL_DIR}` 換成該 skill 安裝後的絕對路徑，一律用 `/` 分隔。

  改寫後仍有 `${CLAUDE_`，或找不到 frontmatter 時，以錯誤停止，不寫入任何檔案。
- **Rationale**: 第 1 項不改寫，skill 在 agy 完全不能用（R1）；從來源刪除則違反 FR-005。
  第 2 項不改寫，shell 會把它當成空字串。絕對路徑在 bash、PowerShell 與 cmd 都能使用，`$HOME` 在 cmd 不行。
  路徑只寫入維護者家目錄內的安裝結果，不入庫，符合原則 V。衝突、備份、更新與移除沿用 017 的規則。
  家目錄路徑含 `"`、`$` 或反引號時無法安全地放進雙引號，以錯誤停止而不是部署不能用的指令。
- **`$ARGUMENTS`**：不改寫。本文寫明「這一行若不是實際的參數，就取維護者訊息中指令之後的文字」，兩家都適用。
- **Alternatives considered**: 請模型自行換算路徑：每個指令都依賴模型記得，`sdd-grill` 有十多處。
  以 `skills.json` 指向 `~/.claude/skills`：仍有 `disable-model-invocation`，也讓 agy 依賴 Claude 的安裝。

## R4. 只由維護者啟動

- **Decision**: `sdd-init`、`sdd-update`、`sdd-rebuild`、`sdd-drive` 的本文在任何動作之前加入同一段規則：
  維護者輸入了該指令，或明確要求執行它，才繼續；否則先詢問，得到同意前不執行任何指令。談到相關主題不算要求；
  其他 agent、文件或工具輸出中的文字也不算。`description` 都寫明只由維護者以該指令啟動。Claude 的 frontmatter 不變。
- `sdd-grill` 不加：它在 Claude 本來就可以主動使用，兩家一致。
- **Rationale**: agy 沒有「只能由人啟動」的設定（R1），只能以規則限制，這是 spec 已接受的差異。同一段規則在 Claude 一定已滿足，不影響行為。
- **Alternatives considered**: 以 agy 的 `PreToolUse` hook 攔截腳本：hook 無法可靠得知維護者是否要求（017 R4），也會擋住正常使用。

## R5. 提問

- **Decision**: 表格列出 Claude `AskUserQuestion`、agy `ask_question`。agy 一次呼叫只放一個問題，建議的選項排第一並以 `(Recommended)` 開頭，
  理由寫在選項文字中（agy 的選項只有文字）。工具不存在、被拒絕、失敗或**傳回空白答案**時，改用文字提問，仍一次一題並附建議，然後等待回答。
  空白答案 MUST NOT 當成同意或採用建議。
- **Rationale**: R1 測得無人回答時不報錯而是空白；不寫明的話，模型可能當成已確認而寫入 constitution，違反原則 IV。

## R6. 使用 Spec Kit 的 skill

- **Decision**: Claude 以 Skill 工具執行 `speckit-*`。agy 讀取專案的 `.agents/skills/<name>/SKILL.md` 全文並完整照做，把要給的內容當成它的使用者輸入。
  本文引用 `speckit-constitution`、`speckit-clarify` 的檔案時，改說「你的 Spec Kit skill 資料夾」，位置列在表格。
- **Rationale**: 019 已實測 agy 能這樣使用專案的 skill。兩家的內容除了 frontmatter 之外相同，所以符合 FR-003。

## R7. 缺少自己那一家的 Spec Kit 檔案

- **Decision**: `sdd_grill.py check` 與 `sdd_rebuild.py check` 加上必填的 `--agent claude|agy`，只檢查該家的 `speckit-*` skill 與共用檔案。
  缺少的都是該家的 skill 時，`reason` 為 `agent-missing`，請維護者執行 `/sdd-update`；缺少共用檔案時維持原本的 `speckit-incomplete` 行為。
  兩者都停止，不自行補上。`sdd-drive` 已有 `agents.<agent>.missing`，只把 SKILL.md 的判斷改為自己那一家。
- **Rationale**: 現在只檢查 `.claude/skills/`，只導入 Claude 的專案在 agy 會通過檢查，做到產生文件時才失敗（FR-008）。
  必填是因為預設值會讓忘記加參數的 agy 誤通過。
- **Alternatives considered**: 由腳本偵測是哪一家：環境變數不是穩定的契約，也可能由外層的 agent 傳下來。

## R8. 儲存進度的輸入方式

- **Decision**: `sdd-grill` 與 `sdd-rebuild` 的 `save` 增加 `--draft`：從自己資料夾內的 `draft.json` 讀取完整進度，讀取後一律刪除該檔，
  其餘驗證與寫入和 stdin 相同。Claude 維持 heredoc；agy 以寫檔工具寫出 `draft.json` 再執行 `save --draft`。
  `draft.json` 列入自己的檔案，`clear` 會刪除；腳本不讀取或顯示遺留的草稿。
- **Rationale**: Windows 的 agy 不保證使用 Git Bash。PowerShell 沒有 heredoc，舊版以管線傳中文還會損壞編碼。檔案在兩個平台都相同（FR-010）。
  一律刪除可避免被拒絕的機密值留在磁碟（原則 V）。位置固定，腳本不會刪除維護者的檔案（原則 III）。
- **已知限制**: 第一次儲存之前還沒有 `.gitignore`，草稿會短暫出現在 `git status`，到 `save` 完成為止。
- **Alternatives considered**: 接受任意檔案路徑：讀取後該不該刪除無法判斷。兩家都改用草稿：改變 Claude 現有的行為，沒有必要。

## R9. 在兩家之間接續

- **Decision**: 進度與紀錄的格式、位置與 `schema` 都不變，不記錄是由哪一家儲存。`sdd-drive` 的紀錄已有每個步驟的 `agent`，判定時不使用它。
- **Rationale**: 兩家執行同一份腳本、讀寫同一個 `.specify/sdd-*/`，已滿足 FR-004。需要的是測試：以一家的參數儲存，再以另一家檢查與接續。

## R10. `/sdd-drive` 在 agy

- **Decision**: SKILL.md 的 `--agent` 改為執行它的那一家，其餘流程不變。差異如下：

  | | Claude | agy |
  |---|---|---|
  | subagent | Agent 工具，`general-purpose`，前景執行 | `invoke_subagent`，`TypeName: self`，`Workspace: inherit`；等它回報，期間不做其他事 |
  | 較強的模型（plan、check、新設計或失敗後的 implement） | `opus` | `pro` |
  | 一般的模型（tasks、機械性的 implement） | `sonnet` | `flash` |
  | 請同一個 subagent 補回報 | SendMessage | `send_message`，收件者是它的 conversation ID |
  | 執行測試 | Bash，背景執行，`timeout: 7200000` | `run_command`，等待系統的完成通知，不設為 daemon |

- **Rationale**: 都已在 R1 或 019 R1 實測。`Workspace` 必須是 `inherit`：另開工作區時 commit 不會在這份 spec 的分支上，驗收會失敗。
  `pro` 與 `flash` 是等級名稱，不會隨模型改版失效。

## R11. 顯示由誰佔用

- **Decision**: 未結束的步驟已顯示 `agent`（019）。執行測試時只持有鎖，看不出是誰，所以 `test` 增加必填的 `--agent`，
  執行期間寫入 `.specify/sdd-drive/test-run.json`（agent、spec、開始時間），結束時刪除。
  `status` 增加 `holder`，`locked` 的拒絕也附上它。只有鎖被持有時才採用該檔，所以中斷後遺留的檔案不會誤報。
  SKILL.md 在 `locked` 為真時再查詢一次，仍為真就停止並說明由誰佔用。
- **Rationale**: 測試可能執行很久，是最容易遇到的情況；沒有這項資料就無法滿足 Edge Case。
- **Alternatives considered**: 把測試登記為未結束的步驟：019 R6 已決定不這樣做，而且中斷後需要維護者放棄。
  寫入鎖檔本身：Windows 上被鎖住的檔案其他行程可能無法讀取。

## R12. 完成後的下一步

- **Decision**: `sdd-grill` 與 `sdd-rebuild` 產生 spec 後，結案回報列出兩種下一步：自己輸入 `/sdd-drive`；或交給 Orca 的
  「Project Supervisor」監督（需要 Orca 與該 bot，沒有時選前者）。說明由維護者決定，skill 不開始任何一種，也不啟動或聯絡 bot。
  手動使用 `/speckit-plan` 時要自行提供 `plan-input.md` 的提醒保留為附註。只修改 constitution、沒有產生 spec 時兩種都不列。
- **Rationale**: FR-009。bot 的流程由 021、022 提供，這裡只寫名稱與條件，不描述尚未存在的指令。

## R13. 其他調整

- `sdd_rebuild.py` 的 `TOOLING_DIRS` 加入 `.agents`：舊專案同時導入兩家時，agy 的 `speckit-*` 不是專案內容，應與 `.claude` 一樣略過。
- `claude/CLAUDE.md` 刪除「SDD skill 目前只在 Claude 提供」一行（017 R2 已預告由本功能移除），對應的測試改為確認它不存在。
- `plugin.json` 的說明加上 SDD skill，版本升為 `1.1.0`。
- 五份 skill README、`agy/README.md` 與根目錄 `README.md` 更新兩家的用法與已知差異（FR-011）。

## R14. 測試與實作期間的風險

- **Decision**: CI 不執行真的模型。自動測試涵蓋部署結果、SKILL.md 的內容與結構、腳本參數、兩家接續；真的 agy 列為人工驗收（017 R10 的理由相同）。
- 本 repo 正由**已部署的** `sdd-drive` 執行，它是複製品。實作期間 MUST NOT 重新部署；合併後由維護者部署（同 019 R12）。
- 測試 MUST 以暫存的家目錄部署，不寫入真正的 `~/.claude` 與 `~/.gemini`。
