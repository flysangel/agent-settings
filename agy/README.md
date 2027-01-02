# agy

這個目錄存放 agy（Antigravity）的設定：一個名為 `agent-settings` 的 plugin，提供共用偏好、push 攔截與五個 SDD skill。

`agy/plugins/` 會部署到 `~/.gemini/config/plugins/`；SDD skill 的來源是 `claude/skills/`，部署到同一個 plugin 的 `skills/`；本 README 不部署。

## 部署的檔案

位置相對於 `~/.gemini/config/plugins/agent-settings/`。

| 檔案 | 來源 | 內容 |
|---|---|---|
| `plugin.json` | `agy/plugins/agent-settings/plugin.json` | 名稱、版本與說明 |
| `hooks.json` | `agy/plugins/agent-settings/hooks.json` | push 攔截的 `PreToolUse` hook |
| `hooks/block_push.py` | `agy/plugins/agent-settings/hooks/block_push.py` | 判斷是否攔截 |
| `rules/AGENTS.md` | `claude/CLAUDE.md` | 與 Claude 共用的偏好，內容相同 |
| `skills/<skill>/SKILL.md` | `claude/skills/<skill>/SKILL.md` | 五個 SDD skill（`sdd-init`、`sdd-update`、`sdd-grill`、`sdd-rebuild`、`sdd-drive`），經下列改寫 |
| `skills/<skill>/` 的其他檔案 | `claude/skills/<skill>/` 的同一位置 | 腳本與說明，內容相同 |

部署時 `SKILL.md` 只有兩項改寫：

1. 刪除 frontmatter 的 `disable-model-invocation: true` 這一行，否則 agy 會隱藏該 skill。
2. 把 `${CLAUDE_SKILL_DIR}` 換成該 skill 安裝資料夾的絕對路徑，因為 agy 不會展開它。

不要直接修改安裝後的檔案；要改就改本 repo 的來源，再重新部署。

共用偏好只改 `claude/CLAUDE.md`。不要在本目錄新增 `rules/AGENTS.md`，否則同一個目標有兩個來源；這由 `tests/unit/test_repo_layout.py` 檢查，部署時不會檢查。

安裝與更新只在 `PATH` 上有 `agy` 時部署這部分；安裝紀錄是 `~/.gemini/config/.agent-settings/manifest.json`。更新會覆蓋安裝後被改過的檔案並列出它們，不留備份；舊版留下的 `backups/` 與 `discarded/` 不會被更動。

## 誰算 worker

符合任一條件就是 worker：

- 環境變數 `AGENT_SETTINGS_WORKER` 的值剛好是 `1`。
- 呼叫來自 subagent，也就是 `conversationId` 與 `rootConversationId` 不同。

你自己直接使用 agy 的主 agent 不會被攔截。你要求 push 而主 agent 交給 subagent 時會被拒絕，應改由主 agent 執行。

## 攔截的規則

只檢查 `run_command` 與 `send_command_input` 的參數文字（`toolSummary`、`toolAction` 除外）。

| worker 的指令 | 是否攔截 |
|---|---|
| `git push`、`git.exe push`、`git -C path push` | 是 |
| `cd x && git push`、`bash -c "git push"`、`powershell -Command "git push"` | 是 |
| `git send-pack`、`git subtree push` | 是 |
| `git commit -m "explain git push"` | 是（刻意多擋，改寫文字即可） |
| `git stash push`、`git status`、`git commit -m "push later"` | 否 |
| 內部會 push 的腳本、git alias | 否 |

拒絕時會告訴 agent 原因：worker 不得 push，完成 commit 後回報即可。不攔截時不會代為允許，仍由 agy 的權限檢查決定。

## 限制

攔截只是第一層防線：

- hook 執行失敗或逾時（30 秒）、`PATH` 上沒有 `uv`、plugin 被停用時，agy 會放行。
- 看不到腳本內部、git alias 或以變數組成的指令所做的 push。

因此派工的一方仍必須驗收是否發生 push，不能因為有攔截就省略。

## 派工方要做的事

啟動 agy worker 時：

1. 設定環境變數 `AGENT_SETTINGS_WORKER=1`。
2. 加上 `--no-server`。否則 hook 可能拿到共用 server 的環境變數，而不是這次派工設定的值。

agy 主 agent 派出的 subagent 會自動辨識，不需要設定。
