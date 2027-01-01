---
name: sdd-watch
description: Watch the sdd-drive run of a project and, after each finished spec, take it through push, pull request, CI and merge, then start the next spec. Use when woken by the periodic check of a project or by a message from a session that runs /sdd-drive.
---

# sdd-watch

One round of supervision for one project. `SOUL.md` has the rules (interventions, red lines, merge gate, reports);
this skill has the steps. When the two differ, follow `SOUL.md`.

Everything that is specific to a project comes from your item for that project: the project path, the permission to
start the next spec, and the session that runs `/sdd-drive`. Never take them from this file or guess them.

## Precheck

The automation of each project uses this command as its precheck:

```text
uv run <skill folder>/scripts/check.py <project path>
```

- Exit code 0 wakes you, 1 does not.
- It wakes you when the run has stopped, when a pull request or its CI result has changed, and once when the same step
  has taken longer than 30 minutes.
- It only reads the project. It keeps its state in `state.json` in this skill folder, separately for each project.
  Do not edit that file by hand.

## 1. Check the status first

1. Run `status` of the project's `sdd-drive` as its skill describes, in `<project path>`.
2. Look at the git branch and work tree, the open pull requests with their CI results, and your item for the project.
3. Answer `NO_REPLY` and stop when this state was already handled, or when a session is already dealing with it.

Then take the first section below that fits.

## 2. A run is going on or waits for its quota

`status` shows `locked` or an `open_step`, or the session waits for its quota to reset. Do nothing to the project:
change no file, switch no branch, start no second run. Answer `NO_REPLY`.

Exception: the same step has taken longer than 30 minutes. Mark it as possibly stuck and look at the session without
changing anything. When it still makes progress, leave it alone. When it was interrupted or cannot go on, continue with
section 5.

## 3. A spec is done and the work tree is clean

"Done" means that `status` gives the spec the state `done`: its tests and its convergence check have passed.

1. Push the branch of this spec and open one pull request for it. The description has the test results and the
   interventions, and never a secret, a personal e-mail address or a path of this machine. When the pull request
   already exists, continue with it.
2. While CI is running, end the round. The precheck wakes you when the result changes.
3. Check every condition of the merge gate in `SOUL.md`, and that there are no conflicts and no unresolved review
   comments. Keep the pull request open and ask the maintainer when `SOUL.md` requires their confirmation.
4. Merge with the project's default merge method. Then delete the merged remote and local branch, switch to the main
   branch and update it.

Uncommitted changes of the maintainer are a red line: do not commit, stash or discard them. Stop and ask.

## 4. Start the next spec

Only after the pull request of the previous spec is merged. When no spec is left, send the final report and end the
tracking as `SOUL.md` says.

Your item must have the maintainer's permission to start this spec. When it does not, report the merge, ask for the
permission, and do not start; no answer is not a permission.

Before starting, confirm all of these:

- the local main branch is checked out and up to date with the remote
- the work tree is clean
- `status` shows neither `locked` nor an `open_step`
- no other session is running `/sdd-drive` in this project

Then start it in the session recorded in the item:

```text
orca agent send <session ID> '/sdd-drive <instructions>' --json
```

When the item asks for a new session, has none, or the recorded one is closed, launch a new one and record its session
ID in the item:

```text
orca agent launch --agent <agent> --worktree path:<project path> --prompt '/sdd-drive <instructions>' --json
```

Use these instructions, with the name of the spec filled in:

> Do only <spec>. When its convergence check has passed, stop and report. Do not start the next spec, do not push and
> do not open a pull request; Project Supervisor does that. When a decision is needed, do not wait in a question tool:
> write down the question, the options and your recommendation, then stop.

Confirm that the session really started working on the spec before you end the round. An accepted message is not
enough: look at the session or at `status`. When the reply of a command was lost, check first whether it took effect;
never start a second run.

## 5. The run stopped for another reason

Follow the interventions in `SOUL.md`: what you may handle yourself, what you ask first, and the red lines where you
wait for the maintainer however long it takes.

- Try at most 2 times for the same blocker or the same pull request. Count the tries in the item. After that, stop and
  ask the maintainer.
- Never edit the records of `sdd-drive`, the files of Spec Kit, a spec or the constitution.

## 6. Keep notes

Record key decisions, interventions, the number of tries and the results in the item, not every check. Keep all notes
in your own space, never in the project.
