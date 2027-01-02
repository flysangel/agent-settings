# agent-settings Constitution

agent-settings 是個人化 AI 設定，包含 Claude（CLAUDE.md 與 SDD skill）、agy（Antigravity）與 Orca bot
的設定，以及一行部署指令；SDD 以 Spec Kit 為主。

## Core Principles

### I. 只包裝、不修改 Spec Kit

- Spec Kit 的檔案（`.specify/` 內由它產生的檔案與 `speckit-*` skill）一律由 Spec Kit 官方工具產生與更新。
  本專案的 skill 只呼叫它們，MUST NOT 手寫或修改這些檔案的內容。
- 把官方工具產生的檔案原樣複製到專案，以及只在 git 的 index 記錄檔案模式而不改變檔案內容，不算修改。
- 本專案的工具可以在 `.specify/` 內新增自己的檔案（例如導入紀錄）。這些檔案不是 Spec Kit 產生的，
  不受上述限制；工具 MUST 記錄哪些檔案是自己建立的，讓它們與 Spec Kit 產生的檔案分得清楚。
- `.specify/feature.json` 是 Spec Kit 用來記錄目前處理哪個功能的本機狀態檔，不入庫，Spec Kit 每次切換功能都會改寫它。
  本專案的工具可以改寫它的 `feature_directory` 來切換目前的功能；這是使用 Spec Kit 提供的切換機制，不算修改。
  這個例外只限於這個狀態檔，不延伸到 Spec Kit 的範本、腳本、設定與 `speckit-*` skill。
- 本專案的 skill 產生的文件 MUST 符合 Spec Kit 對該文件的內容規定；spec MUST NOT 含技術內容。
- 刻意與 Spec Kit 的規定不同時，MUST 寫明理由。

理由：專案要能持續更新 Spec Kit，不修改上游檔案才不會在更新時產生衝突或遺失修改。
只規定不修改檔案，沒有約束產生的文件內容，技術限制曾因此寫進 spec 而沒有被檢查出來。

### II. Windows 與 Linux 完全對等

- 每個功能在 Windows 與 Linux MUST 有相同的行為。
- 程式 MUST 有自動測試，且在 Windows 與 Linux 的 CI 上都通過才能合併。
- Markdown 規則 MUST NOT 以檢查用詞的自動測試驗證，由維護者審閱。
- 只在其中一個平台能用的功能 MUST NOT 合併。

理由：沒有明確的驗收門檻時，較少日常使用的平台最容易悄悄壞掉。
檢查規則文字的測試讓每次調整措辭都要同步修改測試，卻驗證不了規則是否有效；測試應該留給會出錯的程式行為。

### III. 保護既有檔案

- MUST NOT 覆蓋或刪除不是本專案工具自己建立的檔案。
- 遇到衝突 MUST 停止並回報。
- 部署時，本專案工具自己安裝的檔案 MUST 直接覆蓋為 repo 的版本，即使安裝後被修改過；MUST NOT 為此備份、另存或還原，
  需要舊內容時由 git 追溯。
- 安裝位置有不是本專案工具安裝的同名檔案時 MUST 停止並回報，MUST NOT 覆蓋；由維護者自行處理該檔案後再執行。
- 所有操作重複執行 MUST 得到相同結果。

理由：工具會寫入使用者的 `~/.claude` 與各個目標專案，這些地方有使用者自己的內容。
從本專案部署的內容在 repo 都有一份，可以由 git 追溯；不是本工具安裝的檔案不在 git 裡，覆蓋後找不回來。

### IV. 先確認再寫入

- 會產生或改寫 constitution、spec 的 skill MUST 先呈現摘要或草稿，維護者確認後才寫入。
- 無法從專案或對話取得依據的內容 MUST 標為待確認，MUST NOT 寫成事實。

理由：spec 是後續 plan 與實作的依據，錯誤內容一旦寫入會一路放大。

### V. 個人使用、repo 公開

- 內容只為維護者自己的偏好設計，不為其他使用者提供可調選項。
- repo 是公開的，MUST NOT 提交機密、憑證、機器專屬路徑與個人信箱。
- 機密值 MUST NOT 出現在對話、進度檔與產出中，只記錄它的位置或用途。

### VI. 文件語言

- constitution 與 spec MUST 使用繁體中文，MUST、SHOULD 等規範詞保留英文。
- Skill MUST 以英文撰寫，且每個 skill 的資料夾 MUST 有一份繁體中文的 README 簡述。

### VII. Python script 以 uv 執行、只用標準函式庫

- Python script MUST 以 uv 執行。
- Python script MUST 只使用標準函式庫，MUST NOT 依賴第三方套件。

理由：現有的 script 都是如此，寫成原則讓之後新 skill 的 plan 一致。

### VIII. SDD 流程與監督分層

- 本專案是個人化 AI 設定，名稱是 agent-settings，包含 Claude（CLAUDE.md 與 SDD skill）、agy（Antigravity）與 Orca bot 的設定；Orca bot 位於上層，由它驅動 Claude 與 agy 兩家 agent 的模型。
- 由 bot 監督時，bot 判斷複雜度並把 SDD 的每個步驟派給 Claude 或 agy，並負責介入、push、PR、合併與回報；下一步、測試結果與是否完成 MUST 由 sdd-drive 判定，MUST NOT 採信執行者的說法。
- sdd-drive 只負責判定下一步、驗收與執行測試，MUST NOT 自行啟動模型；步驟由 Claude 或 agy 的 subagent，或 Orca bot 派出的 worker 執行，三者使用同一套介面。
- 沒有 Orca 時，sdd-drive MUST 仍能單獨把 spec 做完：從 Claude 啟動就全程使用 Claude，從 agy 啟動就全程使用 agy。混用兩家模型只由 Orca bot 負責。
- bot 監督的每份 spec MUST 有自己的分支與一個以 main 為 base 的 PR，從最新的 main 開始，不疊在未合併的分支上；執行步驟的 agent 只 commit，MUST NOT push。
- 把專案交給 bot 監督即視為授權它在該專案 push、開 PR，並在合併門檻全部通過後自動合併；門檻未通過時 MUST NOT 合併。這項授權只適用於 bot 監督的工作，不適用於一般對話。
- SDD 的每個步驟不論由 Claude 或 agy 執行，MUST 依 Spec Kit 官方的 skill 進行，產出 MUST 符合 Spec Kit 的規範。
- Claude 與 agy 的設定完全對等：個人偏好與所有 SDD skill 在兩家都 MUST 可用，且行為一致。
- 由 bot 監督時，高風險的實作（契約、機密、跨平台、資料遷移，以及無法判斷複雜度的）的 PR MUST 等維護者確認後才能合併；
  另一家模型的審查只作為給維護者的參考意見。

理由：Orca 在上層才能使用兩家模型；驗收留在 sdd-drive，結果不依賴執行者的說法，Orca 改版或停用時 SDD 流程仍可運作。
跨家驗證的完整機制（輪數、仲裁、備援）對個人使用過重；高風險的改動由維護者確認即可，另一家的意見只需附在 PR。

### IX. 程式與規則的分界

- 只有符合下列任一項的行為才 MAY 寫成程式：做錯了無法復原或會影響外部；結論不能依賴執行者自己的說法；
  必須在不喚醒模型的情況下執行。
- 不符合上述任一項的行為 MUST 寫成 Markdown 規則，MUST NOT 為它寫程式。
- 每份 plan 新增或保留程式時 MUST 說明它符合哪一項。
- 平台或官方工具已提供的功能 MUST 直接使用，MUST NOT 自行重做。

理由：AI 寫程式的成本很低，每一條防禦性的要求都會變成程式與測試；沒有明確的分界時，個人設定的專案長成了數萬行的工具。

## Governance

- 本 constitution 優先於其他開發慣例。
- 修訂 MUST 經維護者確認，並更新版本號。
- 遵循檢查：每份 plan MUST 對照本 constitution 的原則；實作後的對照檢查 MUST 把違反原則之處列為待修正的工作。
- 版本規則：移除或改變原則時升主版號；新增原則或規則時升次版號；文字修正時升修訂號。

**Version**: 2.0.0 | **Ratified**: 2026-11-19 | **Last Amended**: 2027-01-02
