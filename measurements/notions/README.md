# Table 19 • five symbolic benchmarks

[Initial runs](runs.tsv) · [Recomputed table](table19.tsv) · [Repeat observations](repeats.tsv) · [Repeat means and CVs](repeat_summary.tsv) · [Source map](../../docs/notions_sources.tsv)

## Reproduce the numbers

From the root of this candidate, run the following offline check. Python 3.10 or later with the standard library is sufficient. The second command exports a fresh copy of the four ledgers to a new directory. No prover is launched.

~~~bash
python3 scripts/check_notions.py
python3 scripts/check_notions.py --export work/table19-review
~~~

The author may add --archive-dir followed by the path to the private archives directory. That check compares the five inputs and 230 selected members to the normalized public copies. All three standalone JSON files duplicate ZIP entries. The source map gives original and distributed digests. The only byte substitutions in source members are the original package prefix with ./ and generic results and home prefixes with RESULT_ROOT and LOCAL_HOME. The methods directory contains historical scripts as readable text. Keep any new runs separate.

## What is counted

| Series | Observations | Evidence and interpretation |
|---|---:|---|
| Initial proof commands | 20 | One invocation per cell. Logs, timing, input path and selected lemma names agree. All 60 named results say verified. |
| Parse checks | 20 | Separate commands without --prove. Excluded from Table 19. |
| Timing repeats | 40 | Two elapsed times per cell from the performance counter in rev033_timing_repeats. |
| Memory and status repeats | 60 | Three RSS observations per cell. Recorded units are KiB divided by 1024, hence MiB. No usable times in this series. |

The original inputs are under review_round2. The historical condition full_tamf is called full in runs.tsv. The raw and state-only commands omit a ranking flag. The two oracle conditions use --heuristic=O and a notion-specific wrapper in oracles/ with common_oracle.py. The top-level repository oracle is a different file. The three matched call delimiters account for 52 oracle-only and 51 full calls. Each stderr.log and time.log pair has identical bytes and represents one stream. Initial elapsed times come from the GNU time footer. The input manifest, parsed records and version block agree on the association, but no execution-time model or oracle hash is available. The digests here identify the received files. The initial Tamarin 1.12.0 build identified its Git revision as modified. Maude was 3.4, the outer limit was 3,600 s and host details remain unknown.

Logical LOC omits blank lines and full-line // comments after trimming. Report 100 × (raw LOC − state-only LOC) / raw LOC. Use a unified diff of physical lines with three context lines for additions, deletions and hunk counts. This reproduces the archived rev036 JSON. The original diff generator itself is not in the intake.

The timing collector rounds elapsed seconds to three decimals. Calculate each pair's population standard deviation divided by its mean, multiply by 100 and round the resulting coefficient to two decimals. Average the five row coefficients by condition. Displayed means average the five rounded pair means. Use Python float rounding as in the original script. The initial times and the RSS series do not enter this calculation.

The original memory collector did not recover elapsed times. Empty lists, null means and default standard deviations of zero do not imply zero execution times. Its regular expression can capture the suffix after the last colon, which the time parser does not accept. Both follow-up scripts classified statuses by substring. Their JSON reports preserve observations but lack the per-process streams and exit codes required to verify individual lemma verdicts. Only the initial series supports the 60 named results. No inference about general cryptographic security follows from these specific models.
