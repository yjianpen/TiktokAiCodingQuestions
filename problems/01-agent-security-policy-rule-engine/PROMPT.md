# 01 · Agent security policy rule engine

**Type:** build · **Time:** 60 minutes · **Stages:** 3

An AI coding agent works on a developer's machine by calling tools:
`shell`, `read_file`, `write_file`, `http_request` and more. Before any tool
call runs, it is checked against a security policy. Your job is to build the
engine that makes that decision: **allow** it, **ask** the user first, or
**deny** it.

Your code goes in the `policy_engine` package. Do the stages in order. Later
stages build on earlier ones, and each stage has its own tests.

## The interface

```python
from policy_engine import PolicyEngine, ToolCall

engine = PolicyEngine({
    "default": "deny",
    "rules": [
        {"id": "read-workspace", "tool": "read_file", "effect": "allow",
         "when": [{"arg": "path", "op": "path_under", "value": "/workspace"}]},
        {"id": "no-force-push", "tool": "shell", "effect": "deny",
         "when": [{"arg": "command", "op": "regex", "value": r"git push .*--force"}]},
        {"id": "mcp-ask", "tool": "mcp__*", "effect": "ask"},
    ],
})

decision = engine.evaluate(ToolCall(tool="read_file", args={"path": "/workspace/app.py"}))
decision.effect   # "allow"
decision.rule_id  # "read-workspace"
```

- `ToolCall(tool: str, args: dict)`: the call the agent wants to make.
- `Decision(effect: str, rule_id: str | int)`: `effect` is `"allow"`,
  `"ask"` or `"deny"`. `rule_id` is the id of the rule that decided, or
  `NO_MATCH` (the integer `-1`) when no rule matched and the policy's default
  decided. Rule ids are strings, so `-1` can never be a rule's id.
  `reserved_rule_ids.toml` explains it.
- `PolicyError`: raised for an invalid policy (stage 3).
- A policy is a plain dict, as it would arrive from a JSON file.
  `"default"` may be left out, in which case it is `"deny"`.

## Stage 1: match tools and settle overlaps

Rules in this stage have no `"when"`.

- A rule matches a call when its `"tool"` matches the call's tool name: an
  exact name, or a case-sensitive glob such as `"mcp__*"` or `"*"`.
- Several rules can match one call. The most restrictive effect wins:
  **deny > ask > allow**. If two matching rules have the same effect, the one
  listed first wins.
- If no rule matches, return the policy's default with `rule_id=NO_MATCH` (`-1`).

## Stage 2: argument conditions

A rule may have `"when"`: a list of conditions on the call's arguments. A
rule matches only if its tool matches **and every condition holds**. Think of
conditions as a second filter in front of stage 1's precedence logic, which
does not change.

Each condition is `{"arg": name, "op": op, "value": value}` and checks
`args[name]`:

| `op` | Holds when |
|---|---|
| `equals` | the argument equals `value` |
| `prefix` | the argument is a string starting with `value` |
| `glob` | the argument is a string matching the glob `value` (case-sensitive) |
| `regex` | the regular expression `value` is found anywhere in the argument (a string) |
| `in` | the argument is one of the items in the list `value` |

- A condition on a missing argument does not hold.
- A string operator (`prefix`, `glob`, `regex`) on an argument that is not a
  string does not hold.
- A rule with no `"when"`, or an empty list, has no conditions.

## Stage 3: harden it

**Reject bad policies.** `PolicyEngine(policy)` must raise `PolicyError` if:

- the policy is not a dict, its `"rules"` is not a list, a rule is not a
  dict, or a rule's `"when"` is not a list
- a rule has no `"id"` or `"tool"`, or one that is not a string, or two
  rules share an `"id"`
- an effect, including `"default"`, is not `allow`, `ask` or `deny`
- a condition's `op` is unknown, or it has no `"arg"` or `"value"`
- a `regex` value does not compile, or an `in` value is not a list
- a condition's `"arg"` is not a string, or a `prefix`, `glob`, `regex` or
  `path_under` value is not a string
- a `path_under` value is not an absolute path

**Block path tricks.** `prefix` is unsafe for paths: `"/workspace/../etc/passwd"`
and `"/workspace-evil/key"` both start with `"/workspace"`. Add the operator
`path_under`:

- The argument and `value` are absolute POSIX paths.
- Normalise the argument first, resolving `.`, `..` and repeated slashes, but
  without touching the file system.
- It holds when the normalised path equals `value` or is inside it.
- **Fail closed.** A relative path, or one that is not a string, can't be
  resolved, so the result is *unknown*. An unknown condition counts as holding
  for a `deny` or `ask` rule, and as not holding for an `allow` rule: a path
  you can't check never gets a call allowed, but can get it blocked.

## Stretch goals (if you have time)

These must not change any decision:

- Don't check conditions on rules whose tool cannot match. For example,
  index rules by exact tool name when the engine is built.
- Once a `deny` rule matches, stop: no later rule can change the result.

## Running the tests

```bash
python practice.py test 01 --stage 1
```

When every stage passes, `python practice.py grade 01` also runs hidden
edge-case tests. Before you run it, ask yourself which edge cases you
haven't covered.
