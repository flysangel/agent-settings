# sdd-watch

Project Supervisor 巡檢一個專案的步驟：查 `sdd-drive` 的狀態，在每份 spec 完成後 push、開 PR、等 CI 並合併，再開始下一份。
規則（介入、紅線、合併門檻、回報）以 `SOUL.md` 為準。

## 行為

| 狀態 | 處理 |
|---|---|
| 已處理過 | 回 `NO_REPLY` |
| 執行中或等待額度重置 | 不動專案；同一步驟超過 30 分鐘時查看是否卡住 |
| spec 完成且工作區乾淨 | push、開 PR，符合合併門檻後合併並更新 `main` |
| 已合併 | 取得授權的才開始下一份 |
| 因其他原因停止 | 依 `SOUL.md` 介入，同一卡點最多 2 次 |

專案路徑、開始下一份的授權與使用的 session 都記在 bot 為該專案建立的 item，不寫在這個 skill。

## 定期檢查

Orca automation 以下列指令作為 precheck，只在需要處理時喚醒 bot：

```text
uv run <skill 資料夾>/scripts/check.py <專案路徑>
```

- 結束碼 0 喚醒，1 不喚醒；對專案只讀取。
- 同一步驟超過 30 分鐘時喚醒一次。
- 狀態存在 skill 資料夾的 `state.json`，依專案分開記錄。這個檔案屬於 bot，不在 repo 內。

## 前置需求

- 專案使用 `sdd-drive`，且有 `uv`、`git` 與已登入的 `gh`。
- Orca 的 `orca` 指令。
