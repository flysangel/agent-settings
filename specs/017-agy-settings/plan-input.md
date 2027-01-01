<!-- Created by sdd-grill or sdd-rebuild; you may edit it. One item per line: "- [constraint] ..." must be followed by
the plan, "- [not-a-constraint] ..." is only for its reference. Never write secret values here. -->

# Plan input

- [constraint] 目錄依對象分成 claude/（原 home/）、agy/、orca/
- [not-a-constraint] agy 的設定包成一個獨立 plugin，放在 ~/.gemini/config/plugins/ 下，不改既有的全域 hooks.json
- [not-a-constraint] 以 agy 的 PreToolUse hook 攔截 push；hook 出錯時可能放行，不能當成唯一防線
