# Quickstart: 驗證部署工具

介面見 [contracts/cli.md](./contracts/cli.md)，分類規則見 [data-model.md](./data-model.md)。

## 自動測試

需要 `git`、`uv` 與網路（既有的整合測試使用）。測試只使用暫時的家目錄，不接觸真正的 `~/.claude`、`~/.gemini`、`~/.orca`。

```text
uv run --with pytest --with pytest-xdist pytest -n auto
uv run --with pytest pytest tests/unit/test_deploy.py tests/unit/test_repo_layout.py tests/e2e
```

第一行是全部，第二行只跑部署相關。預期全部通過，CI 的 Linux 與 Windows 也都通過。

| 情境 | 預期 | 需求 |
|---|---|---|
| 三處都是新的 | 三處內容與 repo 相同（agy 的 `SKILL.md` 為改寫後的內容） | FR-001 |
| repo 修改、新增、移除檔案後再執行 | 三處跟著更新，移除的檔案被刪除 | FR-002、FR-003 |
| 沒有變動時再執行 | `Already up to date.`；所有檔案的內容與修改時間不變 | FR-004、SC-005 |
| 沒有 agy；沒有 Orca；有 Orca 沒有 bot | 各一行 `skipped`，其餘安裝，結束碼 0 | FR-005 |
| 多個已安裝的檔案被改過 | 全部覆蓋，各列一行，結束碼 0，沒有副本與差異 | FR-006 至 FR-008、SC-003、SC-004 |
| 被改過的檔案已不在 repo | 刪除並標示 | FR-003、FR-007 |
| bot 的修改已收回 repo | 不寫入、不列出 | US2 |
| 三處各自有別人的同名檔案，含內容相同的 | 該處不寫入，結束碼 2，另外兩處安裝；處理後再執行即安裝 | FR-009、FR-011 |
| 同一處同時有衝突與被改過的檔案 | 被改過的檔案不動，只列衝突 | Edge Cases |
| 資料夾與檔案互相佔用位置 | 列為衝突 | FR-009 |
| 兩個同名的 bot | bot 停止，其餘安裝，結束碼 2 | FR-011 |
| 傳入 `--replace` 或 `remove` | 結束碼 1，不寫入 | FR-010、FR-012 |
| 只有舊名稱的安裝 | 列為衝突，舊資料夾不變 | FR-013 |
| 舊版的清單與 `backups/`、`discarded/` | 可直接更新；兩個資料夾逐位元組不變 | FR-014 |
| 舊版中斷的清單；清單遺失或損壞 | 視為沒有清單，既有檔案列為衝突 | FR-009 |
| 在任一檔案寫入後中斷，再執行 | 完成安裝；別人的檔案不受影響 | 原則 III |

## 以真的環境驗收（維護者操作）

Linux 與 Windows 各做一次。這會覆蓋本工具安裝過的檔案，先把要保留的 bot 修改收回 repo。

1. 執行安裝指令。預期直接更新；被改過的檔案帶 `(modified since install)`。
   bot 若從未由本工具部署，會列出它自己的 `SOUL.md` 等衝突；移開後再執行。
2. 再執行一次。預期最後一行是 `Already up to date.`。
3. 在 `~/.claude/CLAUDE.md` 加一行再執行。預期該檔案還原為 repo 版本並列出一行。
