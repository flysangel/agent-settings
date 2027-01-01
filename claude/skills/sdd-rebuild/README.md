# sdd-rebuild

在新專案執行，以舊專案既有的 constitution 與 spec 為依據重建。你逐項保留、修改、合併或捨棄，確認摘要後，
由 Spec Kit 依相依順序在新專案產生 constitution 與 spec。舊專案從頭到尾只被讀取，不會被寫入。

## 用法

| 指令 | 作用 |
|---|---|
| `/sdd-rebuild <舊專案路徑>` | 在新專案重建；沒有給路徑時會問你，不會自行搜尋 |

- Claude 與 agy 用同一個指令；agy 的部分由 `tools/deploy.py` 安裝（`PATH` 上有 `agy` 時）。
- 只由維護者啟動：輸入 `/sdd-rebuild` 或明確要求執行。Claude 另以 `disable-model-invocation: true` 阻止模型自行啟動；
  agy 沒有這種設定，只靠 skill 內的規則，保證程度較低。
- 只有這一個指令：不需要先在舊專案執行任何指令，舊專案也不必導入 Spec Kit。

## 前置需求

- 新專案已導入 Spec Kit（沒有時請先執行 `/sdd-init`）。執行中的那一家缺少 `speckit-*` skill 時，
  列出缺少的項目並停止，請你執行 `/sdd-update`；不會改用另一家的檔案。
- `uv`：腳本 `scripts/sdd_rebuild.py` 一律以 `uv run` 執行，只用 Python 標準函式庫。
- 同時部署 `sdd-grill`：腳本載入它的 Spec Kit 狀態檢查與機密樣式。缺少時所有指令都會停止。

## 流程

1. 檢查新專案、舊專案的路徑，並列出舊專案的正規文件（`.specify/memory/constitution.md`、各 `specs/<名稱>/spec.md`
   與 `plan-input.md`）。舊的 `plan.md` 不讀。
2. 舊專案沒有 spec 或只有部分時，從文件、設定、測試與程式碼導出；每項需求附依據，疑點另列，過大時先縮小範圍。
3. 逐項決定保留、修改、合併或捨棄，一次一題並附建議；全新的需求不納入，重建完成後以 `/sdd-grill` 處理。
   技術內容另外決定（見[技術內容](#技術內容)）。
4. 確認摘要後，才經 `speckit-constitution` 與 `speckit-specify` 在新專案產生文件；確認前新專案的
   constitution 與 `specs/` 都不會改變。
   比對後修改過 spec 時，會依最後版本重新檢查品質，只更新 `checklists/requirements.md` 的勾選標記；
   仍不通過的只回報，不會為此再改 spec。
5. 結束時列出每份 spec 的位置、順序與要交給 plan 的內容，以及 constitution 同步報告的重點。
   品質檢查不通過的項目也會列出，`/sdd-drive` 會因它們在實作該份 spec 前停止；沒有可讀取的品質檢查檔案時會說明。
   有產生 spec 時，最後列出兩種下一步（見[下一節](#下一步)）。

## 下一步

由你決定，skill 不會自行開始任何一種，也不啟動或聯絡 bot；沒有產生 spec 時不列出。

1. 自己輸入 `/sdd-drive`，它會自動使用各 spec 的 `plan-input.md`。
2. 交給 Orca 的「Project Supervisor」監督；需要 Orca 與該 bot，沒有時選 1。

## 治理條文與同步報告

- 建立或修訂 constitution 時，缺少的修訂程序、版本規則或遵循檢查會以建議值列在確認摘要，不會另外發問。
  確認摘要即為同意；你也可以先修改文字或拒絕，拒絕的不再提出。constitution 不修改時不列出。
- Spec Kit 在 constitution 開頭留下的同步報告（Sync Impact Report）只供審閱：會先完整呈現給你，再於 commit 前
  從檔案移除，其他內容不變。

## 技術內容

spec 不含技術內容。舊 spec 與舊 `plan-input.md` 中的技術內容會全部列出，再問一題：全部不沿用，還是逐項決定；
沒有技術內容時不問。

- 沿用的分成限制與非限制：整個專案的限制成為 constitution 的原則，其他寫進 `specs/<name>/plan-input.md`。
- 不沿用的只列在確認摘要，不寫進任何產生的文件。

`plan-input.md` 與 spec 一起 commit，可以直接修改（不得含密碼、金鑰、權杖等機密值）：

```markdown
<!-- 說明文字 -->
# Plan input

- [constraint] 只使用標準函式庫
- [not-a-constraint] 偏好單一執行檔
```

一行一項，以 `[constraint]` 或 `[not-a-constraint]` 開頭；縮排兩個以上空白的下一行接續該項。
可以有空白行、`#` 標題與 `<!-- -->` 註解；其他任何一行都是問題，會讓 `/sdd-drive` 停下來，
包括縮排的帶標籤項目，以及與註解寫在同一行的文字。
檔案已存在且內容不同時，sdd-rebuild 不覆蓋它，回報後停止。
`/sdd-drive` 會自動使用這個檔案；自己執行 `/speckit-plan` 時，要把它作為輸入。

## 機密與舊專案

- 依檔名判定為機密的檔案（例如 `.env`、私鑰）不會被開啟；其他可讀檔案即使含疑似機密，仍可讀，只是疑似機密的行會被遮蔽，只告訴你檔案與行號。
- 舊專案的 `.sdd-export/` 與 `.sdd-rebuild/lineage.json` 不再使用，只會提醒你，不會讀取或刪除。

## 進度與接續

進度存在新專案的 `.specify/sdd-rebuild/`（不入庫，完成後清除）。中斷後再次執行 `/sdd-rebuild` 會從上次的位置接續，
已產生的 spec 不會重複產生。進度是由舊版寫入時會請你確認後清除並重新開始；
因此這次更新前存下的進度無法接續，部署更新前先完成或放棄進行中的重建。

可以換另一家接續：Claude 與 agy 讀寫同一份進度，在另一家於同一個新專案執行 `/sdd-rebuild` 即可（該家也要有 `speckit-*` skill）。
