# 02 · Order validator with dependent rules (DAG)

**Priority: 2 of 6.** This is the most complete real TikTok AI coding problem reported so far. Its rule DAG is the same structure as the policy engine in 01 and as the JD's "workflow orchestration." It ranks second only because its domain is e-commerce, not security.

## Question

The brief was one paragraph:

> Write an **order validator**. Its rules check whether an order contains **prohibited items** and whether the **price is within range**. Rules can be **added and removed**, and rules **depend on each other**, forming a **directed acyclic graph (DAG)**.

### Follow-up

> When a rule is **deleted**, its prerequisite rules become the new prerequisites of the rules that depended on it (**graph reconnection**).

## What the brief left unspecified

The candidate had to ask about these points, or decide and state them before having the AI write code:

- Function signatures (none were given)
- What an order looks like
- What a rule returns
- What to do about cycles
- What to do when a prerequisite refers to a rule that doesn't exist

## Format

- Candidates used their own AI tools and shared their screen.
- Working code **and tests** were expected.
- The reported candidate reached the follow-up but was rejected; the tests were the unfinished part.

## Practice codebase

This folder includes an existing codebase to practice on: `ordercheck`, about 900 lines of Go with planted bugs. It turns the reported problem into an existing service you have to read first. [TASKS.md](TASKS.md) has seven timed tasks: read and summarize, the real follow-up (deletion with graph reconnection), graph validation, a data race, a currency bug, a new rule, and tests. Reference answers so far: Task 1, in [solution/NOTES.md](solution/NOTES.md). `python practice.py start 02` leaves that folder out of your workspace.

## Source

- Team: TikTok e-commerce shipping and logistics, August 2026.
- Second-hand retelling by Nyrion (updated 2026-11-23), consistent with the AceOffer aggregation. The original post was not located.

## References

- [Nyrion — TikTok company page](https://nyrion.ai/companies/tiktok): the retelling of this problem.
- [AceOffer — ByteDance interview process](https://aceoffer.app/interviews/bytedance/interview-process): the aggregation that corroborates it.
- [1point3acres — five teams / nine rounds, TT Shop with two AI coding rounds](https://www.1point3acres.com/interview/thread/1199842): a TT Shop Logistics and Supply Chain candidate who had two AI coding rounds. The compiled document says this may be the same candidate as this problem's report. The full text requires login.
- [1point3acres — TikTok interview trend report, 2026 Q4](https://www.1point3acres.com/interview/guides/tiktok-interview-trend-2026q4): Course Schedule / topological sort, the same DAG structure, was the most common coding problem in that period.
