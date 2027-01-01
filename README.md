# agent-settings

個人化的 AI 設定，依使用的對象分目錄存放。支援 Linux 與 Windows。

| 目錄 | 內容 | 安裝位置 |
|---|---|---|
| `claude/` | Claude Code 的全域 `CLAUDE.md`，加上以 [Spec Kit](https://github.com/github/spec-kit) 進行規格驅動開發（SDD）的 skill（Claude 與 agy 共用） | `~/.claude`；skill 另裝到 agy 的 plugin |
| `agy/` | agy（Antigravity）的 plugin `agent-settings`：與 Claude 相同的個人偏好與 SDD skill，以及攔截 worker 的 push | `~/.gemini/config/plugins/agent-settings`（有安裝 agy 時） |
| `orca/` | Orca bot「Project Supervisor」的規則（`SOUL.md`）與 `sdd-watch` skill | `~/.orca/bots/<資料夾>/`（Orca 有該 bot 時） |

> **目前狀態**：部署工具（spec 001）已合併進 `main`，Linux 與 Windows 的 CI 都通過，下方的指令已可使用。
> `claude/` 目前有全域 `CLAUDE.md`（spec 002）、`sdd-init` skill（spec 003）、`sdd-update` skill（spec 004）、`sdd-grill` skill（spec 005）、
> `sdd-rebuild` skill（spec 007，spec 012 起改以舊專案的 constitution 與 spec 重建）與 `sdd-drive` skill（spec 008）；
> `CLAUDE.md` 引用的 5 個 SDD skill 都已提供。
> agy 已有相同的個人偏好與 push 攔截（spec 017），5 個 SDD skill 也能在 agy 使用（spec 020）。
> Orca bot 的規則與 skill 也由同一行指令部署（spec 021）。
> bot 監督到合併（spec 022）。

## 安裝與更新

需要先安裝 `git` 與 `uv`。缺少時指令會列出缺少的項目並停止，不會代為安裝。

Linux：

```text
curl -fsSL https://raw.githubusercontent.com/flysangel/agent-settings/main/tools/setup.sh | bash
```

Windows PowerShell：

```text
irm https://raw.githubusercontent.com/flysangel/agent-settings/main/tools/setup.ps1 | iex
```

指令會把 repo 取得到 `~/.agent-settings`，再把 `claude/` 的內容安裝到 `~/.claude`。
再執行一次同一行指令就是更新；沒有變更時不會產生任何異動。

`PATH` 上有 `agy` 時，同一行指令也把 agy 的部分安裝到 `~/.gemini/config/plugins/agent-settings`。
沒有時輸出一行 `skipped`，其餘照常安裝，結束碼仍是 0；之後才安裝 agy，再執行一次同一行指令即可。
agy 自己的全域檔案（`hooks.json`、`AGENTS.md`、`config.json`、`GEMINI.md`）不會被修改。
兩邊的個人偏好都只來自 `claude/CLAUDE.md`，SDD skill 都只來自 `claude/skills/`；不要直接修改安裝後的檔案。

同一行指令也依 `bot.json` 的名稱尋找 Orca 的 bot「Project Supervisor」，把 `orca/project-supervisor/` 部署到它的資料夾。
沒有 Orca 或沒有這個 bot 時輸出一行 `skipped`，結束碼仍是 0；在 Orca 建立 bot 後再執行一次即可。
這個工具不會建立 bot，也不會更動 bot 的記憶與 Orca 自己的檔案。bot 已有不是本工具部署的規則時，依下方的衝突處理。
細節見 [orca/README.md](orca/README.md)。

## 從舊名稱 claude-settings 更新

這個專案原本叫 `claude-settings`。用舊名稱安裝過的電腦，執行一次上方的安裝指令即可，
不需要先移除。指令會搬移下列兩個資料夾，每搬移一項輸出一行 `migrated`：

| 內容 | 舊位置 | 新位置 |
|---|---|---|
| repo 的 clone | `~/.claude-settings` | `~/.agent-settings` |
| 安裝紀錄與備份 | `~/.claude/.claude-settings` | `~/.claude/.agent-settings` |

已安裝的檔案不會被當成衝突，之後移除時仍會還原先前備份的原檔。
有衝突時不會搬移任何資料夾，處理方式見下一節。

執行時終端機不要停在 `~/.claude-settings` 內：Windows 會因此無法搬移而停止，離開該資料夾後再執行一次即可。

同一項內容的舊位置與新位置都存在時，指令會列出兩個路徑，以結束碼 2 停止，不寫入任何檔案；加上 `--replace` 也一樣。
請確認哪一份才是正確的，把另一份移到別處，再執行一次。安裝紀錄的資料夾內有原檔的備份，不要沒看內容就刪除。

## 遇到既有檔案

`~/.claude` 內有不是這個工具安裝的同名檔案，或這個工具安裝的檔案被你手動改過時，
指令會列出所有衝突並停止，**不寫入任何檔案**。
agy 與 bot 的部分也一樣：三部分會先一起檢查，任一部分有衝突，三部分都不寫入。

bot 會修改自己的規則，所以部署後被刪除的檔案也算衝突。指令會列出內容差異（`-` 是專案、`+` 是 bot；
疑似機密的行會隱藏）。要保留 bot 的修改，先把它收回 `orca/project-supervisor/` 再更新；要放棄則用 `--replace`。
同名的 bot 超過一個時以結束碼 2 停止，不寫入任何檔案；加上 `--replace` 也一樣。請只保留一個同名的 bot 再執行。

確定要取代時加上 `--replace`，原檔會先備份：

Linux：

```text
curl -fsSL https://raw.githubusercontent.com/flysangel/agent-settings/main/tools/setup.sh | bash -s -- --replace
```

Windows PowerShell：

```text
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/flysangel/agent-settings/main/tools/setup.ps1))) --replace
```

| 被取代的內容 | 存放位置 | 移除時 |
|---|---|---|
| 不是這個工具安裝的原檔 | `~/.claude/.agent-settings/backups/` | 還原到原位 |
| 你對已安裝檔案的手動修改 | `~/.claude/.agent-settings/discarded/<時間>/` | 保留，不還原 |
| agy 部分：不是這個工具安裝的原檔 | `~/.gemini/config/.agent-settings/backups/` | 還原到原位 |
| agy 部分：你對已安裝檔案的手動修改 | `~/.gemini/config/.agent-settings/discarded/<時間>/` | 保留，不還原 |
| bot 部分：不是這個工具安裝的原檔 | `~/.orca/bots/<資料夾>/.agent-settings/backups/` | 還原到原位 |
| bot 部分：bot 或你對已安裝檔案的修改 | `~/.orca/bots/<資料夾>/.agent-settings/discarded/<時間>/` | 保留，不還原 |

## 移除

Linux：

```text
curl -fsSL https://raw.githubusercontent.com/flysangel/agent-settings/main/tools/setup.sh | bash -s -- remove
```

Windows PowerShell：

```text
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/flysangel/agent-settings/main/tools/setup.ps1))) remove
```

Claude、agy 與 bot 三部分一起移除；agy 已經解除安裝時也一樣。bot 部分依安裝紀錄移除，bot 改名後也能移除；記憶保留。
只刪除這個工具安裝的檔案，並還原備份的原檔；`~/.claude`、`~/.gemini/config` 與 bot 資料夾的其他內容不受影響。
`~/.agent-settings` 這份 clone 不會被刪除，需要時請自行刪除。

## agy worker 的 push 攔截

以 `AGENT_SETTINGS_WORKER=1` 啟動的 agy，或 agy 的 subagent，執行 git push 時會被拒絕並得知原因；
維護者直接使用的 agy 不會被攔截。

攔截只是第一層：hook 失敗或逾時時 agy 會放行，腳本內部或 git alias 裡的 push 也看不出來。
是否發生過 push，仍由 `sdd-drive` 的驗收檢查判定。細節見 [agy/README.md](agy/README.md)。

## 在專案導入 Spec Kit

5 個 SDD skill 在 Claude 與 agy 都以相同的 `/<skill>` 指令使用。`sdd-init`、`sdd-update`、`sdd-rebuild`、`sdd-drive`
只由維護者啟動；agy 沒有「只能由人啟動」的設定，只能靠 skill 內的規則限制，保證程度比 Claude 低。`sdd-grill` 沒有這項限制。

安裝後，在要使用 Spec Kit 的專案開啟 Claude Code 或 agy：

| 指令 | 作用 |
|---|---|
| `/sdd-init` | 導入當下最新穩定版的 Spec Kit；既有檔案不會被覆蓋，重複執行不產生異動 |
| `/sdd-init remove` | 移除 `/sdd-init` 建立且之後沒有被修改過的檔案；`specs/` 與你改過的檔案都會保留 |

導入、更新與移除都同時涵蓋 Claude（`.claude/skills/speckit-*`）與 agy（`.agents/skills/speckit-*`），
兩家使用同一版本，不需要安裝 agy。只有 Claude 的既有專案執行 `/sdd-update` 就會補上 agy。

專案不在任何 git repository 內時，`/sdd-init` 會建立 repository，並產生一個只含導入檔案的初始 commit；
你原有的檔案不會被提交，執行 `/sdd-drive` 前請自行提交。已在 repository 內時不建立也不 commit；
無法確定是否在 repository 內時不建立，並說明原因。初始 commit 沿用你的 git 身分、預設分支、簽章與 hook，
失敗時保留導入的檔案並列出下一步。`/sdd-init remove` 保留 repository 與所有 commit。

### 與 Spec Kit 官方流程的對照

| 階段 | Spec Kit 官方（含 git extension） | 本專案 |
|---|---|---|
| 導入 | `specify init` | `/sdd-init` |
| 建立 repository | constitution 之前自動執行 `speckit.git.initialize` | 已由 `/sdd-init` 提供 |
| constitution | `/speckit-constitution` | `/sdd-grill` 或 `/sdd-rebuild` 呼叫它 |
| 功能分支 | specify 之前自動執行 `speckit.git.feature` | `/sdd-drive` 開始做每份 spec 時建立 |
| spec | `/speckit-specify`，一次一份 | `/sdd-grill` 或 `/sdd-rebuild` 呼叫它，一次可多份 |
| plan、tasks、implement、converge | 各自的 `/speckit-*` 指令 | `/sdd-drive` 依序交給執行者（subagent） |
| 各階段的 commit | `speckit.git.commit`，預設關閉 | `/sdd-drive` 的執行者（subagent）進行 |

本專案不安裝官方的 git extension：它在每次 specify 之前建立分支，與 `/sdd-grill` 一次產生多份 spec、
`/sdd-drive` 自行建立分支的流程重疊。它的初始 commit 也會提交目錄內所有檔案，可能把機密一併提交。

前置需求是 `uv`、`git`、`bash` 都在 `PATH` 上，並且可以連線到 PyPI。Windows 的 `bash` 是隨 Git for Windows 安裝的 Git Bash。
在任一平台導入並提交的專案，在另一個平台 clone 後不需要重新導入。細節見
[claude/skills/sdd-init/README.md](claude/skills/sdd-init/README.md)。

## 更新專案的 Spec Kit

| 指令 | 作用 |
|---|---|
| `/sdd-update` | 把 `/sdd-init` 導入的 Spec Kit 更新到當下最新的穩定版；沒有參數，不能指定版本或降版 |

沒有被修改的 Spec Kit 檔案會換成新版，新版新增的檔案會被建立，不再提供的會被移除；
你改過的檔案保留不動，新版內容另存在 `.specify/sdd-update/<原路徑>.new` 供比對。
`.specify/memory/`（constitution）與 `specs/` 永遠不動。
已是最新穩定版且兩家都有時不產生任何異動；只有 Claude 時仍會補上 agy。

前置需求：專案已由 `/sdd-init` 導入；`uv`、`git`、`bash` 都在 `PATH` 上（Windows 的 `bash` 是 Git Bash）；
可以連線到 PyPI。細節見 [claude/skills/sdd-update/README.md](claude/skills/sdd-update/README.md)。

## 從需求追問出 constitution 與 spec

| 指令 | 作用 |
|---|---|
| `/sdd-grill <需求描述>` | 一次一題追問到 constitution 的原則與每個功能都有結論；你確認摘要後由 Spec Kit 產生 constitution 與 spec，然後停止 |

確認摘要之前不寫入 constitution 與 `specs/`；進度存在不入庫的 `.specify/sdd-grill/`，中斷後再執行會接續，也可以換另一家接續。
產生完畢後 `.specify/feature.json` 指向這一批編號最小的 spec。有產生 spec 時，回報列出兩種下一步，由你決定：
自己輸入 `/sdd-drive`，或交給 Orca 的「Project Supervisor」監督（需要 Orca 與該 bot，沒有時選前者）。
技術內容不寫進 spec：整個專案的限制列入 constitution，其餘存成該 spec 的 `plan-input.md`，交給 plan。
缺少的治理條文（修訂程序、版本規則、遵循檢查）會以建議值列在摘要，同步報告只在回報中呈現；修改過產生的 spec 會重新檢查品質。
前置需求：專案已導入 Spec Kit（`/sdd-init`）、`uv`。細節見 [claude/skills/sdd-grill/README.md](claude/skills/sdd-grill/README.md)。

## 在新專案以舊專案的 constitution 與 spec 重建

| 指令 | 作用 |
|---|---|
| `/sdd-rebuild <舊專案路徑>` | 在新專案執行：以舊專案既有的 constitution 與 spec 為依據，你逐項保留、修改、合併或捨棄，確認後由 Spec Kit 依相依順序產生 constitution 與 spec |

只有這一個指令，不需要先在舊專案執行任何指令。舊專案只被讀取、從頭到尾不會被寫入；沒有 spec 或只有部分時，
從舊專案的文件、設定、測試與程式碼導出，每項需求附依據。確認摘要之前不寫入 constitution 與 `specs/`；全新的需求不納入，
重建完成後以 `/sdd-grill` 處理。進度存在不入庫的 `.specify/sdd-rebuild/`，中斷後再執行會接續，也可以換另一家接續。
舊 spec 的技術內容會列出，由你決定是否沿用；沿用的依相同規則放到 constitution 或 `plan-input.md`。
治理條文的建議、同步報告與品質檢查的處理和 `/sdd-grill` 相同。
有產生 spec 時，下一步的兩種選擇和 `/sdd-grill` 相同。前置需求：新專案已導入 Spec Kit（`/sdd-init`）、同時部署 `sdd-grill`、`uv`。
細節見 [claude/skills/sdd-rebuild/README.md](claude/skills/sdd-rebuild/README.md)。

## 依序把每份 spec 做到完成

| 指令 | 作用 |
|---|---|
| `/sdd-drive` | spec 確認後，依編號一份一份做完 plan、tasks、implement，腳本親自執行測試，再以 Spec Kit 的對照檢查確認沒有漏做，才開始下一份 |

只由維護者在主 session 輸入。`sdd-drive` 只判定下一步、登記、驗收、執行測試，不啟動模型；主 session 把每一步交給它自己的 subagent
（Claude 派 Claude 的、agy 派 agy 的，不啟動另一家），Orca bot 的 worker 也可使用同一套介面。
進度在兩家之間可以接續；另一個指令正在佔用專案時，會顯示是哪一家、從何時、在測試哪份 spec。過程不等核可，只在失敗、驗收不符、對照檢查找到漏做、測試不通過或步驟未結束時
停止並回報；再輸入一次 `/sdd-drive` 會依檔案與紀錄接續。未結束的步驟一直佔用專案，直到完成或由你明確放棄（放棄不算失敗，變更保留）。
導入前已全部勾選的 spec 是既有的基準，只測試、不做對照檢查。
implement 時，標 `[P]` 的任務由多個 subagent 同時執行，最多 5 個；執行者無法啟動 subagent 時依序執行。
產生 plan 時一併使用該 spec 的 `plan-input.md`；plan 之後新增或修改的項目會使流程停止，由你決定重做 plan 或維持原樣。
開始實作前，該 spec 的 checklist 有未勾選的項目也會停止（不算失敗），由你決定先審完或仍要繼續（只有一次有效）。
每份 spec 一個分支、後一份疊在前一份之上；執行者會 commit，但一律不 push。紀錄存在不入庫的 `.specify/sdd-drive/`，
要重設請用 `clear`，不要手動刪除。前置需求：已導入 Spec Kit（`/sdd-init`）、同時部署 `sdd-grill`、`uv` 與 `git`。
細節見 [claude/skills/sdd-drive/README.md](claude/skills/sdd-drive/README.md)。

## 交給 Project Supervisor 監督

spec 確認後，可以不自己輸入 `/sdd-drive`，改由 Orca bot「Project Supervisor」監督到合併。前置需求：

- Orca 有這個 bot，且已用上方的安裝指令部署。
- `gh` 已登入；專案有 `origin`，預設分支是 `main`，並設有 CI。
- constitution 與 spec 已 commit。

在 bot 的對話中告訴它專案路徑，並要它監督這個專案。這就是授權：合併門檻全部通過時，它可以在這個專案 push、開 PR 與合併。

bot 會做的事：

1. 文件還沒進入 `main` 時，先用獨立的 PR 併入。
2. 依編號一次做一份 spec：從最新的 `main` 開分支，完成後開一個以 `main` 為 base 的 PR，合併後才做下一份。
3. 在專案旁的 clone `<資料夾名稱>-bot` 工作，不改動你的專案資料夾。
4. 每小時總回報一次，全部合併後結案回報；介入都有紀錄。

非紅線的問題 3 分鐘沒有回覆就採用推薦答案並記錄；同一個卡點最多自動修補 2 次。遇到下列紅線則停下來等你，不論多久：

- 你未提交的改動會受影響。
- 保護檔被改動、分支分岔、PR 衝突或疑似機密外洩。
- 需要修改 spec 或 constitution。
- 你修改了正在實作的 spec，或不再需要它（見下方）。
- checklist 有未勾選的項目，或 `plan-input.md` 有尚未套用、無法判讀的項目。
- 用量無法自動恢復、連續失敗或修補 2 次仍失敗。

合併門檻沒有通過的 PR 也會保留等你確認，例如高風險改動，或 bot 自行決定過需求取捨。有任何提問還沒有回覆時也不會合併。

監督期間可以繼續修改 spec：commit 後告訴 bot 重新交付。

- 還沒開始的 spec：新的內容先以文件 PR 併入 `main`，再開始實作。
- 正在實作的 spec：bot 保留 PR 並詢問。選擇重做時，以新版從 plan 重新開始，沿用同一個 PR；選擇以舊版合併時，新版不會實作，回報會列出這些文件。
- 撤回 spec：在你的 commit 與 `main` 都刪除它，再重新交付。
- 撤回或改名進行中的 spec，或自己把它完成：重新交付後，bot 停下來問你要繼續或放下。選擇放下時，請先關閉它的 PR；bot 刪除遠端分支並回到 `main`，已有的 commit 保留在 clone。自己完成的 spec 要合併到 `main`，bot 才會繼續下一份。
- 文件 PR 的內容全部撤回，或要改交別的文件：關閉該 PR 並重新交付，bot 會接著處理。文件沒有改變時，bot 視為你不接受，會停下來告訴你。

部署的檔案與專用工作目錄的細節見 [orca/README.md](orca/README.md)。

## 部署工具的結束碼

| 碼 | 意義 |
|---|---|
| 0 | 成功 |
| 1 | 執行失敗，例如無法取得 repo 或沒有寫入權限 |
| 2 | 有衝突或手動修改，或新舊名稱並存，或有多個同名的 bot，沒有寫入任何檔案 |
| 3 | 缺少必要指令 |

## 開發

```text
uv run --with pytest pytest                      全部（整合測試需要網路）
uv run --with pytest pytest -m "not network"     只跑不需要網路的測試
```

規格與設計文件在 `specs/`，專案原則在 `.specify/memory/constitution.md`。
