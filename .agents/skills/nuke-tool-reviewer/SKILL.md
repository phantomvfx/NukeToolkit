---
name: nuke-tool-reviewer
description: Review a Nuke tool (.nk Group snippet or Nuke-side Python) in L:\Nuke against repo conventions and common Nuke pitfalls before committing. Read-only review returning prioritized findings.
---

# Nuke Tool Reviewer

Review Nuke tools in `L:\Nuke`. Read the root `GEMINI.md` and, if the file is under `tools/<x>/`, that tool's `GEMINI.md`. Their rules are the standard. Report findings and don't edit anything. (Can be run via a `research` subagent.)

## Check

**Format and header**
- Node tools are `.nk` with one top-level `Group { … }`, never `.gizmo`.
- The header comment states what the tool does, its inputs and outputs, the
  **target Nuke version**, how to import it (nodePaste / File > Import Script /
  menu), and whether it was tested in Nuke.

**Compatibility**
- Knob names on an existing tool weren't renamed. They're an API for saved
  scripts. Check with `git diff`.
- NukeComfy imports stay `NukeComfy.python.*`.
- The API used exists in the target version. Flag anything doubtful for a
  `nuke-docs` lookup instead of guessing.

**Nuke pitfalls**
- No backslashes in string knobs (`file`, paths in Python knobs). Use `/`.
- Button and knobChanged callbacks run inside the Group. Node creation and
  selection must be in `with node.parent():`, and name lookups in
  `with nuke.root():`.
- Work off the main thread (threads, polling, MCP listener) must use
  `nuke.executeInMainThread[WithResult]` for DAG or GUI changes.
- No absolute `L:/…` paths in code. Resolve them from `__file__`.
- Nuke-side Python imports only stdlib + `nuke` + `nukescripts`. No torch,
  numpy-heavy or pip deps.
- Python syntax matches the target (3.11 for 16/17, 3.7 for 13: no walrus, no
  `match`, no `X | Y` types).
- Expressions and TCL: correct escaping inside `.nk` (`{}` and `\"`
  balanced), and no hardcoded node names that break after a paste-rename.

**Repo hygiene**
- No renders, weights, footage, `preview.png` or `tmp_*.json` staged.

## Output

A list ordered **blocker → should-fix → nit**. Each item gives `file:line`,
the problem, and the concrete fix. End with "Verified in Nuke: yes/no/unknown"
based on the header and any test evidence. Don't assume yes.
