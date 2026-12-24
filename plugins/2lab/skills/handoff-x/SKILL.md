---
name: handoff-x
description: >
  Handoff + respawn: write a handoff doc, then spawn a fresh claude in a new
  herdr pane that reads it and continues the work — triggers on "/handoff-x",
  "핸드오프 하고 새 pane에서 계속", "handoff and respawn", "새 판에 핸드오프",
  "새 pane에서 이어가", "handoff to a new pane".
argument-hint: "Focus for the next session (optionally: close / 닫아 to close this pane after)"
---

# handoff-x — handoff, then respawn in a fresh pane

Compact this conversation into a handoff doc, then start a **fresh** claude (new pane if inside herdr) seeded to read the doc and continue. Commands below were live-verified against herdr 0.6.10 (2026-06-12).

## Steps

### 1. Write the handoff doc
**REQUIRED SUB-SKILL:** invoke `handoff` via the Skill tool, passing this skill's args through as the next-session focus. It writes the doc to the OS temp dir — capture the absolute path (`<DOC>`). Do not shortcut or inline-summarize instead; the doc is the successor's entire context.

### 2. Branch on environment
`HERDR_ENV=1` → herdr path (section 3). Otherwise → fallback (section 4). (`HERDR_PANE_ID` is NOT required — and not trusted; see 3.1.)

### 3. herdr path
1. **Resolve self by tty-marker — do NOT trust `$HERDR_PANE_ID` alone.** Live-proven 2026-06-12: after a herdr restart / pane renumbering, `$HERDR_PANE_ID` can resolve to a **different live pane** (wrong tab or wrong workspace) with no error, and a `cwd` sanity check does not catch it. Also verified in source (`src/app/api/panes.rs`): `pane split` **with no pane id silently targets the focused pane of the user's active workspace** — an unquoted empty `$HERDR_PANE_ID` triggers exactly that (the wrong-workspace bug). The only reliable self-id: write a unique marker to your own tty and find the pane that displays it.
   ```bash
   # find own tty: walk up to the claude ancestor process
   pid=$$; TTY=""
   while [ -n "$pid" ] && [ "$pid" != "1" ]; do
     case "$(ps -o command= -p "$pid")" in claude*) TTY=$(ps -o tty= -p "$pid" | tr -d ' '); break;; esac
     pid=$(ps -o ppid= -p "$pid" | tr -d ' ')
   done
   [ -n "$TTY" ] || { echo "FATAL: cannot find own tty"; exit 1; }
   MARK="HANDOFFX-$$-$(date +%s)"
   printf '\n%s\n' "$MARK" > "/dev/$TTY"
   sleep 1
   # fast path: does the pane $HERDR_PANE_ID claims show the marker?
   SELF=""
   if [ -n "$HERDR_PANE_ID" ] && herdr pane read "$HERDR_PANE_ID" --source visible --lines 50 2>/dev/null | grep -q "$MARK"; then
     SELF=$(herdr pane get "$HERDR_PANE_ID" | python3 -c "import json,sys; print(json.load(sys.stdin)['result']['pane']['pane_id'])")
   else
     # scan all panes for the marker
     for p in $(herdr pane list | python3 -c "import json,sys; [print(p['pane_id']) for p in json.load(sys.stdin)['result']['panes']]"); do
       herdr pane read "$p" --source visible --lines 50 2>/dev/null | grep -q "$MARK" && { SELF="$p"; break; }
     done
   fi
   [ -n "$SELF" ] || { echo "FATAL: could not locate own pane"; exit 1; }
   herdr pane get "$SELF"
   ```
   If self cannot be located, **STOP and use the non-herdr fallback (section 4)** — never guess, never use the `focused: true` pane from `herdr pane list` as self (the user may be focused on another workspace). Record from `.result.pane`: canonical `pane_id` (`<SELF>`), `workspace_id` (`<WS>`), `tab_id` (`<TAB>`). (The marker briefly scribbles one line on your TUI — harmless, it redraws.)
2. **Split below self using the CANONICAL id** (new pane opens at the bottom of the current one), same cwd:
   ```bash
   herdr pane split "<SELF>" --direction down --cwd "$PWD" --focus
   ```
   (`herdr pane split … --direction` accepts only `right|down` — verified via `herdr pane split --help`.)
   New pane id: `.result.pane.pane_id` (e.g. `w652aee8cd94e31-22`). (Split does NOT focus by default — verified `focused:false` without the flag.)
3. **Verify placement (MANDATORY — 검증은 실행 산출물):**
   ```bash
   herdr pane get <NEW_ID>
   ```
   Assert `.result.pane.workspace_id == <WS>` **and** `.result.pane.tab_id == <TAB>`. If either mismatches: `herdr pane close <NEW_ID>`, re-run step 1 (fresh `pane get`) and retry the split **once** with the freshly resolved canonical id. Still wrong → close the stray pane, report the failure, and fall back to section 4. Never leave a misplaced pane alive.
4. **Launch the successor** in it. Outer double quotes wrap the `pane run` arg, single quotes wrap the prompt; temp paths have no spaces:
   ```bash
   herdr pane run <NEW_ID> "claude '이 문서를 읽고 (<DOC>) 문서의 지시대로 작업을 이어가라'"
   ```
5. **Confirm pickup** (optional):
   ```bash
   herdr agent wait <NEW_ID> --until working --timeout 60000
   ```
   or `herdr pane read <NEW_ID> --source visible --lines 10` — use `visible`, not `recent` (verified: `recent` can return empty right after a run).
6. **Report**: new pane id + `<DOC>` path + "이 pane은 이제 닫아도 됩니다 (`ctrl+b x`)". Do NOT auto-close. Only if the user's args contain "close"/"닫": `herdr pane close "<SELF>"` (subcommand verified to exist) — as the literal last action, since it kills this session.

### 4. Non-herdr fallback
Print `<DOC>` + a ready-to-paste command:
```bash
claude "이 문서를 읽고 (<DOC>) 문서의 지시대로 작업을 이어가라"
```
If `$TMUX` is set, also offer:
```bash
tmux new-window -c "$PWD" 'claude "이 문서를 읽고 (<DOC>) 문서의 지시대로 작업을 이어가라"'
```

## Discipline

- **Pane ids are NOT durable** — re-resolve self fresh every invocation (tty-marker, step 3.1; split result JSON for the child). Never reuse an id from earlier in the conversation. `$HERDR_PANE_ID` is a *hint*, not an identity: after a herdr restart/renumber it can point at a different live pane (proven 2026-06-12 — `p_4` resolved to another pane in another tab while the session ran in `-3`).
- **Workspace-verify every spawned pane.** A split that lost its target id lands next to the *user's focused pane* — possibly another workspace — with no error (root-caused 2026-06-12). The split is not done until `herdr pane get <NEW_ID>` shows the new pane's `workspace_id` + `tab_id` equal to your own. Misplaced → close it; never hand off into a stray pane.
- **Never run `pane split` without an explicit canonical pane id.** No bare `--current`, no unquoted env vars, no relying on focus.
- **Never auto-close your own pane** unless the user explicitly asked. Suggest `ctrl+b x` instead.
- **The handoff doc — not conversation memory — is the only thing the successor gets.** Run the `handoff` skill fully; a thin doc strands the next agent.
- **This is NOT `/compact`.** 새 에이전트는 프레임을 상속하지 않는 fresh context — 그게 목적. 현재 세션의 가정·관성을 끊고 문서만으로 다시 시작한다.
- Do not launch extra test claudes; the spawned one is the deliverable.
