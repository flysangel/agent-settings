# Data Model: sdd-init 與 sdd-update 改為純規則

本功能不保存自己的資料（FR-008）。下列都是既有的狀態，只用來決定能否開始與怎麼回報。

## 讀取的狀態

| 狀態 | 來源 | 用途 |
|---|---|---|
| 工作區是否乾淨 | `git status --porcelain --untracked-files=all` | 有輸出就停止（FR-004） |
| 已安裝的家 | `.specify/integration.json` 的 `installed_integrations` | 決定 `upgrade` 或 `install` |
| 專案的 Spec Kit 版本 | `.specify/integration.json` 的 `version` | 與最新穩定版比較 |
| 維護者改過的檔案 | 官方 `integration status --json` 的 `manifests.*.modified_files`，在 LF 的暫存 clone 執行 | 回報（US2 情境 2） |
| 沒有進 git 的 Spec Kit 檔案 | 同上的 `missing_files`，而專案內存在 | 停止 |

## 專案的狀態與兩個指令

| 專案的狀態 | `/sdd-init` | `/sdd-update` |
|---|---|---|
| 不是 repository | 停止，請維護者先建立 | 同左 |
| 工作區不乾淨 | 停止 | 停止 |
| 沒有任何 Spec Kit 檔案 | 導入兩家 | 停止，請維護者執行 `/sdd-init` |
| 有 Spec Kit 檔案，但沒有 `integration.json` | 停止並列出，由維護者處理 | 停止並列出，由維護者處理 |
| 只有其中一家 | 停止，請維護者執行 `/sdd-update` | 更新並補上另一家；版本已是最新時也補上 |
| 兩家都有，版本較舊 | 同上 | 更新 |
| 兩家都有，已是最新穩定版 | 同上 | 回報版本，不變動 |
| 版本比最新穩定版新 | 同上 | 停止，不降版 |

## 寫入的檔案

| 檔案 | 產生者 |
|---|---|
| `.specify/` 內的 Spec Kit 檔案、`.claude/skills/speckit-*`、`.agents/skills/speckit-*` | 官方工具 |
| `.specify/.gitattributes`（需要時） | skill；開頭有註解標明，不是 Spec Kit 的檔案 |
| git index 中 `.specify/scripts/bash/*.sh` 的執行權限 | skill，以 `git add --chmod=+x` |
