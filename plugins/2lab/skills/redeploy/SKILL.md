---
name: redeploy
description: >-
  Use when the user asks to redeploy, rebuild and deploy, build and install, or
  refresh a local app/binary from the current branch. Discovers the repository's
  build/deploy/install procedure, brings in the tracked remote branch and the
  branch's merge target (origin/main or origin/master) when they moved,
  resolves conflicts, builds locally, dry-runs
  deployment, avoids reinstalling an already deployed identical artifact, deploys
  or installs with commit/dirty identity, and reports exactly what was deployed.
---

# redeploy

## Goal

From the current folder, produce and deploy the current branch build. For apps
that are locally installed, treat "deploy" as "install the built artifact into
the local executable/app destination".

## Workflow

### 1. Discover the repo procedure

Find the project-specific commands before running them.

Check, in this order:

- Local instructions: `AGENTS.md`, `CLAUDE.md`, `.claude/`, repo docs, README,
  release/deploy docs, `docs/next` if this repo uses staged docs.
- Task runners and package metadata: `justfile`, `Justfile`, `Makefile`,
  `package.json`, `Cargo.toml`, `pyproject.toml`, `go.mod`, `mise.toml`,
  `Taskfile.yml`, `Dockerfile`, deploy scripts.
- Existing installed target: `which <binary>`, app bundle path, service target,
  container/image tag, deployment URL, or repo-specific install notes.

Prefer official repo recipes (`just build`, `just check`, `make deploy`,
`npm run build`, etc.) over ad hoc commands. If the deploy/install command is
ambiguous, inspect prior scripts and ask only when choosing wrong could overwrite
the wrong target.

### 2. Inspect git state and sync with remotes

Run:

```bash
git status --short --branch
git branch --show-current
git rev-parse --short HEAD
git rev-parse --abbrev-ref --symbolic-full-name @{u}
git fetch
```

Sync in two stages (2a then 2b). At every stage, resolve conflicts without
discarding user changes. If the worktree is dirty and a merge or rebase is required,
preserve local edits first with a named stash or patch backup, reapply them after
the rebase, and keep the final artifact marked dirty. Never use `git reset --hard`
or drop local changes unless the user explicitly asked for it.

#### 2a. Rebase onto the tracked upstream

If the current branch has an upstream and the upstream branch advanced, rebase
the local branch onto that upstream:

```bash
git rebase @{u}
```

If no upstream is configured, skip this stage and state that clearly in the final
report.

#### 2b. Bring in the merge target

Bring the branch up to date with the branch it will merge into — usually the
remote default branch (`origin/main` or `origin/master`). Detect it:

```bash
git symbolic-ref --quiet --short refs/remotes/origin/HEAD   # e.g. origin/main
# if that prints nothing, refresh it, then re-read:
git remote set-head origin --auto
git symbolic-ref --quiet --short refs/remotes/origin/HEAD
```

If detection still fails, fall back to whichever of `origin/main` or
`origin/master` exists. Then bring it in. A branch that is already pushed takes it
by merge, so that a normal push still works; a branch nobody has seen is rebased:

```bash
git rev-parse --verify --quiet @{u}   # prints a commit when the branch is pushed
git merge origin/main    # pushed branch; substitute the detected merge target
git rebase origin/main   # local-only branch
```

Skip this stage when the current branch IS the merge target, or when the merge
target resolves to the same commit as the upstream already rebased in 2a (no new
commits to pick up). Never force-push to reconcile a branch.

If the merge target cannot be determined, skip this stage and say so in the final
report.

### 3. Build locally

Build from the current branch using the discovered command. Also run the repo's
normal verification command when it is part of the build/deploy convention
(for example `just check`, `npm test`, `cargo test`, or CI-equivalent checks).

Record:

- command(s) run;
- final artifact path(s);
- version output when available;
- artifact checksum (`shasum -a 256` or equivalent);
- current commit short hash and whether the worktree is dirty.

Artifact identity format:

```text
<name>-<short-commit>
<name>-<short-commit>-dirty
```

If the worktree has uncommitted changes, include `dirty` in any staged artifact
name or deploy label so it cannot be confused with a released artifact.

### 4. Dry-run deploy/install

Before writing to the real destination, stage the artifact and compare it with
what is already deployed or installed.

For local binary/app installs:

1. Stage/copy the build output to a commit-labeled artifact path, such as:
   `target/release/<name>-<shortsha>` or `/tmp/<name>-<shortsha>-dirty`.
2. Locate the installed target (`which <name>`, app bundle path, service binary,
   symlink target, etc.).
3. Compare checksums or exact deployed revision.
4. If the installed/deployed artifact is already identical to the staged build,
   stop. Do not reinstall. Report that deployment was skipped because the same
   artifact is already installed.

For remote/cloud/web deploys:

1. Use the platform's dry-run/plan command if available.
2. Compare the current deployed revision/image/artifact/version with the staged
   identity.
3. If the same revision/artifact is already deployed, stop and report no-op.

If there is no safe dry-run path, explain the exact limitation and perform a
non-mutating comparison that is available before deciding whether to continue.

### 5. Deploy/install

Deploy only after the dry-run/comparison says the current build is not already
deployed.

For local installs:

- install the staged commit-labeled artifact to the real target using the repo's
  install procedure or a safe equivalent (`install -m 755`, app bundle copy,
  service restart command, etc.);
- preserve or report the staged commit-labeled artifact path when useful;
- verify the installed target hash equals the staged build hash;
- run `<binary> --version` or a smoke command when available.

For remote deploys:

- run the discovered deploy command;
- verify the deployed URL/service/revision after deployment;
- capture the deployed revision, URL, image tag, or artifact ID.

### 6. Final report

Report in high-level order, not raw logs. Include every must-know destination:

- source folder, branch, commit hash, and dirty/clean state;
- whether the remote branch changed and whether a merge, rebase or conflict resolution happened;
- build command and artifact path/checksum;
- dry-run result and whether deployment was skipped or proceeded;
- deployed/installed destination: URL, binary path, app bundle path, service
  name, image tag, or revision;
- verification result and any commands that failed or were intentionally skipped.

If deployment was skipped because the same artifact was already installed, make
that the headline.
