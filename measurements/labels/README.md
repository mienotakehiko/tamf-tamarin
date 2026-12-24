# Historical classification

The July v2 source-assisted classification is preserved in labels.csv and decision_trace.csv. The helper automated some decisions. The original kappa_report.json has redacted local paths. The R1 trace sometimes mentions a missing state carrier while the restored regex matches a word in a comment. Matching bits do not establish identical decision criteria. The preserved table agrees with the restored audit on 191 of 192 decisions. The only differing bit is R3 in tests/reachability.m4. The historical label is positive.

Use `python3 scripts/check_records.py` for the 48-file join and kappa check. A second classification has not been obtained. For that exercise send only the two files in next14/B1/for_reviewer, keeping this directory and the original protocol out of the reviewer's package.
