# Independent review of 48 KEMTLS source files

Please read each source file and mark four features of its text. A mark identifies something to inspect. It says nothing about the security of the protocol.

## Before you begin

Work independently. If you have already seen another assessment, a paper containing the results, a list of disagreements or the classifier output, tell the coordinator before starting. Do not read the study repository or use an automated classifier, a language model or another reviewer to choose your answers. A plain text editor with line numbers and ordinary text search is fine.

Use a fresh folder to retrieve the original, unmodified sources. From a shell with Git, run the following commands.

```bash
git clone --no-checkout https://github.com/kemtls/KEMTLS-TLS13Tamarin.git review-source
cd review-source
git -c core.autocrlf=false checkout --detach 627744491482c497f853f69681dc67135ffa5e30
git rev-parse HEAD
git status --porcelain
```

The first check should print the complete commit shown above. The second should print nothing. Stop and contact the coordinator if either check fails. Read the files under `src/kemtls/`. Every path on the worksheet is relative to that directory. Read each file as written, including comments and m4 text. Do not expand macros, merge included files or run Tamarin.

## How to mark each rule

Read every file in full. For each of the four rules enter **1** if the condition holds and **0** otherwise. Case matters. Record only one value per rule per file, regardless of how often the feature occurs.

| Rule | Enter 1 when all the conditions in the row hold |
|---|---|
| R1 | The file contains a whole word `Reveal`, `Corrupt`, `Compromise` or `Leak`, or an identifier consisting of `Attacker_` followed by at least one word character. The file contains no occurrence of the literal form `State_{…}` with braces. Count occurrences in comments. Letters, digits and underscores belong to words. |
| R2 | The file lies outside `lemmas/includes/`. It has a lemma declaration whose annotation is exactly `[reuse]` or `[use_induction]`. A list of several annotations does not qualify. |
| R3 | The file lies outside `lemmas/includes/`. A line declares a lemma as `lemma NAME:` with no bracket annotation. Apply the written criterion to declarations in the source, including declarations in templates. |
| R4 | A line declares a rule as `rule NAME:`. No line begins in the first column with `//` or `--` followed by optional whitespace and one of `Origin:`, `Derived-from:` or `Ported-from:`. No line starts with `include(` after optional indentation. |

When an interpretation is uncertain, choose your best reading and keep a separate note with the path, rule, line number and reasoning. Avoid copying source passages. Complete the worksheet before discussing any decisions.

## Return the completed worksheet

1. Make a copy of `blank.tsv` named `reviewer.tsv`. Keep the header, file paths and tab separators. Save as UTF-8 text.
2. Check all 48 paths once each and all 192 decision cells. Leave no blanks. Keep notes in a separate file.
3. Record the review date, the source commit, the tools used for reading and any exposure to earlier results. Use the reviewer ID provided by the coordinator.
4. Calculate `sha256sum reviewer.tsv` in the directory holding your completed file. Send the worksheet, its digest and any notes to the coordinator. Keep the original unchanged after submission.
