---
name: handoff
description: Compact the current conversation into a handoff document for another agent to pick up.
argument-hint: "What will the next session be used for?"
---

Write a handoff document summarising the current conversation so a fresh agent can continue the work.

## First — answer these three, out loud, BEFORE writing the doc

Every handoff MUST open by answering these honestly. Surface the answers to the user, and put them at the **top** of the handoff doc (heading: `## 자신 없는 곳 & 사각지대`). This is not a formality — it is the most load-bearing part of the handoff. A fresh agent trusts a doc that tells it where the bodies are buried far more than one that only lists what went right.

Answer **concretely** — name the `file:line`, the decision, the assumption, the unverified claim, the step you did not actually watch succeed. No performative "전부 정상" reassurance; the job here is to expose risk, not to soothe. If you are tempted to write "확실합니다", that is the signal to look for what would disconfirm it first (root `CLAUDE.md` §Engineering principle #1).

1. **네가 가장 자신 없는 부분이 뭐야? — 어떻게 하면 보완할 수 있을까?**
   - The part of this work you would bet *against*: an unverified assumption, a decision made under ambiguity, a claim you could not ground in primary state (command output / `file:line` / user quote), a step whose success you inferred rather than saw. For each, give the concrete remedy — the exact command to run, the file to read, the person to ask.

2. **지금 상황에서 나(유저)와 너(에이전트)가 놓치고 있는 가장 중요한 게 뭐야? — 내가 깨닫지 못하고 있는 게 뭐지?**
   - The blind spot, not the next todo. What is structurally missing, mis-framed, or about to break that *neither of us has named* — the thing that, if true, changes the plan or the priority. Say it even when it is uncomfortable, off-scope, or you are only 60% sure. Distinguish (a) what the user seems not to have realised, from (b) what you yourself only just noticed.

If either answer comes out thin or generic, that means you have not looked hard enough — dig again before writing the rest of the doc.

## Then write the doc

- Save to the OS temp directory — **NOT** the current workspace.
- Include a **"suggested skills"** section listing skills the next agent should invoke.
- Do not duplicate content already captured in other artifacts (PRDs, plans, ADRs, issues, commits, diffs). Reference them by path or URL instead.
- Redact any sensitive information (API keys, passwords, PII).
- If the user passed arguments, treat them as a description of what the next session will focus on and tailor the doc accordingly.
