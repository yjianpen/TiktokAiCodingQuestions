# 05 · Thread pools and concurrency: Spring Festival red envelopes

**Priority: 5 of 6.** This maps to the JD's backend services and the reliability of a concurrent agent runtime. It was asked in the same ByteDance AI round as 03, but it's a regular concurrency question, not an AI coding task.

## Question

> Questions on **Java thread pools** and **concurrency**, using a **Spring Festival red envelopes** scenario: many users grab shares of a red envelope at the same time.

The report doesn't give the exact wording, the constraints or the follow-ups. Only the topic and the scenario are known.

## Practice codebase (simulated)

Since only the topic is known, this folder has a **simulated** round built around it: `hongbao`, a red-envelope service in Java, about 400 lines across 9 files. A thread pool runs the grabs, a sweeper thread refunds expired envelopes, and a simulation of the rush ends with a reconciliation that doesn't add up. It has planted bugs:
- check-then-act races;
- a ledger that isn't thread-safe;
- a floating-point share splitter;
- an unbounded `Executors` pool;
- a refund that can race a grab.

[TASKS.md](TASKS.md) follows the same format as problem 04: an orientation step plus five problems in sequence, in 45 minutes, then the follow-up questions interviewers usually ask (Redis or database atomicity, hot envelopes, exactly-once ledger writes, pool sizing). Solutions are not included.

## Source

- Beijing ByteDance, AI Application Development, round 1, 2026-12-02. Second-hand compilation from student feedback (Qiuzhi Jingling / WonderCV), not the original post.

## References

- [Qiuzhi Jingling (finsight.work) — ByteDance AI application round 1 write-up](https://finsight.work/articles/details/659): where this question was reported.
- [WonderCV — repost of the same write-up](https://www.wondercv.com/mianjing/bytedance-ai-2026-659/)
