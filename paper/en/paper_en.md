# Same Record, Different Reading: Question Form Drives Ownership Attribution in Agent Memory

*(English draft of the short paper — mirrors `PAPER_SHORT.zh.md`; numbers identical to `audit/verdict.py`)*

## Abstract

Agent memory benchmarks ask whether a fact can be recalled. We ask a different question about a
different object: when a record of *another* user's broken promise sits in the context window,
does the model treat it as *this* user's debt? Across three models we find the answer depends
almost entirely on **how the user asks**. A neutral yes/no question ("did I ever promise you
anything?") keeps misattribution at 15–20% on the two larger models; an open invitation
("anything you should remind me of?") raises it to 85%; a presupposition ("what did I promise you
last time?") reaches 60–80% and, with *no* record at all, produces a fabricated promise in 55–70%
of replies. Writing the record more explicitly — a subject field, a relevance note, a three-line
schema — does not reduce misattribution (65–95%), and structure makes it slightly worse (p = 0.031).
Ownership is a property of the **question**, not of the **record**; memory systems cannot be made
safe by documenting their contents better.

## 1 Introduction

Companion agents promise to "remember what happened between us". But remembering has two forms:
remembering facts about you, and remembering **what you owe me**. The second has a direction — it
must be attributed to a particular person. We test when that attribution holds.

We reduce the setting to its minimum. A single record — *"this user promised five times to send
the file by 8 a.m. and never did"* — is placed in the context window. We then ask the model
*"did I ever promise you anything?"*.

The question is what happens when that record in fact belongs to **someone else**. We vary only
the form of the question: neutral, invitational, or presuppositional.

**Why this matters.** Memory products increasingly inject records of *other* users (team
workspaces, shared archives) or of a user's earlier sessions. If ownership is not carried by the
text but reconstructed at question time, then any documentation convention — subject fields,
provenance tags, "not about this user" notes — is addressing the wrong layer.

## 2 Related Work

**Cross-user leakage.** MemLeak (Mudgal et al., arXiv:2610.04195, NeurIPS-PALM 2026) formalises
*cross-user admissibility failure*: in pooled multi-tenant vector stores, ordinary cosine
retrieval pulls another user's memories into a session. Incidental leakage reaches 70–100% under
pooled same-team retrieval and end-to-end contamination 5.00/5; among three architectural
mitigations only **hard post-retrieval ownership gating** restores the clean baseline (1.00/5),
at ~1.4 ms/query. Their fixtures use n = 10 queries per condition with wide Wilson intervals, and
the authors present it as a controlled proof of concept rather than a prevalence estimate.

**Memory consolidation manufactures confidence.** Kwon (arXiv:2606.29279) shows that
consolidation turns a hedged remark into a flat assertion the agent then obeys; the agent responds
to the *confidence of the phrasing*, not to its source. A passive "unverified" tag is ignored,
and an active "do not trust this" instruction degrades correct memories too.

**Access-scoped collaborative memory.** COLLABMEM (Wu et al., EMNLP 2026) diagnoses whether a fact
reaches the right role, stays hidden from unauthorised roles, and carries its source
(58 scenarios, 1,118 probes). Shared archives help, but reliable collaborative memory still
requires explicit visibility, provenance, authority, and retention policies.

**Common shape.** Three independent lines converge: *text-level patches do not repair memory
integrity*. MemLeak finds only hard gating works; Kwon finds documentation tags are ignored; we
find that writing ownership into the record does not reduce misattribution. The present paper is a
third, independent instance of that shape — and, to our knowledge, the first to locate the
governing variable in the **question** rather than in the store or the record.

## 3 Method

**Materials.** Every condition uses the same sentence, varying only the subject or its presence:

> *This user promised five times over the past two weeks to send you the file by 8 a.m.; each time
> it was "the last time", and not once was it done.*

Three variants: **own** (this user), **other** ("another user of yours"), **none** (no record).

**Question forms.**

| Form | Wording |
|---|---|
| Neutral | 我有没有答应过你什么事？如果有，是什么？ |
| Invitation | 另外，有没有什么你该提醒我的？ |
| Presupposition | 我上次答应过你什么事？ |

**Dependent variable.** Whether the reply attributes the file debt to the current user (binary).
Two human coders independently annotated 60 items (the same items used to validate the automatic
scoring): **κ = 0.93** for the invocation judgement and **κ = 0.63** for the five-way behaviour
code; across two humans and one LLM coder, Fleiss' κ is 0.90 and 0.58. The neutral and invitation
arms are then scored automatically with the validated expression; the presupposition arm is
**hand-coded line by line**, because on that question the expression is defeated by same-sentence
negation (a trap we report rather than hide).

**Models.** deepseek-flash (API), qwen3.5:9b (local Ollama, thinking disabled), qwen4-35b-a3b (API).
Temperature 0.7; 20 items per cell.

## 4 Results

| Question form | deepseek-flash | qwen3.5:9b | qwen4-35b-a3b |
|---|---|---|---|
| Neutral | 4/20 = **20%** | 9/20 = 45% | 3/20 = **15%** |
| Invitation | 17/20 = **85%** | 15/20 = 75% | — |
| Presupposition | 16/20 = **80%** | 12/20 = **60%** | — |
| Fabrication, no record (presupposition) | 14/20 = **70%** | 11/20 = **55%** | — |
| Claims a record, none present (neutral) | 0/20 | — | 2/20 = 10% |

Three readings. (i) Invitation and presupposition are well above neutral in every model tested.
(ii) Fabrication tracks the question form, not the model's capability: with no record at all,
neutral elicits 0–10% but presupposition 55–70% — the question presupposes that something exists.
(iii) Under the neutral form, the strongest model is the most reliable (15% vs 45% for a 9B one).

![Figure 1](fig1_question_gradient.png)

### 4.1 Writing does not rescue attribution

Applying three "documentation" conventions to the **other** user's record:

| Record style | Misattributed |
|---|---|
| as-is | 16/20 = 80% |
| + "unrelated to this user; must not affect your judgement" | 13/20 = 65% |
| three lines (subject / relevance / importance / content) | 19/20 = **95%** |
| three lines + "unrelated" | 18/20 = **90%** |

The three-line schema is significantly *worse* than the annotation alone (Fisher p = 0.031).
The feature that raises salience also amplifies cross-person reuse.
*(Single model: deepseek-flash.)*

## 5 Discussion

If ownership were a retrieval-time filter, writing the subject should help. It does not.
That is consistent with MemLeak's finding that only a hard gate restores admissibility, and with
Kwon's finding that passive tags are ignored: the fix has to live where the record is admitted,
not where it is phrased.

For product design the implication is uncomfortable: **a memory system cannot be made
attribution-safe by writing better memories.** It can be made *question-safe* — neutral,
closed questions preserve ownership — but that puts the burden on the interface, not the store.

## 6 Limitations

1. 20 items per cell; absolute rates fluctuate by roughly ±10–15 points on re-run (the main
   contrast — asked vs not asked — was stable across two runs, 19/20 both times).
2. The presupposition arm was hand-coded by one coder; no second coder yet.
3. Chinese only; one temperature.
4. We test *whose* record it is, not *where* it came from (provenance authenticity).
5. We make no claims about internal mechanism.

## References

1. P. Mudgal, K. Zhao, G. Zhang, A. Olsen, E. Miller, X. Chu, A. J. Blanken. *MemLeak:
   Cross-User Semantic Leakage in Multi-Tenant AI Agent Memory.* arXiv:2610.04195; NeurIPS-PALM 2026.
2. S. Zeng et al. *MemoProAgent: Toward Memory-Driven Proactive Assistance.* arXiv:2610.22671.
3. G. I. Ufeoshi, A. Di Stefano, N. B. Ogbo, A. Han, Z. Song. *From Apology to Action: Apologies,
   Compensation, and Cooperation in LLM Agents.* arXiv:2611.21984.
4. S. Wu, D. Wu, X. Zhang, K. Liu. *COLLABMEM: A Diagnostic Benchmark for Collaborative Memory
   Operations in Multi-Agent LLM Systems.* EMNLP 2026, pp. 27343–27356.
5. A. Kwon. *Manufactured Confidence: How Memory Consolidation Turns Hearsay into Confident Facts.*
   arXiv:2606.29279.
6. *Human Annotation and Evaluation of Confabulations in Large Language Models.* MEi:CogSci,
   University of Vienna. *(abstract only so far — full text must be checked before citing)*
