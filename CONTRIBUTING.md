# Contributing

Two maintainers, each working with their own Claude sessions. The rules Claude follows are in
`CLAUDE.md` and `.claude/rules/`; they apply to people too.

## One-time setup (each maintainer)

```bash
git clone https://github.com/netsec-monkeys/panos-toolbox
cd panos-toolbox
git switch develop
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e '.[console,runtime,dev]'
cp CLAUDE.local.example.md CLAUDE.local.md          # then edit it
```

Start Claude Code from the repository root and check with `/context` that `CLAUDE.md` and the
two rule files are loaded. A claude.ai project or cloud session must have this repository
attached; do not keep a second copy of the project status outside the repository.

## Prompts

- New task: "Read only `claude/STATUS.md`. New task: <goal>. Follow the collaboration rules."
- Resume: "Resume `feature/<login>/<name>`: read its work note and continue."
- Stop: "Checkpoint: update the work note, commit and push."
- Finish: "Close the task and mark the pull request ready."
- Review: "Review pull request #<n> against the repository rules; do not push to its branch."

## Flow

claim (branch, work note, draft pull request) -> work with checkpoints -> merge `develop`,
fold memory, mark ready -> review by the other maintainer -> merge commit.
