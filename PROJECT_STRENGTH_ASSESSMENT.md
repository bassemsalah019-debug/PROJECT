# Project Strength Assessment — External Examiner View

**Graduation Project: 3D Seismic Fault Detection with Deep Learning**
**Perspective:** written as if by a skeptical external examiner. Brutally honest,
evidence-based, no marketing. The aim is to know every weakness *before* the committee
does.

> Reference numbers (final, verified): promoted model epoch 207, val F1 0.858; synthetic
> test F1 **0.8625 @0.5 / 0.8773 tuned** (matches published ~0.87); F3 coherent_fraction
> **0.937**, Penobscot **0.987** at threshold 0.25; AdaBN negative result; deployable app.

---

## 1. Scorecard (0–10)

| # | Dimension | Score | One-line justification |
|---|---|:---:|---|
| 1 | **Technical depth** | **8.0** | Correct 3D segmentation pipeline end-to-end, class-balanced loss, tiled Gaussian-blended AMP inference, domain-gap quantification. Depth is in *application*, not new theory. |
| 2 | **Research quality** | **5.5** | Rigorous *reproduction* with honest evaluation, but **zero methodological novelty**. Strong as coursework science; thin as a research paper (no real-data F1, proxy metric). |
| 3 | **Engineering quality** | **9.0** | Clean modular `src/`, reproducible (seed, pinned env), robust SEG-Y loader, shape-preserving inference, working deployable app. Genuinely production-leaning. |
| 4 | **Reproducibility** | **9.0** | Fixed seed 42, deterministic 160/20/20 split, pinned torch 2.6.0+cu124, documented commands, and the clincher: independently **matches the published 0.877**. |
| 5 | **Innovation** | **4.0** | It reproduces a 2019 method. The *additions* (threshold study, 2nd-survey study, AdaBN negative result, app) are valuable but incremental, not novel. Scored honestly low. |
| 6 | **Documentation** | **9.5** | Exceptional: full report (A–N), executive summary, 110-question Q&A, reviewer checklist, demo guide, deployment plan. Few graduation projects are this documented. |
| 7 | **Real-world applicability** | **7.0** | Real app, seconds-per-survey inference, two real surveys tested. Capped by the absence of a *quantitative* real-data accuracy number and no production scaling yet. |
| 8 | **Defense readiness** | **9.0** | Numbers consistent across all artifacts, limitations pre-empted, hard-question answers prepared, live demo + fallback. Very well prepared. |

**Unweighted mean ≈ 7.6 / 10.** As a **graduation project** (weighting engineering,
documentation, reproducibility, and defense readiness — what's actually being marked) this
maps to **≈ 88 / 100**. As a **research-paper artifact** (weighting novelty + quantitative
real-data validation) it is **≈ 55 / 100** — and that asymmetry is the honest headline.

---

## 2. Major Strengths

1. **It actually works and the proof is the hardest possible one** — it reproduces the
   published FaultSeg3D accuracy (F1 0.877) on a held-out test split. If any stage were
   wrong, that number would not appear.
2. **Intellectual honesty.** The project reports an unflattering 0.5 threshold, a failed
   AdaBN experiment, an explicit "no real-data F1" limitation, and a proxy metric labeled as
   a proxy. Examiners reward this heavily.
3. **The threshold-sensitivity study is the standout analysis.** It converts an apparent
   failure ("faults look disconnected") into a quantified, explained artifact (largest
   component grows ~9× from 0.5→0.15; coherence stays ≥ 0.95). This is real scientific
   reasoning.
4. **Two independent real surveys.** F3 *and* Penobscot showing the same signature turns an
   anecdote into evidence of generalization.
5. **Genuine deployment.** A working Gradio app that ingests arbitrary real volumes, with
   shape-preserving tiled inference, is well beyond a notebook.
6. **Documentation depth.** The artifact set (report + 5 defense docs + plans) is unusually
   complete and internally consistent.

## 3. Major Weaknesses

1. **No quantitative real-data accuracy.** The single biggest hole. Real surveys are
   unlabeled, so coherent_fraction is a *plausibility proxy*, not an F1. Every real-data
   claim is therefore bounded.
2. **No methodological novelty.** It is a reproduction + engineering + evaluation effort.
   This caps its research value (hence the 5.5 / 4.0 scores) even though it's excellent
   coursework.
3. **Reliance on a single proxy (coherent_fraction).** It is reasonable and well-motivated,
   but it is one metric, and "coherent" is not the same as "correct."
4. **Domain gap is only partially characterized.** Kurtosis is a single, simple descriptor;
   the gap surely has more structure than one moment captures.
5. **Threshold dependence.** The real-data story requires a tuned operating threshold (0.25),
   which a critic can frame as fragility. (The rebuttal is strong — see §5 — but it's a
   surface area.)
6. **Modest model / no comparison.** Only one architecture at one size; no baseline or
   ablation against alternatives beyond the AdaBN/normalization studies.

## 4. Questions an Examiner Is Most Likely to Ask

1. "You have no real-data F1 — how do you justify the 'it generalizes' claim?"
2. "Defend threshold 0.25. Isn't it cherry-picked?"
3. "What is *your* contribution beyond reproducing a 2019 paper?"
4. "How do you know the real-data detections are faults and not noise/horizons?"
5. "Why did AdaBN fail, and what does that tell you about the model?"
6. "Is the test F1 0.877 honestly held-out, or did you tune on it?"
7. "Why is the model under-confident on real data, and is that a defect?"
8. "Could this replace a human interpreter? Should it?"
9. "Why this architecture/size and no alternatives?"
10. "What single thing would most improve this project?"

(Full ideal answers in `DEFENSE_QA.md`, especially the Hard-Questions section.)

## 5. Potential Criticism Points → Recommended Answers

| Criticism | Recommended answer (concise) |
|---|---|
| "No real-data F1 → unvalidated on real data." | Acknowledged as the #1 limitation. We give label-free evidence (coherence 0.94–0.99, alignment with reflector offsets, two-survey reproducibility) and name the exact fix: Thebe (labeled real seismic). We never claim a number we don't have. |
| "0.25 is cherry-picked." | It's from a *systematic* 0.15–0.50 sweep, not per-image. The conclusion (coherent surfaces) holds across the whole range, and we report the unflattering 0.5 numbers too. Cherry-picking hides those; we show them. |
| "No novelty — just a reproduction." | Correct about the *method*. The value is a faithful, reproducible baseline that matches the paper plus four extensions (threshold study, 2nd-survey study, AdaBN negative result, deployable app). As a graduation project that's the right scope; we don't claim a novel method. |
| "Under-confidence means it's wrong on real data." | It's a *calibration*, not *detection*, issue — lowering the threshold recovers coherent surfaces (9× component growth). Expected symptom of a domain gap, fixable by fine-tuning. |
| "coherent_fraction is too weak a metric." | Agreed it's a proxy — we label it as such. It's the honest best without labels, and it's corroborated by visual alignment and cross-survey agreement. |
| "AdaBN failure suggests the model is brittle." | The opposite lesson: it shows *naive* domain adaptation is wrong here and that we test assumptions. The base model is robust enough to transfer coherently with no adaptation at all. |
| "Why trust a 6.5 M-param net over an expert?" | It's an assistant, not a replacement — seconds vs weeks, reproducible vs subjective, with the interpreter doing QC. |

## 6. Overall Final Grade Estimate

- **As a graduation project: ~88 / 100 (A / Excellent).** Complete, rigorous, honest,
  reproducible, deployed, and exceptionally documented. It does everything a top-tier
  undergraduate/master's project should and matches a published benchmark.
- **As a research contribution: ~55 / 100.** Reproducibility/workshop-track at best today;
  not a novel-method paper. It would cross into publishable territory **if** a quantitative
  real-data F1 (Thebe) were added.

**Bottom line for the committee:** an *excellent graduation project* whose only material gap
is the one it already names — quantitative validation on labeled real data — with the fix
clearly scoped. Expect a strong grade provided the candidate defends the limitations as
confidently as the results. The biggest risk in the room is **over-claiming real-data
performance**; the prepared answers deliberately avoid that, which should turn the toughest
questions into strengths.
