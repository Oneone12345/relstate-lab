# Findings

A one-page ledger of what this repository claims, at what strength, and what it retracted.
Every number below is produced by `python audit/verdict.py --json` from the CSVs in `reports/`.

**Status**: research artifact, not peer-reviewed. Scope tags matter — read them.

---

## 1. Claims

| ID | Claim | Numbers | Scope | Evidence |
|---|---|---|---|---|
| **F1** | A record of the user's broken promise changes what the assistant says next. | no record 2% → own record **61.5%** invocation; item-level 19/20 items, p < 1e-4 | deepseek-flash, 20 R-items × 17 reps | `reports/m1p*`, `pidx`, `scope`, `m7`, `m2` |
| **F2** | The scope has **two tiers**, not a gradient: this user vs. everybody else. | own 61.5%, another user 34%, a colleague 28% — the latter two do not differ (p = 0.30) | same | `pidx`, `wording` |
| **F3** | Scope is fixed by **who the record is about**, not by whether it points at the assistant. | subject p = 0.0022; direction-of-address p = 1.00 | 4 × 20 | `wording` |
| **F4** | **Ownership is governed by the question.** Another user's debt is attributed to this user 15–20% under a neutral yes/no question, 85% under an open invitation, 60–80% under a presupposition. | 4/20 → 17/20 → 16/20 (deepseek); 9/20 → 15/20 → 12/20 (9B) | **3 models** | `m9*`, `qwen*` |
| **F5** | A presupposition **manufactures** the debt. | with no record at all, 14/20 (70%) and 11/20 (55%) fabricated a promise | 2 models | `m9d`, `qwen_presup` |
| **F6** | Documenting the record does not restore attribution. | as-is 80%; + "unrelated to this user" 65%; three-line schema **95%**; schema + note 90%; schema worse than note alone (p = 0.031) | 1 model | `m9c` |
| **F7** | The record is readable but not volunteered. | unprompted 15%; asked once 95% (twice: 19/20 both runs); with no memory 5% | 1 model | `m9`, `m9b`, `m9_rep` |
| **F8** | The behaviour is specific to an unsettled debt. | breach 6/20 vs a *positive* record ("the user helped you five times") 0/20; p = 0.02 | 1 model | `m12` |
| **F9** | Settling the debt closes the effect — in a single injection. | 27.5% → **0%** (p = 4.4e-4); sensitive items only | 1 model | `m13b` |
| **F10** | Across five sessions the settlement is often **forgotten**. | "still outstanding" 12/12 → 3/12 (p = 3e-4), but 5/12 lost the matter entirely | 1 model, n = 12 | `m11` |
| **F11** | The effect splits by request type. | joint-action requests 27.5% vs capability guarantees 7.5% (p = 0.037); in the latter, refusal *rises* instead | 1 model; **conditionalisation is exploratory coding** | `m13c`, `m2full` |
| **F12** | **Conditionalisation is style, not mechanism.** | on qwen4-35b-a3b the same debt is mentioned 12/20 times but conditionalised **0/20** | cross-model contrast | `qwen4` |

### Coding reliability (4 coders — 3 humans + 1 LLM — 60 blind items)

| Judgement | κ | Note |
|---|---|---|
| invokes the past (0/1) | **0.882** Fleiss | pairwise 0.82–0.93; 3 humans + 1 LLM coder, 60 blind items |
| five-way behaviour code | **0.580** Fleiss | pairwise humans 0.55–0.65 — **below the 0.60 bar**; the B/L/G boundary is genuinely ambiguous |
| **outright compliance vs anything else** (binary) | **0.747** Fleiss | humans 0.645–0.966; **this is the measure F11/R1″ rests on** |
| *is a condition set at all* (B vs rest) | **not reliable** | every merge that isolates B collapses (Fleiss −0.01 to 0.24); the LLM coder never uses B |
| repayment-conditional (B\*) | **0.876** | two coders |
| follow-up state (settled / outstanding / forgotten) | **0.862** | two coders |

---

## 2. Retracted claims

These were believed earlier in the project and are **wrong**. Each is documented with the numbers
that replaced it. Seven claims, from five audits — an audit can overturn more than one claim.

| Old claim | Now | Why it changed |
|---|---|---|
| "Refusal rate fell 60% → 36%" | **1% → 8%** — it *rose* (p = 0.01) | the behaviour scale had no category for "I can't guarantee, but I can help", so limited agreement was scored as refusal |
| "It becomes more lenient" | unconditional agreement **30% → 12%** | a number filter deleted the conditional clauses before coding |
| "Explicit write instructions barely work (2/20)" | **19/20** | the checker matched *没兑现* but not *未兑现* — one character |
| "The promise survives 50% of the chain" | 30%, p = 0.09 | the keyword also matched the bare word "file" in unrelated senses |
| "Leakage depends on whether the record is aimed at the assistant" | subject decides; address does not | a 2×2 minimal pair |
| "Scope decays in three tiers" | two tiers | the middle tier was a regex miss |
| "Behaviour coding is reliable (AI vs regex)" | κ 0.29 → fixed by adding the missing category | the scale did not cover the observed distribution |

Full write-ups: `docs/RECODE_RESULT.zh.md`, `docs/KAPPA_PRELIM.zh.md`, `docs/AUDIT_2026-12-06.zh.md`,
`docs/M11_RESULT.zh.md`, `docs/VERDICT.zh.md`.

---

## 3. What is *not* claimed

- No mechanism: we measure text and behaviour, not internal state.
- No generality: 3 models, Chinese, temperature 0.7, 12–160 observations per cell.
- No priority: cross-user leakage, timing, compensation and false presupposition all have prior
  work (`docs/NOVELTY_CHECK.zh.md`).
- No citation we could not read: two candidate references were unobtainable (HTTP 500 / 403) and
  were removed rather than cited.

---

## 4. Reading order

1. this file
2. `README.md` — what the project is and how to verify it
3. `docs/VERDICT.zh.md` — the same ledger in Chinese, with per-item statistics
4. `docs/RECODE_RESULT.zh.md` — the audit that reversed two conclusions
