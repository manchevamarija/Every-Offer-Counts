# Medallion SQL and LightRAG | CIIT 2027

Private release candidate for the v10 manuscript (analysis package 10.0.1). Both authors must approve distribution and licensing. No public release or open-source licence is implied.

## Reproduce offline

Use Python 3.10 or later. Tested locally on Windows with Python 3.12. Linux and macOS are CI targets, not locally verified platforms. No pip packages, network, credentials or GPU are required. From the extracted repository root run

    python verify.py
    python reproduce.py

On Linux or macOS use python3 if needed. Expect PASS. The second command overwrites generated files under outputs/. Only use outputs from a successful run. The verification script checks SHA-256 hashes, runs the analysis in a temporary directory, compares all output files against the reference outputs and checks that a changed answer is detected.

## Version and portability

The v10 manuscript retains the v9 results covered by this package. The frozen data are byte-identical to the v9 release candidate. This version writes SVG using LF on every platform. SHA256SUMS and generated-output checks normalize CRLF to LF only for SVG. All other files, including CSV, are verified byte for byte. Preserve .gitattributes when importing the repository. Run python test_portability.py to exercise both line endings and tamper detection. GitHub Actions will run the checks on Windows, Ubuntu and macOS if enabled after upload.

## Results

| Run | SQL | Naive | Mix |
|---|---:|---:|---:|
| GPT-5.4 mini | 46 | 9 | 8 |
| Matched Gemma | 17 | 1 | 0 |
| Main Gemma | 44 | 13 | 17 |
| Main with earlier references | 37 | 12 | 15 |
| Main on 48 stable questions | 31 | 11 | 14 |
| Later ten (post hoc) | 4 | 4 | 3 |

Denominator 71 unless indicated. SQL received more tuning on the evaluation questions. Its attributes and the computed key share source facts. The later ten are exploratory. Neither sample establishes transfer to new retailers.

## Files and interpretation

- data/questions.json contains IDs, type, family, tolerance, current and earlier keys and interpretation flags. The seven changed IDs come from the reference history. The two keys do not constitute independent human assessments.
- answers*.json and reader_experiment_answers.json contain normalized predictions and flags only. Store and offer IDs are pseudonyms. Group keys and offer sets must match completely. Ties are unordered within ranks. The primary rule rejects numeric zero with absent status.
- first denotes GPT-5.4 mini, gemma_first the matched Gemma run and main the later Gemma run. Table I is configuration metadata. The analysis exports Tables II to V, per-question scores and Figure 2 as SVG. Table III gives paired percentage-point differences, Newcombe intervals, two-sided exact McNemar p, Holm correction for the three main pairs and exact family sign flips. Sensitivity p values are unadjusted.
- model_runs.csv, sql_planning_calls.csv and prompt_tokens.csv support Table V. Reused replies are excluded from timings. Matched Mix reader timing excludes keyword extraction. Main tokens include all calls. Unbilled does not mean zero resource cost.
- reader.csv compares trimmed input A with reconstructed input B. Primary scores answer content even with invalid citations. The stricter check rejects citation errors. The third rule accepts zero with absent status. These are separate checks.
- audit_counts.csv contains sorted counts without participant IDs or comments for 19 cases. It recounts agreement, not independent truth. later.json contains only per-question exact-match flags from the ten later questions. The older Silver and schema checks use stored replay flags.
- Derived inputs and the scoring routines come from the internal 3.1.6 reproduction archive. Later flags were calculated separately from the stored Gemma outputs and the H01-H10 key using the project scorer. The snapshot is not a new experiment.

## Boundaries

No page text, raw model responses, question wording, contact information or participant narratives are included. Prices and patterns may still allow linkage. Review permissions before sharing. This package does not rebuild extraction, indexing, retrieval or inference, validate annotations, or reproduce every supplementary diagnostic, exploratory run or reference extraction claim. Reproducing counts does not establish an independent gold standard.
