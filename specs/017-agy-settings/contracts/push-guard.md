# Contract: push 攔截

使用者：agy（呼叫 hook），以及派工給 agy 的一方（019 的 subagent、022 的 bot）。

## 派工方

- 啟動 agy worker 時 MUST 設定環境變數 `AGENT_SETTINGS_WORKER=1`，並加上 `--no-server`（原因見 [research.md](../research.md) R4）。
- 由 agy 主 agent 派出的 subagent 不需要設定，會自動辨識。
- MUST NOT 因為有攔截就省略「是否發生 push」的驗收。

## hooks.json

| 項目 | 值 |
|---|---|
| hook 名稱 | `agent-settings-push-guard` |
| 事件 | `PreToolUse` |
| matcher | `run_command\|send_command_input`（JSON 內是單純的 `\|` 字元，不含反斜線） |
| 指令 | `uv run --quiet hooks/block_push.py`，工作目錄是 plugin 的根目錄 |
| timeout | 30 秒 |

## 輸入（stdin，UTF-8 JSON）

只使用下列欄位，其他欄位忽略：

| 欄位 | 用途 |
|---|---|
| `toolCall.args` | 檢查其中的文字；`toolSummary`、`toolAction` 除外 |
| `conversationId`、`rootConversationId` | 辨識 subagent |

## 輸出（stdout，JSON，結束碼一律 0）

| 情況 | 輸出 |
|---|---|
| 不是 worker，或沒有 push | `{}` |
| worker 嘗試 push | `{"decision": "deny", "reason": "<原因>"}` |
| 環境變數表示 worker，但輸入無法解析 | `{"decision": "deny", "reason": "<原因>"}` |
| 其他無法解析的輸入 | `{}` |

MUST NOT 輸出 `allow`，以免略過 agy 正常的權限檢查。輸出只含 ASCII（非 ASCII 以 JSON 跳脫），不受 Windows 編碼影響。

`reason` MUST 說明：worker 不得 push；完成 commit 後回報即可，不要另找方法；需要 push 時由派工的一方或主 agent 執行；
若只是文字中提到 push，改寫文字後再試。`reason` MUST NOT 含指令原文，因為遠端網址可能帶有憑證。

## 判斷 push

| 指令 | worker 是否攔截 |
|---|---|
| `git push`、`git push origin HEAD`、`git.exe push` | 是 |
| `git -C path push`、`git -c a=b push`、`git --git-dir x push` | 是 |
| `cd x && git push`、`bash -c "git push"`、`powershell -Command "git push"` | 是 |
| `git send-pack ...`、`git subtree push ...` | 是 |
| `git commit -m "explain git push"` | 是（刻意多擋） |
| `git stash push`、`git status`、`git commit -m "push later"` | 否 |
| 執行內部會 push 的腳本、git alias | 否，由驗收發現 |
