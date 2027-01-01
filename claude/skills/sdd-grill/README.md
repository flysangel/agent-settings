# sdd-grill

以一段需求描述為起點，一次一題地追問，直到 constitution 的原則與每個功能都有結論；
維護者確認決策摘要後，交給 [Spec Kit](https://github.com/github/spec-kit) 產生 constitution 與 spec，然後停止。

## 用法

| 指令 | 作用 |
|---|---|
| `/sdd-grill <需求描述>` | 以這段需求開始追問；有先前的進度時，先列出已決定的事項並詢問接續或重新開始 |
| `/sdd-grill` | 沒有附需求時：有先前的進度就接續，沒有就先請你說明需求 |

Claude 與 agy 都用同一個指令 `/sdd-grill`（`agy` 在 PATH 上時，`tools/deploy.py` 會一併安裝到 agy）。
全新專案、有新需求或方向未定時，兩家也可能主動使用它（`disable-model-invocation` 沒有設定）。
單純的意見詢問、技術選型或實作既有的 spec 不會使用它。

## 兩家的差異與接續

| 項目 | Claude | agy |
|---|---|---|
| 提問 | `AskUserQuestion` | `ask_question`，建議的選項標 `(Recommended)` |
| 產生文件 | 以 Skill 工具呼叫 `speckit-*` | 讀取專案的 `.agents/skills/<name>/SKILL.md` 並完整照做 |
| 儲存進度 | 以 here-document 傳給 `save` | 寫出 `.specify/sdd-grill/draft.json`，再執行 `save --draft`（腳本讀取後即刪除） |

提問工具不能用時改以文字提問並等你回答，空白的回答不算同意。
進度存在專案內，所以可以在一家中斷後，換另一家在同一個專案執行 `/sdd-grill` 接續。
接手的那一家需要自己的 Spec Kit skill（Claude 為 `.claude/skills/`，agy 為 `.agents/skills/`）；缺少時會列出並請你執行 `/sdd-update`。

## 前置需求

- 專案已導入 Spec Kit。沒有 `.specify/` 時會請你先執行 `/sdd-init`，不開始追問，也不建立任何檔案；
  Spec Kit 缺少產生 constitution 或 spec 所需的檔案時，會列出缺少的項目並停止。
- `uv`：腳本 `scripts/sdd_grill.py` 一律以 `uv run` 執行，只用 Python 標準函式庫。
- `git` 非必要：有的話用來偵測「上次討論之後有沒有新的 commit」。

## 流程

1. 先執行 `check`（只讀），確認 Spec Kit 可用並取得專案現況，再讀取既有的 constitution、spec、README 與程式碼；
   能查到的事自己查，不問你。
2. 依序追問：先 constitution 的**原則**，再**功能清單**與相依關係，然後**逐一**討論每個功能的使用情境、範圍與邊界情況。
   每則訊息只有一題，以提問工具呈現，建議排第一並附理由；含糊的回答會繼續追問，矛盾會被指出；
   不討論也不推薦技術，你提到的技術內容依[技術內容](#技術內容)一節記錄。
3. 全部有結論或已延後時，呈現摘要：已決定、[建議的治理條文](#治理條文與同步報告)、已延後與原因、
   每項技術內容（是否為限制與去處）、依相依排列的功能順序。
   **你確認之前，constitution 與 `specs/` 不會有任何寫入。**
4. 確認後依序使用 `speckit-constitution`（只在需要新建或你同意修訂時）與 `speckit-specify`（一次一個功能，
   被依賴的在前），所以 spec 的編號就是建議的施工順序，並接在既有 spec 之後。產生後逐條比對摘要，
   沒有依據的規則移除或先問你，spec 中的技術內容一律移除。修改過 spec 就依最後版本重新檢查品質，
   更新該 spec 的 `checklists/requirements.md`（只切換有變的勾選標記；檔案不存在時不建立）；沒有修改就不重新檢查，
   只有中斷後接續時，會對最後一份已記錄的 spec 重做一次比對與檢查。
5. 執行 `plan-input` 寫出各 spec 的 `plan-input.md`、`verify` 檢查結果、`focus` 指向第一份新 spec、`clear` 清除進度，
   列出每份 spec 的位置、相依、要交給 plan 的內容、品質檢查仍不通過的項目與建議順序。
   品質檢查不通過不算失敗，但 `/sdd-drive` 會在實作該 spec 前因此停止。產生了 spec 時，下一步有兩種，由你決定：
   - 自己輸入 `/sdd-drive`（自動使用 `plan-input.md`）。
   - 交給 Orca 的「Project Supervisor」監督；需要 Orca 與該 bot，沒有時用上一種。

   也可以改用原生的 `/speckit-plan`，依序逐一執行（要自己把 `plan-input.md` 作為輸入）。
   sdd-grill 在這裡停止，不執行 `/sdd-drive`，也不啟動或聯絡 bot。
   需求只涉及原則、沒有任何功能時，只建立或修訂 constitution，不產生 spec，`.specify/feature.json` 不變；
   下一步是檢查既有 spec 是否需要依新原則調整。

## 治理條文與同步報告

Spec Kit 要求 constitution 有三項治理條文：**修訂程序**、**版本規則**、**遵循檢查**。新建或修訂 constitution 時，
sdd-grill 在呈現摘要前檢查是否缺少（修訂時一併看既有條文），以 Spec Kit 的內容為底稿寫出缺少的條文，
列在摘要並標明是建議值，不另外發問。constitution 不修改時不檢查。

- 確認摘要就是同意這些條文，之後與其他條文相同，不會被當成沒有依據而移除。
- 你可以修改文字，或拒絕其中幾項；拒絕的不寫入，同一次對話不再提出。
- 確認前的建議不存入進度，接續時重新檢查；你修改過的會立刻存入。

`speckit-constitution` 會在檔案開頭的註解留下供人審閱的同步報告（Sync Impact Report）。sdd-grill 先在訊息中完整呈現，
再於 commit 前移除那段註解，其他內容不動，最後的回報再列一次重點。`verify` 會檢查報告是否還留著；
還在時由 sdd-grill 呈現並移除後重新檢查，不需要你處理。

## 技術內容

spec 只寫「做什麼」與「為什麼」。你提到的技術內容分成**限制**（說死、必須遵守）與**非限制**（偏好或還沒有答案的問題），
不寫進 `spec.md`：

| 內容 | 去處 |
|---|---|
| 整個專案的限制 | constitution 的原則 |
| 單一功能的限制、非限制 | `specs/<name>/plan-input.md`，與 spec 一起 commit |

限制沒說明範圍時只問一題：整個專案，還是這個功能；非限制不發問。批次中沒有任何功能時，非限制沒有地方保存，
只列在「已延後」。

`plan-input.md` 可以直接修改（內容不得含密碼、金鑰、權杖等機密值）：

```markdown
<!-- 說明文字 -->
# Plan input

- [constraint] 只使用標準函式庫
- [not-a-constraint] 偏好單一執行檔
```

一行一項，以 `[constraint]` 或 `[not-a-constraint]` 開頭；縮排兩個以上空白的下一行接續該項。
可以有空白行、`#` 標題與 `<!-- -->` 註解；其他任何一行都是問題，會讓 `/sdd-drive` 停下來，
包括縮排的帶標籤項目，以及與註解寫在同一行的文字。
檔案已存在且內容不同時，sdd-grill 不覆蓋它，回報後停止。

## 進度

- 每個決定之後，進度存到 `.specify/sdd-grill/progress.json`。這個資料夾只屬於 sdd-grill，
  裡面有一份它自己寫的 `.gitignore`（內容是 `*`），所以進度不會出現在 `git status`，也不會被提交；
  不修改 Spec Kit 的 `.specify/.gitignore` 與專案的 `.gitignore`，也不登記在 `.specify/sdd-init.json`。
- 中途結束、產生失敗或檢查不通過時保留進度，再次執行 `/sdd-grill` 會從上次的地方接續；文件成功產生後清除。
  確認摘要之後接續時，同樣可以選擇重新開始：只清除進度，已產生的 constitution 與 spec 原樣保留給你處理。
  檢查不通過的原因若是既有 spec 或 constitution 在期間被修改，重跑也會停在同一處：把它還原後再執行，或選擇重新開始。
- 這次更新前存下的進度無法接續（顯示為無法讀取）；部署更新前，先完成或放棄進行中的討論。
- 不記錄機密：agent 只記下「需要什麼」，腳本也會拒絕寫入看起來像密碼、金鑰、權杖的值（樣式比對，無法涵蓋所有情況）。
  進度檔被手動加入這類內容時，腳本把它當成無法讀取、不顯示內容；請自行移除後重新執行，或選擇重新開始（會刪除該檔）。
- 「專案在上次討論之後有變更」只看三件事：constitution、每份 `spec.md` 的內容，以及 git 的 `HEAD`。
  未 commit 的程式碼變更不會被偵測（constitution 與 spec 的未 commit 修改會）。
- `.specify/sdd-grill/` 內出現 sdd-grill 不認得的檔案時，不寫入也不刪除，回報後停止。

## 收尾：`.specify/feature.json`

`speckit-specify` 每產生一份 spec 就把 `.specify/feature.json` 指向它，所以產生完畢時會指向最後一份。
`verify` 全部通過後，sdd-grill 以 `focus` 把它改為指向這一批新 spec 中編號最小的一份，
讓你直接用 `/speckit-plan` 時從第一份開始。這是 sdd-grill 對 Spec Kit 檔案唯一的寫入；
這個檔案是 Spec Kit 不入庫的本機狀態，寫入的格式與 Spec Kit 相同。檢查不通過時不會改它。

## 不做的事

- 不覆蓋或修改既有的 spec；新需求一律產生新的 spec，編號接在既有之後。
- constitution 只在你同意修訂時更動；不手寫 constitution 或 spec，也不自行指定編號。
- 不修改 `.specify/feature.json` 以外的 Spec Kit 檔案，不自行執行 `/sdd-init`。
- 不開始 plan、tasks 或實作，不 push。

## 腳本

`scripts/sdd_grill.py` 有六個指令：`check`、`save`、`plan-input`、`verify`、`focus`、`clear`，輸出一律是 stdout 上的一份 JSON。
結束碼：0 成功；1 輸入無效、檢查不通過、`plan-input.md` 或資料夾衝突；3 Spec Kit 未導入或不完整（只有 `check`）。
介面細節見 `specs/005-sdd-grill/contracts/cli.md` 與 `specs/014-tech-placement/contracts/cli.md`。
