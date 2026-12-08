# transcript-mode-eval-kit

**A transcript mode-compliance eval kit whose headline is whether each output honoured the mode it was asked for: filler/disfluency retention in verbatim mode vs filler removal in clean mode, reported per system as a compliance matrix — with word-timestamp drift and speaker-label swaps in the same cells, WER kept strictly in the background, and no refusal gate: a failed mode is a reported finding, never a reason to print nothing.**

Modern transcription products — the kit was prompted by Cohere's Transcribe 2 release (Dec 7, 2026), which advertises exactly these verbatim/clean output modes, used as inspiration only — sell two different promises under one API. **Verbatim** means the transcript keeps the speech as spoken, fillers and disfluencies included; **clean** means the same speech with fillers removed for readability. The failure that matters is silent and fluent: a system that "helpfully" cleans a verbatim transcript produces beautiful text that is wrong for the use it was requested for — legal, research, and coaching workflows depend on the disfluencies being *there*. A word-error-rate number cannot see that failure (the cleaned text scores *well* against a clean reference). This kit measures the mode promise directly, per output: a verbatim output is compliant iff it retains **every** reference filler; a clean output is compliant iff it retains **none**.

> **Synthetic data only.** Every figure is fabricated by a seeded generator for a fictional customer (**Meridian Meetings Co**) and two fictional systems (**EchoScribe**, **ClearCast**). No real company, speaker, meeting, or transcript is used anywhere, and there is no audio — outputs are declared word lists with word timestamps and a speaker label, which is everything mode compliance needs.

Stdlib-only Python — deliberately. An eval a customer will make a buying decision on is an audit artifact: anyone should be able to read every line, re-run it offline, and get byte-identical outputs. Zero network, zero API keys, zero external dependencies.

## The headline: the compliance matrix (seed 42, mixed bundle, 48 utterances)

Each utterance carries exactly one filler from a closed lexicon (`er, hmm, like, uh, um`), so compliance is decidable by counting. The seeded **mixed** bundle plants per-system behaviour: ClearCast over-cleans, EchoScribe under-cleans slightly, ClearCast's timestamps drift and its speaker labels swap. The matrix reports all of it:

| System / mode | Compliance | Filler retention / removal | Mean drift | Drift breach (>0.25s) | Speaker swaps | Background WER |
|---|---|---|---|---|---|---|
| EchoScribe / verbatim | **95.83%** (46/48) | retention 95.83% | 0.025s | 0.00% | 4.17% | 0.72% |
| EchoScribe / clean | **93.75%** (45/48) | removal 93.75% | 0.025s | 0.00% | 2.08% | 0.86% |
| ClearCast / verbatim | **47.92%** (23/48) — **BELOW FLOOR** | retention 50.00% | 0.180s | 33.93% | 10.42% | 6.36% |
| ClearCast / clean | **93.75%** (45/48) | removal 93.75% | 0.181s | 30.47% | 14.58% | 0.83% |

The contract floor is 90% per cell. ClearCast/verbatim is the story: it drops half the fillers it was explicitly asked to keep — the classic over-eager cleanup — and the same system's timestamps breach tolerance on a third of aligned words in *both* modes. Note what the background WER does and doesn't say: ClearCast/clean has the second-lowest WER in the table and still swaps 14.58% of speaker labels. Fluency is not compliance, and this kit never lets the background number headline.

The **compliant** bundle (both systems honour both modes on fillers) scores 100% compliance in all 4 cells with background WER 0.00% — the control proving the matrix can say "fine" as precisely as it says "failed".

## Why no refusal gate

A sibling design pattern refuses to score a benchmark whose *inputs* are unsound. That discipline does not transfer here, on purpose: the inputs in this kit are structurally validated (fields, coverage, timestamp order, filler flags consistent with the lexicon), and everything after that is a *quality finding about a system*. Refusing to report ClearCast's verbatim cell would hide exactly the result the eval exists to surface. So: structural problems are validation issues; mode failures are matrix cells flagged `meets_floor: False` and listed in `below_floor`. `check` maps that to exit 1 — a finding, reported in full — distinct from a structural/IO error (exit 2).

## Quickstart

```bash
# 1. Generate the seeded MIXED bundle (planted mode failures, by design)
python3 cli.py generate --out bundle.json

# 2. Or generate the COMPLIANT bundle (every cell passes)
python3 cli.py generate --compliant --out bundle.json

# 3. Structural validation only (quality is judged by the matrix)
python3 cli.py validate --input bundle.json

# 4. The compliance matrix (always produced)
python3 cli.py matrix --input bundle.json

# 5. Full report: validation + matrix + below-floor flags
python3 cli.py report --input bundle.json

# 6. CI gate: exit 0 = all cells meet the floor, 1 = a cell is below
#    it (EXPECTED on the seeded mixed bundle), 2 = IO / usage error
python3 cli.py check --input bundle.json

# 7. One-command end-to-end demo (matrix leads)
python3 demo.py

# 8. Tiny localhost API: POST /validate /matrix /report,
#    GET /report, GET /health on 127.0.0.1
python3 cli.py serve --port 8765
```

## How it works

**The mode contract.** `contract.py` declares the two modes, the closed filler lexicon, the two systems, the 90% compliance floor, and the 0.25s drift tolerance — the standard a cell is read against, declared before any scoring.

**Fillers.** `fillers.py` is the one filler implementation: the lexicon, and the two reference derivations (verbatim text = every token; clean text = fillers removed). Both references come from the same token list, so the two modes are judged against two views of one truth, never two separate truth files that could drift apart.

**Structural validation.** `validation.py` checks fields, duplicate ids, output coverage of exactly the truth ids per (system, mode), timestamp ordering, declared speakers, and filler flags consistent with the lexicon. It never judges quality — the mixed bundle validates cleanly, by design, because its failures belong in the matrix.

**Scoring.** `scoring.py` scores one output at a time: filler retention counted per filler word with multiplicity, the per-mode compliance verdict, greedy in-order word alignment for timestamp drift, speaker-swap detection, and WER against the mode-appropriate reference stored under `background_wer` — background only, never gated on, never the headline.

**The matrix.** `matrix.py` folds per-output scores into one cell per (system, mode) and assembles the report. There is no gate object and no REFUSED state anywhere in the kit (a golden eval pins that).

## Architecture

| Module | Job |
|---|---|
| `contract.py` | Mode contract: modes, closed filler lexicon, systems, compliance floor, drift tolerance + contract self-validation |
| `fillers.py` | The filler lexicon and the verbatim / clean reference derivations from one token list |
| `generator.py` | Deterministic synthetic bundles: fictional Meridian contract data, 12 filler-bearing templates, seeded per-system behaviour (over-cleaning, under-cleaning, drift, swaps); compliant flavour + mixed flavour with planted failures; JSON serialiser/loader |
| `validation.py` | Structural validation only: fields, duplicates, coverage, timestamp order, lexicon consistency — reports issues, never judges quality |
| `scoring.py` | Per-output compliance (verbatim retention / clean removal), token-level filler rates, aligned timestamp drift + breach rate, speaker swaps, background WER |
| `matrix.py` | The compliance matrix (always produced, cells flagged vs the floor) and the full report assembly |
| `cli.py` | `generate` / `validate` / `matrix` / `report` / `check` (CI exit 0/1/2) / `demo` / `serve` (stdlib `http.server` on 127.0.0.1: `POST /validate`, `POST /matrix`, `POST /report`, `GET /report`, `GET /health`) |
| `demo.py` | End-to-end narrative with asserts, led by the matrix: determinism, structural validity of the failing bundle, below-floor findings, compliant control, check exit codes (1 mixed by design, 0 compliant, 2 missing file), live localhost serve round-trip |
| `fixtures/` | Both seeded bundles (`mixed_bundle.json`, `compliant_bundle.json`: 48 truth rows, 192 outputs each) with pinned hashes |

## Evals

`python3 evals/run_evals.py` → **14/14 golden evals**, report committed at `evals/eval_report.json` (md5 `a1abedfaec71b8fa9ba1cdfa76d048dd`, byte-identical across 3 verified runs):

- **E1** generator determinism — both bundle flavours pinned by md5 (mixed `2d4c216c27e55389d390221a370ffa16`, compliant `cd425f552908d268d24d17d6a2c797d6`)
- **E2** counts pinned (48 truth rows, 192 outputs, both flavours)
- **E3** structural validation pinned — both flavours validate with no issues (the mixed bundle's failures are matrix findings, not structure)
- **E4** headline cell pinned — ClearCast/verbatim: compliance 47.92% (23/48), retention 50.00%, drift breach 33.93%, swaps 10.42%, background WER 6.36%, below floor
- **E5** below-floor flags pinned (mixed: exactly `ClearCast/verbatim`; compliant: none)
- **E6** compliant matrix pinned (all 4 cells at 100% compliance, background WER 0.00%)
- **E7** EchoScribe cells pinned (verbatim 95.83%, 46/48, zero drift breaches; clean 93.75%)
- **E8** hand-computed verbatim scoring (one of two fillers dropped → non-compliant, retention 0.5, drift 0.0333s, speaker swapped, background WER 0.25)
- **E9** hand-computed clean scoring (all fillers removed → compliant, removal 1.0)
- **E10** background WER hand-computed (substitution 1/3, deletion 1/4)
- **E11** CLI `check` exit codes 1 / 0 / 2 (the seeded 1 is the below-floor finding, by design)
- **E12** serve round-trip matches local matrix + report exactly
- **E13** bundled fixtures pinned (identical matrices to the generated bundles)
- **E14** no-refusal pinned (mixed report carries the full matrix + headline; the string REFUSED appears nowhere)

Unit tests: `python3 -m unittest discover -s tests` → **37 hermetic tests**, including a no-network enforcement test (sockets stubbed), hand-computed compliance/drift fixtures, multiplicity counting for repeated fillers, lexicon-consistency and coverage validation, CLI exit codes, and serve-independent pipeline checks.

## Scope and honest limits

- **One filler per utterance, five filler types.** The synthetic templates each carry exactly one filler from a five-word closed lexicon, so per-output compliance and token-level rates coincide numerically in the seeded bundles (they are computed separately, and the unit tests separate them on hand-built multi-filler rows). Real disfluency is richer: repetitions, restarts, false starts, and fillers like "like" that are only sometimes fillers. A production version needs annotated disfluency spans, not a lexicon.
- **Compliance is all-or-nothing per output.** One dropped filler fails a verbatim output outright. That is the contract as declared here — it makes the headline strict and legible — but a graded variant (retention thresholds per output) is a legitimate alternative contract, and the token-level rates are reported precisely so a reader can apply it.
- **Drift alignment is greedy, not optimal.** Output words are matched to reference tokens greedily in order; substitutions can misalign the words after them. With the seeded substitution rate this is negligible; on real ASR output a proper alignment (or timestamp interpolation) would be needed.
- **Synthetic system behaviour is a caricature.** Filler drops, drift and swaps are seeded independent coin flips at per-system rates chosen so the matrix has something to resolve. Real systems fail correlatedly — a cleaning post-processor drops *every* filler or none — which would make real cells more extreme, not less.
- **No audio, no language identification, no diarization scoring.** Speaker handling is label comparison only (swapped or not); there is no diarization error rate, and language-ID errors are out of scope entirely — the kit is about mode promises on declared text.
- **The API is a demo surface.** It binds 127.0.0.1 only, holds its bundle in memory, and resets on restart.

## Why this project

It takes the author's target craft — forward-deployed evaluation work with customers — and measures the promise transcription vendors actually make in 2026: not "our WER is low" but "ask for verbatim and you get verbatim". The kit's discipline is in what it refuses to do: it will not headline a fluency number for a mode question, will not hide a failing cell behind a gate, and will not claim a signal it does not measure. Declare the mode contract, validate the structure, report the matrix — every cell, passing and failing alike.
