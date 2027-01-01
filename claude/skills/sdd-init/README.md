# sdd-init

在目前的專案導入最新穩定版的 [Spec Kit](https://github.com/github/spec-kit)，或把它移除。
在 Claude 與 agy 都能使用，指令相同；只由維護者啟動。

- Claude：設定為 agent 無法自行觸發。
- agy：沒有這種設定，只能靠 skill 內的規則限制（不是維護者要求時，先詢問、不執行任何指令），保證程度比 Claude 低。
- 在 agy 使用前，先在 `agy` 位於 `PATH` 上的環境執行本 repo 的 `tools/deploy.py`，它會把這個 skill 安裝到 agy 的 plugin。

## 用法

| 指令 | 作用 |
|---|---|
| `/sdd-init` | 導入當下最新的穩定版 Spec Kit（同時供 Claude 與 agy 使用） |
| `/sdd-init remove` | 移除兩家中由 `/sdd-init` 建立、且之後沒有被修改過的檔案 |

導入完成後會回報版本、建立與略過的檔案，以及下一步的兩條路：
`/sdd-grill`，或 `/speckit-constitution` 再 `/speckit-specify`。

## 前置需求

- `uv`、`git`、`bash` 都在 `PATH` 上。
- Windows 的 `bash` 只承認隨 Git for Windows 安裝的 Git Bash，而且 Git for Windows 的 `git` MUST 在 `PATH` 上：
  導入前會詢問 `git` 它的安裝位置，再確認其中有 `bash.exe`，所以 Git for Windows 裝在哪裡都可以。
  WSL 的 `bash.exe`（例如 `System32` 內的那一個）與其他來源的 bash 不算；`PATH` 上誰排在前面不影響結果。
  找不到時會顯示 `missing   bash (Git Bash, included with Git for Windows)`，不建立任何檔案。
- 這項檢查只確認這台機器有 Git Bash。之後實際執行 Spec Kit 腳本的是 Claude 或 agy 的指令工具，
  使用哪一個 shell 由該 agent 決定，`/sdd-init` 不會改變。
- 需要網路：向 PyPI 查詢最新穩定版，並由 `uv` 下載官方工具 `specify-cli`。
  已完整導入的專案再次執行時不會連線。

缺少工具或無法取得版本時，指令會說明原因並停止，不建立任何檔案，也不會改用其他方式安裝。

## Claude 與 agy

- 不論由哪一家執行，一次導入兩家的 Spec Kit，版本相同，共用 `.specify/`。在 Claude 執行時不需要安裝 agy。

  | 使用者 | Spec Kit skill 的位置 |
  |---|---|
  | Claude | `.claude/skills/speckit-*` |
  | agy | `.agents/skills/speckit-*` |

- 你自己的 agy skill（`.agents/skills/` 中 `speckit-*` 以外的內容）不讀也不寫；已存在的同名檔案一律略過。
- 只有 Claude 的既有專案，再次執行 `/sdd-init` 不會補上 agy，請改用 `/sdd-update`。
- 這一版 Spec Kit 無法讓兩家並存時，指令會停止，不改動專案。
- `.agents/skills` 與 `.claude/skills` 以符號連結指向同一位置時，指令會停止並回報；移除連結後再執行。
- 寫入專案失敗時，會還原到執行前的狀態。連還原也失敗時會列出可能不完整的路徑；
  排除原因後再次執行 `/sdd-init` 即可完成，你修改過的檔案不會被覆蓋。

## 會做的事

- Spec Kit 的檔案全部由官方工具產生，再原樣複製到專案中**還不存在**的位置。
  已存在的檔案 MUST NOT 被覆蓋或修改，被略過的檔案會逐一列出。
- 兩個平台一律使用 `sh` 腳本（Windows 由 Git Bash 執行），所以在任一平台導入並提交的專案，
  在另一個平台 clone 後不需要重新導入。
- 導入後會多出兩個不屬於 Spec Kit 的檔案：

  | 檔案 | 用途 |
  |---|---|
  | `.specify/sdd-init.json` | 導入紀錄：版本、建立了哪些檔案與當時的內容雜湊，供移除與更新判斷 |
  | `.specify/.gitattributes` | 一行規則，讓 `.specify/scripts/bash/*.sh` 在 Windows 也維持 LF 換行 |

- 版本控制的處理依專案是否已在 git repository 內而定，見下一節。

## git repository 與初始 commit

| 專案的狀態 | 行為 |
|---|---|
| 不在任何 repository 內 | 建立 repository 與一個初始 commit |
| 已在 repository 內（含子目錄、worktree、尚無 commit） | 不建立、**不 commit**；只把新建的 `.sh` 以 `git add --chmod=+x` 加入暫存區，讓執行權限記進 index |
| 無法確定（例如 git 因擁有者不符而拒絕讀取） | 不建立 repository，並說明原因 |

- 初始 commit 只含導入的檔案與導入紀錄，訊息是 `chore: add Spec Kit <版本> with sdd-init`。
  其他檔案不會被提交，需由你自行提交（執行 `/sdd-drive` 之前）。
  導入後被修改過、或被 git ignore 規則排除的導入檔案也不會放入，會以 `excluded` 逐一列出。
- 先前已導入、但仍不在 repository 內的專案，再次執行 `/sdd-init` 會補上 repository 與初始 commit。
- 使用你既有的 git 身分、預設分支、簽章與 hook，不修改也不略過；沒有設定身分時 commit 會失敗。
  不設定遠端，也不 push。

### 失敗時

結束碼 5 表示導入已完成，但建立 repository 或初始 commit 失敗。導入的檔案一律保留，不會自動重試。

| 失敗的步驟 | 保留了什麼 | 下一步 |
|---|---|---|
| `git init` | 導入的檔案；沒有建立 repository | 排除原因後再次執行 `/sdd-init` |
| `git add` 或寫入導入紀錄 | 導入的檔案與 repository | 排除原因後，依指令列出的 `git add`、`git add --chmod=+x`、`git commit` 自行執行 |
| `git commit` | 導入的檔案與 repository，檔案已在暫存區 | 排除原因後執行列出的 `git commit` |

repository 一旦建立，再次執行 `/sdd-init` 不會 commit。
有 `excluded` 的被修改檔案時，執行列出的 `git add` 之前請先檢查它們。

## 不會碰的東西

- `specs/` 與專案的其他內容。
- 既有的同名檔案，包含以其他方式導入的 Spec Kit 檔案。
- 移除時，被你修改過的檔案（例如寫好的 `.specify/memory/constitution.md`）會保留並列出。
- 沒有導入紀錄，或紀錄無法辨識時，移除不會刪除任何檔案。
- 移除時，repository 與所有 commit 都保留（包含 `/sdd-init` 建立的 repository）；
  檔案的刪除不會自動提交，需由你提交。
