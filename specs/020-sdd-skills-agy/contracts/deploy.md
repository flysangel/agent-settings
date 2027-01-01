# Contract: 部署 SDD skill 到 agy

延伸 [017 的部署契約](../../017-agy-settings/contracts/cli.md)。指令、參數、結束碼、衝突、備份、移除與輸出格式不變。

## 來源與目標

| 來源 | 目標（相對於 `~/.gemini/config/`） |
|---|---|
| `claude/skills/<skill>/SKILL.md` | `plugins/agent-settings/skills/<skill>/SKILL.md`，經改寫 |
| `claude/skills/<skill>/` 的其他檔案 | `plugins/agent-settings/skills/<skill>/` 的同一位置，逐位元組相同 |

只在 `PATH` 上有 `agy` 時部署。Claude 部分的結果與本功能之前的規則相同，不改寫。

## `SKILL.md` 的改寫

1. 刪除第一個 frontmatter 區塊中內容剛好是 `disable-model-invocation: true` 的那一行。沒有這一行時不變。
2. 全文的 `${CLAUDE_SKILL_DIR}` 換成 `<家目錄>/.gemini/config/plugins/agent-settings/skills/<skill>` 的絕對路徑，以 `/` 分隔，結尾沒有 `/`。

其他內容（包括換行）不變。

## 停止的情況

以下以結束碼 1 停止，Claude 與 agy 兩部分都不寫入：

- `SKILL.md` 不是 UTF-8，或沒有以 `---` 開始並結束的 frontmatter。
- 改寫後仍含 `${CLAUDE_`。
- 需要改寫的安裝路徑含 `"`、`$` 或反引號。
- `agy/plugins/` 已有相同目標的檔案。
