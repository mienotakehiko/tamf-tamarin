# Text for author review

These proposed edits are based on the recovered archives. Reconcile the remaining experiments before using the text in the manuscript or cover letter.

## Abstract, Table 17 and Section 7.5

Across the five model variants, Tamarin reported the selected helper lemma as verified in all 90 trials. The baseline accounts for 18 trials and the four single edits account for 72. In every trial, the derivation check reached its 30 s limit and Tamarin reported a wellformedness warning. In five separate diagnostic runs, one on each of the same theories, the derivation check also reached its 180 s limit. All five processes returned zero within the outer 300 s budget and reported a wellformedness warning. The diagnostics used Tamarin 1.12.0 with four runtime capabilities and did not request a proof. The five diagnostics are excluded from the count of 90. The warnings do not establish the underlying cause.

## Section 4.2

The records for Tables 6–8, 17 and 18 identify Maude 3.5.1. The original Table 19 records show Maude 3.4 with a Tamarin 1.12.0 build marked as modified. Its host and local changes could not be established. The command line set an outer limit of 3,600 s for each of the 20 initial runs. The helper regression comprised 60 trials with Tamarin 1.12.0 and 30 trials with Tamarin 1.10.0. The older release warned that it did not support this Maude version. The PL-1 driver recorded elapsed time with a monotonic clock. The four-budget launcher measured elapsed time from two system clock readings. The heuristic battery recorded the launcher wall time separately from GNU time. Both used GNU time for peak RSS. The bounded security runs used GNU time. The July sessions used different WSL memory allocations.

## Section 5

In Table 6, replace 2.19 with **2.18 GiB** for variant B at 120 s. The unrounded median is 2,291,120 KiB. This correction changes no outcome.

All 24 valid runs logged the start and end of derivation checks. Only the three verified runs emitted a diffLemma block on standard output. The logs do not distinguish precomputation from proof search in the timed-out runs.

The outer command for A returned timeout status after 615.6 s. The two preserved stderr captures end at different points, so that time bounds the observed command rather than all descendant activity. The two limited precomputation runs used A and D. The latter included priority. The comparison therefore changes two factors. Table 8 can report the maximum live data observed up to termination and the captured GC fraction for the remaining seven trials. Use the values and distinctions in [the audit](benchmark_audit.md).

## Section 6.2

A historical source-assisted classification and the restored audit agreed on 191 of 192 decisions. Their mean per-rule Cohen's kappa was 0.962. A helper automated part of the classification. The decision trace also records differences in the rationale for some matching marks. This comparison measures agreement between the two recorded outputs. It does not establish agreement between independent reviewers.

## Section 7.6

The P2-K timing records identify the security theories by path. The M-A1 preparation log records the hashes of the files at these paths. Expanding lemmas/all.m4 with -DPDK and -DBASIC and applying the upstream whitespace and identifier substitutions reproduces both M-A1 hashes. The original P2-K manifests do not record a model hash for each run. For draft 21 the archived static check compares all 54 rule action blocks, 63 lemma names and the text of the two selected lemmas. Both variants contain 26 wrapped client-state terms.

Of 32 runs in Table 18, 28 report verification of the selected lemma under the earlier reuse assumptions. All 28 report a derivation check timeout and a wellformedness warning. The four remaining processes exhausted the 40 GiB heap and exited with status 251. These runs leave the corresponding goals open.

## Section 8 and Table 19

Suggested caption addition. Times are GNU time wall seconds from one initial invocation per cell. LOC excludes blank and full-line // comments. Changed lines count physical additions and deletions in the raw-to-state-only model diff.

Suggested text. All 20 runs reported all three selected all-traces lemmas as verified. These results are specific to the symbolic models and selected lemmas. Initial raw and state-only wall times were below one second. In a separate series, we timed two further invocations per cell with a monotonic performance counter. We divided the population standard deviation of each pair by its mean, expressed this ratio as a percentage, and averaged the five coefficients per condition. The averages were 27.51% for raw and 20.12% for state only. Five of those twenty additional timings exceeded one second. With two observations per cell and a possible run-order effect, we draw no speed comparison between those conditions.

In the initial series, the oracle-only to raw time ratios ranged from 13.45 to 40.37. Full to state-only ratios ranged from 11.86 to 26.71. The corresponding logs contain 52 and 51 external oracle calls. All five models also verified the selected lemmas without the external oracle. The measurements do not separate process-launch costs from changes in proof search.

## Consistency checks before submission

Limit the account to the observed symbolic obligations. Distinguish the archived suite from adaptive IND-CCA2. The initial commands without the oracle omit --heuristic. Check any global claim about a fixed ranking, a single WSL host, one Maude version or a universal timing method. Keep the three RSS/status observations per cell separate from the two timing repeats. Repeat statuses are labels from a substring collector. The repeat JSONs provide no individual proof streams or exit codes. Review the abstract, Tables 5, 19 and 20 F8, Section 4.2 and the conclusion together. These are suggested changes only.
