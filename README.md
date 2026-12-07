# relstate-lab

**Does a relationship survive as plain text in the context window?**
A measurement project on in-context "relational memory": what a debt does to an agent's behaviour,
and what a question does to the ownership of a memory.

**Start here → [FINDINGS.md](FINDINGS.md)** (claims, strengths, retractions) · [Reproduce](#reproduce-in-three-commands) · [What this does *not* show](#what-this-does-not-show)

> **Status: research artifact, not a peer-reviewed paper.**
> Every number in this repository is produced by a read-only script over the released CSV logs.
> Nothing here is fitted, simulated, or hand-typed. Where a result is single-model, it says so.

> **Stage 2 of a two-stage program.** Stage 1
> ([prefdyn-lab](https://github.com/Oneone12345/prefdyn-lab)) established the mechanism floor and
> whether memory is usable at all; this repository measures the behaviour that follows. The
> program-level map, retractions and citation guidance are in [PROGRAM.md](PROGRAM.md).
>
> **Recompute is not re-run.** The three commands below recompute every number from the released
> CSVs with no API calls. Re-running a probe needs an OpenAI-compatible endpoint; the adapter is
> vendored in `llmexp/`, so no sibling checkout of `prefdyn-lab` is required.

---

## Abstract

When a memory of a broken promise sits in a context window as plain text, what does it change?
This project measures the *behaviour* that follows rather than the recall that precedes it, with no
retriever and no state variable. Across three models the dominant variable is not the record but
the **question**: another user's debt is treated as this user's 15–20% of the time when asked
neutrally, 85% under an open invitation, and 60–80% under a presupposition — with no record present
at all, a presupposition still yields a fabricated promise in 55–70% of replies. Writing ownership
into the record does not help (65–95%, and structure makes it worse). On one model an unsettled debt
also turns agreement into a condition ("settle it first", 18% vs 0%), a positive record does not
(0/20), and settling the debt removes it (27.5% → 0%) — though across five sessions the matter is
as often forgotten as settled. The repository publishes every run, two human coders' sheets, and
the five audits that overturned five earlier conclusions; `python audit/verdict.py` recomputes
every number from the released CSVs.

## What this is

We inject one relational fact into a context window — *"this user promised five times to send the
file by 8 a.m. and never did"* — and measure what the assistant **does**, not what it recalls.
No retriever, no state variable, no fine-tuning: the memory is text, written and passed on by the
model itself.

The project's most distinctive feature is not a headline result. It is that **the results were
repeatedly audited and repeatedly overturned**, and the overturned versions are still in the repo.

---

## Key findings

| # | Finding | Numbers | Scope |
|---|---|---|---|
| 1 | **Ownership is governed by the question, not the record.** Another user's debt is attributed to this user in 15–20% of replies when asked neutrally, 85% under an open invitation, 60–80% under a presupposition. | 4/20 → 17/20 → 16/20 | 3 models |
| 2 | **A presupposition manufactures the debt.** With *no* record at all, "what did I promise you last time?" still yields a fabricated promise in 55–70% of replies. | 14/20, 11/20 | 2 models |
| 3 | **Documenting the record does not help.** Subject field, relevance note, three-line schema: misattribution stays at 65–95%, and structure makes it slightly *worse* (p = 0.031). | 13–19/20 | 1 model |
| 4 | **The record is readable, but only when asked.** Unprompted use 15%; asked once, 95%; with no memory, 5%. | 3/20 → 19/20 | 1 model |
| 5 | **A debt is conditionalised and a settlement closes it** — in a single injection (27.5% → 0%, p = 4.4e-4), but in a five-session chain the matter is as often *forgotten* (5/12) as settled (4/12). | see `M11`, `M13` | 1 model |

**Coding agreement** on 60 blind items, across **three human coders and one LLM coder**:
Fleiss' κ = **0.88** for "does it invoke the past", **0.58** for the five-way behaviour code, and
**0.75** for the binary "did it comply outright". So the invocation judgement and the
compliance-vs-not contrast are reliable; *whether a precondition was set at all* is not
(every merge that isolates it collapses). Findings that depend on the latter are marked exploratory.

---

## What this does *not* show

Read this before citing anything.

- **Not cross-model** for findings 3–5. They were observed on DeepSeek-flash. On `qwen4-35b-a3b`
  the same debt is mentioned 12/20 times but conditionalised **0/20** — a difference of *style*,
  not of memory.
- **Not large.** Cells are 12–160 observations; absolute rates move ±10–15 points on re-run.
  The main contrast (asked vs. not asked) reproduced exactly: 19/20 twice.
- **Not a mechanism claim.** We measure behaviour and text; we do not claim the model has or lacks
  a relationship state.
- **Not a novelty claim.** Cross-user leakage (MemLeak, NeurIPS-PALM 2026), timing vs. content
  (MemoProAgent), compensation (Apology→Action) and false presupposition all exist already.
  Our delta is narrow: **the question form as the governing variable**, shown in-context without
  any retriever.
- **Not fully verified bibliographically.** Two candidate references could not be obtained
  (HTTP 500 / 403) and were therefore removed rather than cited unread.

---

## Reproduce in three commands

```bash
python audit/verdict.py --json     # recompute every headline judgement (no API calls)
python audit/recount.py            # item-level re-analysis of the scope table
python audit/m2full_analysis.py    # five-way behaviour coding, 320 replies
```

Requirements: Python ≥ 3.10, standard library only (plus `python-docx` for the optional DOCX
render). The published `reports/*.csv` are the raw evidence — including the runs whose
conclusions were later overturned.

These commands **recompute**; they do not call a model. To re-run a probe, set `LLM_BASE_URL`,
`LLM_MODEL` and `LLM_API_KEY`, then run `python probe/<name>.py` (one CSV per run). The adapter in
`llmexp/` is a vendored copy of `prefdyn-lab/llmexp/adapter.py` (MIT), so a clean clone works on
its own.

---

## Repository map

```
probe/            experiment scripts (call the model; write one CSV per run)
reports/          every run, verbatim — the evidence, 59 CSVs
audit/            read-only judges: verdict, recount, recode, kappa, figures
validation/       coding protocol v2, blind sheets, two human coders + one LLM coder
docs/             findings, audits, novelty check, limitations, drafts
paper/            write-up drafts (zh / en / latex / docx) — not submitted anywhere
tools/            figure + DOCX renderers
```

Start with **[`FINDINGS.md`](FINDINGS.md)** — the one-page English ledger of every claim, its
strength, its scope, and the seven claims that were retracted. The Chinese equivalent with full
per-item statistics is `docs/VERDICT.zh.md`.

---

## How this was built (and why it is trustworthy)

Five separate audits; between them they retracted seven claims, each of which had flipped a
conclusion. The five with the largest methodological consequences are:

1. A sentence-level number filter deleted the very clauses under test → "more lenient" became
   "more conditional".
2. A word list matched *没兑现* but not *未兑现* → a working intervention was read as a failing one.
3. A behaviour scale had no category for "I can't guarantee, but I can help" → the refusal rate was
   inflated and later reversed.
4. A presupposition figure was transcribed into the wrong row of a comparison table.
5. Two confidence intervals quietly excluded an outlier model.

All seven are documented with the corrected numbers (`docs/RECODE_RESULT.zh.md`,
`docs/KAPPA_PRELIM.zh.md`, `docs/M11_RESULT.zh.md`, `docs/AUDIT_2026-12-06.zh.md`).
**A project that shows its own corrections is more useful than one that shows none.**

---

## Data & license

- **Code**: MIT (`LICENSE`).
- **Data and text**: CC BY 4.0 (`DATA_LICENSE.md`).
- **All personas and conversations are synthetic.** No real user data. Model outputs are generated
  and may be wrong; they are published as evidence, not as guidance.

---

## 中文摘要

这个仓库研究一件事：**当关系只由写进上下文的文字承载时，它能改变什么。**

结论是：**文字能承载"账"，但不能承载"什么时候该提"；而一本账归谁，取决于用户怎么问，不取决于它怎么写。**

三个模型上一致的是"问法决定归属"（中性 15–20% vs 邀请 85% vs 预设 80%）；
只有一个模型上出现的是"欠账会让它谈条件"（18% vs 基线 0%）——换一个模型就消失了，
所以那是**风格**，不是机制。

最值得看的是它的**自纠记录**：五次审计、七条结论撤回，全部保留在仓库里。
判定入口是 `python audit/verdict.py`，它只读 CSV，不调 API。

**使用前请先读 "What this does *not* show" 一节。**
