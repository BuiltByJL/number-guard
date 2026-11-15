# Literature check: has this been measured?

Checked Oct 16, 2026 by Claude (AI) with web search (read only). Nobody was emailed.
**Verified** = I opened the arXiv abstract page myself. **UNVERIFIED** = only seen in a search-result summary, not opened.

## Short answer
I did not find a study that measures how often small language models change, drop or reorder digits when they clean up dictated text, or how well a simple digit rule catches it. **That is a search result, not proof that none exists.** About six searches and four pages opened; a proper review would also check ACL Anthology and Google Scholar by hand. Treat "novel" as UNVERIFIED.

## What I found (closest first)
| Source | What it is | Verified? | Bearing on us |
|---|---|---|---|
| Teleki et al., "Conversational Speech Reveals Structural Robustness Failures in SpeechLLM Backbones" ([arXiv 2509.20321](https://arxiv.org/abs/2509.20321), v1 Sep 24, 2025, v2 Mar 5, 2026) | Benchmarks LLMs on disfluency removal (DRES); says reasoning models over-delete fluent content | Abstract page opened Oct 16, 2026. It does not mention numbers. | Same task family (cleanup of speech text), but no number-preservation measure. |
| Antonova et al., "Thutmose Tagger" ([arXiv 2208.00064](https://arxiv.org/abs/2208.00064), Jul 29, 2022) | Inverse text normalization (spoken form to written, e.g. numbers) as tagging, because seq2seq models "hallucinate" | Opened. Says hallucinations can cause serious errors; does not single out numbers. | Shows the worry is known in speech tech, from before LLMs. |
| Kim et al., neural ITN robustness ([arXiv 2309.08626](https://arxiv.org/abs/2309.08626), Sep 12, 2023) | Makes ITN more robust on ASR text; adds a post-aligning step for unpredictable errors | Opened. No number-specific rate. | Same: a guard idea for a different model type. |
| Koluguri et al., Preference-ASR ([arXiv 2606.29534](https://arxiv.org/abs/2606.29534), Jun 28, 2026) | Test set for whether ASR follows style instructions (normalization, entities, disfluencies, casing) | Opened. Evaluates ASR models, not LLM cleanup of text. | Related benchmark; not our question. |
| Search summaries on LLM ASR error correction (DARAG [arXiv 2410.13198](https://arxiv.org/abs/2410.13198), others) | Generative correction of ASR output; hallucination on rare named entities | **UNVERIFIED** (summary only) | Entities, not digits. |
| Claim that about 3% of LLM paraphrases of math questions changed a number ([arXiv 2608.29956](https://arxiv.org/abs/2608.29956)) | A search summary said this | **UNVERIFIED, and the abstract page did not support it.** Do not cite. | Would be a loose analogue only. |

## What this means for the project
- The gap looks real but is unproven. The framing "does a small cleanup model change numbers, and does a digit guard catch it" is applied and narrow. That is fine for a small, honest study; it is not a claim of a research breakthrough.
- Terms to search by hand later: "numeric faithfulness", "number hallucination", "ASR post-processing", "disfluency removal LLM", "self-correction repair speech", "inverse text normalization LLM".
- Verbaline's own README says the guard checks digits only (not words), so spelled-out numbers are a known blind spot to measure.

Drafted with Claude (AI); directed by Jayden Ling. Status: public (Nov 14, 2026); read and approved by Jayden Ling, Nov 14, 2026.
