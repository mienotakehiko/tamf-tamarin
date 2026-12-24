# Settings of the runs

## Command lines

State ablation and heuristic experiment, with `H` for the ranking:

```
tamarin-prover --diff --prove --heuristic=H --stop-on-trace=dfs \
    --derivcheck-timeout=30 MODEL.spthy +RTS -N2 -RTS
```

These runs set no heap limit.

Bounded runs on single lemmas:

```
tamarin-prover --prove=LEMMA --heuristic=s --derivcheck-timeout=30 \
    THEORY.spthy +RTS -N1 -M40G -c20 -RTS
```

`-M40G` sets the heap limit of the GHC runtime to 40 GiB. The peak resident
set size of the process can exceed this value.

## Rankings

The Tamarin manual defines the rankings in its section on heuristics
(https://tamarin-prover.com/manual/). In short:

| Letter | Meaning according to the manual | Used |
|---|---|---|
| `s` | the default ranking, delays premises that are loop breakers | yes |
| `S` | as `s`, without the delay of loop breakers | yes |
| `c` | solves constraints in the order in which they occur | yes |
| `C` | as `c`, without the delay of loop breakers | yes |
| `p` | ranking for models from the SAPIC front end | planned, rejected by Tamarin 1.12.0 for the benchmark |
| `i`, `I` | rankings for injective stateful protocols | no |
| `o`, `O` | pass the constraints to an oracle program | only in the experiment on the oracle |

The command line of a run overrides a `heuristic=` attribute of a lemma.

## What the driver of the heuristic experiment records

`scripts/run_battery.sh` writes the time, the host name, the versions of
Tamarin and Maude, the kernel, the number of cores and the memory of the host
to `battery.log`. It reads the peak resident set size and the wall clock time
of every run from `/usr/bin/time -v`.

## Consistency between the two experiments on the benchmark

The cell of variant C under `s` at 300 s occurs in both experiments. Its
median is 71.68 s in the state ablation and 58.40 s in the heuristic
experiment. The outcomes agree. The manuscript reports the difference as
variation between two sessions on the same host.
