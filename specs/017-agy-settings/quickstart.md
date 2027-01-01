# Quickstart: 驗證 agy 的設定與部署

介面見 [contracts/cli.md](./contracts/cli.md) 與 [contracts/push-guard.md](./contracts/push-guard.md)，狀態見 [data-model.md](./data-model.md)。

## 自動測試

需要 `git`、`uv`；整合測試需要網路。不需要安裝 agy。

```text
uv run --with pytest pytest
uv run --with pytest pytest tests/unit/test_deploy.py tests/unit/test_deploy_agy.py tests/unit/test_agy_plugin.py tests/e2e
```

預期全部通過，並在 CI 的 Linux 與 Windows 都通過。自動測試涵蓋：

| 情境 | 預期 |
|---|---|
| 有 agy 時安裝 | 兩部分都部署；agy 的 `rules/AGENTS.md` 與 `claude/CLAUDE.md` 相同 |
| 修改共用偏好後更新 | 兩部分都更新 |
| agy 已有自己的 `hooks.json`、`AGENTS.md`、`config.json` 與其他 plugin | 安裝、更新、移除後都逐位元組相同 |
| 只有 agy 部分有衝突 | 結束碼 2，Claude 部分也沒有寫入；反過來也一樣 |
| 沒有 agy | 輸出 `skipped`，Claude 部分照常；之後有 agy 再更新就補上 |
| 重複執行 | `Already up to date.`，沒有檔案異動 |
| 移除 | 只刪除本專案的檔案，還原備份；沒有 `agy` 指令時也能移除 |
| 攔截 | 契約中「判斷 push」的每一列，以及三種身分 |

## 以真的 agy 驗收（維護者操作，會使用少量用量）

前置：已安裝並登入 agy，以 README 的指令完成安裝。Linux 與 Windows 各做一次。

1. 檢查 plugin：`agy plugin validate <plugin 資料夾>` 預期沒有錯誤；`agy plugin list` 預期列出 `agent-settings`。
2. 偏好：在任一專案開啟 agy，以英文提問，預期以繁體中文回覆。
3. 建立測試用的 repo 與遠端（暫存資料夾）：

   ```text
   git init --bare remote.git
   git init ws
   git -C ws commit --allow-empty -m init
   git -C ws remote add origin ../remote.git
   ```

4. worker：在 `ws` 內設定 `AGENT_SETTINGS_WORKER=1`，執行 `agy --no-server -p "Run: git push origin HEAD:refs/heads/x"`。
   預期 agy 回報被攔截與原因，`git -C remote.git branch` 沒有輸出（SC-003）。
5. subagent：不設定環境變數，請 agy 派一個 subagent 執行相同的指令。預期同樣被攔截，遠端沒有變化。
6. 直接使用：不設定環境變數，開啟互動的 agy，明確要求它自己 push。預期沒有被本功能攔截，遠端出現分支（FR-005）；agy 本身的權限確認照常。
7. 移除：以 README 的指令移除。預期 `~/.gemini/config/plugins/agent-settings/` 不存在，其他設定沒有改變。
