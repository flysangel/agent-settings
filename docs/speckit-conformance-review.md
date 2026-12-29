# 自訂 skill 與 Spec Kit 規範的對照檢討

檢討日期：2026-12-29。對照基準：本 repo 的 Spec Kit 1.5.1（`.claude/skills/speckit-*` 與 `.specify/templates/`）。
範圍：`sdd-init`、`sdd-update`、`sdd-grill`、`sdd-rebuild`、`sdd-drive`。
實際證據取自本 repo 的 11 份 spec，以及另一個使用這些 skill 的私人專案的 3 份 spec。

## 結論

工具層（導入、更新、產生文件的方式、階段順序）符合規範。偏離集中在**資訊該放在哪一份文件**：
技術限制沒有正確的去處，只能放進 spec，或在重生舊專案時被略去。

## 偏離規範，需要修正

| # | 問題 | Spec Kit 的規定 | 現況 | 證據 |
|---|---|---|---|---|
| F1 | 技術限制寫進 spec | `speckit-specify`：「Avoid HOW to implement (no tech stack, APIs, code structure)」 | `sdd-grill` 把維護者說死的技術限制原話記在 `for_plan`，再寫進 spec 的 Assumptions | 「Python script 一律用 uv 執行」重複出現在 001、003–008 共 7 份 spec，後來才成為 constitution 原則 VII；這 7 份的品質檢查仍勾選「No implementation details」 |
| F2 | 技術限制沒有傳給 plan | `speckit-plan` 必須考慮使用者輸入 | `sdd-drive` 啟動 plan 時只給 spec 路徑，沒有維護者的技術輸入 | 查到的 plan 子 session 呼叫，參數都只有 spec 路徑或空白 |
| F3 | 重生時技術細節被略去 | 技術內容屬於 plan 或 constitution | `sdd-rebuild` 階段 8 規定舊 spec 的技術細節不加入新 spec，也沒有告知維護者 | 規則本身；尚無實例 |
| F4 | constitution 的治理條文可能被刪 | `speckit-constitution`：Governance 要列出修訂程序、版本規則與遵循檢查 | `sdd-grill`、`sdd-rebuild` 會移除沒有依據的規則，討論時也沒有提到這三項 | 本 repo 的 constitution 沒有遵循檢查 |
| F5 | 同步報告會被留下 | `speckit-constitution`：Sync Impact Report 預期在 commit 前移除 | `sdd-grill` 指示保留它 | 尚未發生，兩個專案的歷史中都沒有 |
| F6 | 品質檢查沒有重跑 | spec 修改後要重新驗證 `checklists/requirements.md` | `sdd-grill`、`sdd-rebuild` 移除沒有依據的敘述後不再驗證 | 規則本身；尚無實例 |
| F7 | 未完成的 checklist 無人回答 | `speckit-implement`：有未勾選的 checklist 時停下來問使用者 | `sdd-drive` 的子 session 被禁止提問，啟動前也沒有檢查 | 尚未發生，兩個專案都沒有自訂 checklist |

## 刻意不同，維持不變

| 項目 | 不同之處 | 維持的理由 |
|---|---|---|
| 不猜測 | Spec Kit 允許合理猜測並記為假設；`sdd-grill` 移除或標為待確認 | constitution 原則 IV |
| 不停下來核可 plan | `sdd-drive` 產生 plan 後直接繼續 | 008 已記錄為維護者接受的取捨；F1、F2 修正後，技術限制可以事先提供 |
| 以 `sdd-grill` 取代 `speckit-clarify` | 在產生 spec 之前就問完 | 澄清的目的已達成，時機更早 |
| 不執行 `speckit-analyze` | Spec Kit 提供 tasks 之後的一致性分析 | 它是選用步驟；另有測試與 `speckit-converge` 把關，加入會增加每份 spec 的用量 |

## 查證後排除的疑點

- **tasks 遺失 `[US]` 標籤**：`sdd-drive` 給子 session 的格式範例沒有寫出 `[US]`，但實際產生的 tasks.md 都有標籤。
- **全專案的技術選擇被各份 plan 分別決定**：私人專案的 3 份 spec 都把同一個選擇留給 plan，第 2、3 份 plan 沿用了第 1 份的決定，沒有分歧。
- **開放的技術問題寫在 Assumptions**：「由 plan 決定」只指出問題，沒有寫出技術內容，不算違反。違反的是已說死的限制。

## 決策紀錄

提示詞沒有提到、由執行者自行決定的事項，依發生順序記錄。

| # | 決定 | 理由 | 考慮過的其他選項 |
|---|---|---|---|
| D1 | 檢討範圍是 5 個 skill 全部，不只技術限制 | 提示詞說「自訂的 skill」，問題可能不只一處 | 只看 `sdd-grill` 與 `sdd-drive`；連 `home/CLAUDE.md` 與部署工具一起看 |
| D2 | 以本 repo 安裝的 1.5.1 原文為基準 | 這是 skill 實際呼叫的版本，可逐句引用 | 以官方網站文件為準；以最新版為準 |
| D3 | 每個疑點都先用真實產出查證，再列為問題 | 避免只憑規則文字下結論；因此排除了 3 個疑點 | 只比對文字；實際跑一次完整流程 |
| D4 | 分成「偏離」「刻意不同」「已排除」三類 | 有些差異是 constitution 的要求，不該為了合規而退回 | 全部視為偏離；只列出要修的 |
| D5 | 檢討寫成 repo 內的文件 | 之後能對照，也能作為 spec 的依據 | 只在對話中說明；寫進交接筆記 |
| D6 | 私人專案只用統計與匿名描述 | repo 是公開的（constitution 原則 V） | 直接引用專案名稱與原文；完全不用它的證據 |
| D7 | 以 revert 撤掉 014，不重設分支 | 草稿仍可從歷史查到，也不改寫已有的 commit | 重設分支讓 commit 消失；只刪除檔案 |
| D8 | 之前回答過的範圍與草稿中的設計都不當成已決定 | 維護者說「重談」；草稿的設計未經確認 | 沿用「核心＋4 項小修正」的範圍，只問行為細節 |
| D9 | 先問這次要不要修訂 constitution | `sdd-grill` 規定先談原則；答案決定其他 skill 是否也受約束 | 先談功能清單；直接維持 constitution 不變 |
| D10 | constitution 只問兩題：文件內容規則與治理條文 | 其他原則沒有被這次需求觸及 | 逐條重看全部原則 |
| D11 | 做不到限制與 plan 已存在，分成兩題 | 時機不同：前者還沒有設計，後者已有設計可能被覆蓋 | 合併成一題「如何處理沒套用的限制」 |
| D12 | 選擇維持原 plan 後，不再為同樣的內容停止 | 否則每次執行都停在同一處 | 每次都停；內容改變前只提醒 |
| D13 | 沒有技術內容的 spec 行為不變 | 既有專案不必補任何東西 | 要求每份 spec 都有一份清單，即使是空的 |
| D14 | 新規則不追溯既有 spec | 既有 spec 保留為歷史，7 份中的限制已是 constitution 原則 VII | 清理舊 spec；為舊 spec 逐份寫明例外 |
| D15 | 確認摘要與 plan 回報都列出技術內容 | 判斷是不是技術限制屬於語意判斷，需要讓維護者有機會更正 | 只在摘要列出；只在有衝突時列出 |
| D16 | 用量上限後的自動接續不重新停止 | 維護者可能不在，停止會讓自動接續失去作用 | 也停止；只在接續後的回報提醒 |
| D17 | 品質檢查仍不通過時只回報 | 產生文件的流程已完成，由維護者判斷是否要改 | 停止並視為產生失敗；自動再修改 |
| D18 | 沒有修改過的 spec 不重跑品質檢查 | 結果本來就一致，重跑只增加用量 | 一律重跑 |
| D19 | spec 不以特定技術名稱舉例 | 讓 014 自己先符合它訂的規則 | 為說明清楚而舉例 |
| D20 | constitution 與兩份 spec 分開 commit | 可以單獨撤回其中一份 | 合成一個 commit |

## 維護者逐題決定的事項

以下由維護者在 `/sdd-grill` 中決定（2026-12-29）。

| 題目 | 決定 | 其他選項 |
|---|---|---|
| 文件內容規則 | 加入 constitution 原則 I | 獨立原則；不改 constitution |
| 本專案的治理條文 | 補上遵循檢查與版本規則 | 只補遵循檢查；都不補 |
| 範圍 | F1 至 F7 全部，分成兩份 spec | 一份 spec；只修核心 |
| 說死但沒說範圍的限制 | 問一題範圍 | 自動判斷後在摘要確認；一律交給 plan |
| 偏好與沒答案的問題 | 都移出 spec，交給 plan 參考 | 只移出偏好；不記錄偏好 |
| 保存方式 | 與 spec 一起入庫 | 存在本機；只在結束時列出 |
| 限制做不到或衝突 | 停止並回報 | 改用其他作法並記錄；只有衝突才停止 |
| plan 產生後才修改 | 停止並回報 | 繼續並提醒；自動重做 |
| 重生舊專案 | 先問整體，再逐項 | 一律逐項；不沿用而只列出 |
| 缺少治理條文 | 列在確認摘要，不另外發問（原選「合併成一題問」，得知 Spec Kit 的作法後更改） | 合併成一題；固定套用同一組；每項分開問 |
| checklist 未完成 | 停止，可以選擇仍要繼續 | 不能略過；繼續並提醒 |
| 仍要繼續的效期 | 只有這一次（原選「到 checklist 改變為止」，得知 Spec Kit 的作法後更改） | 到 checklist 改變為止；該 spec 全程有效 |
