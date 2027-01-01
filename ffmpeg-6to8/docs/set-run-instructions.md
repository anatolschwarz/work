# Set run instructions — template

The user's instructions for running a set of samples end to end. Fill in the set name and the rows for each run.

**`<SET>`: rows `<FROM>`-`<TO>` of `<CSV>`, end to end, on all 3 dev pods**

## Run

1. Convert with ff6 and ff8 over the 3 pods, directly into the set's folder.
2. Compare prod vs ff6 first. There should be no differences. Explain every one, and stop if the setup is wrong.
3. Compare ff6 vs ff8 and prod vs ff8.
4. Inquire into every failure and regression.
5. Write the report and update the findings.
6. All compare output and reports go directly into the set's folder.
7. Go from step to step without asking. Code and CSV stay frozen.

## Verdicts

8. `Success` / `Failure` comes only from the original setup: samples CSV, Kaltura code and harness code.
9. All metrics count: VMAF, bitrate, dimensions, durations and so on. CPU counts only in ff6 vs ff8.
10. Claude's own tests never change a verdict. A sample that failed because of a compare bug stays FAILED, with a note that it was
    solved.

## Report and findings

11. Results of Claude's own tests go into a separate note or column. Insights from them can be added as recommendations.
12. A note must actually explain the failure.
13. List the regressions (ff8 worse than ff6) and the advantages (ff8 better than ff6).
14. The reference is what Kaltura does today. A difference from it is a "behaviour change that might lead to possible regression",
    even if ff8 is technically right.
15. Include sample entry and flavor ids.
16. SOLVED means fully solved, with no "except".
17. No references to past states that no one will understand later.
18. All known issues go into `docs/ff6to8-issues-and-actions.md`.
19. No BS, no lies, no oversmarting. If something is not known, say so.
