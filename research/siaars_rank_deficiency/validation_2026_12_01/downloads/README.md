# SIAARS research downloads | December 1, 2026

| Download | Size | What it contains |
|---|---:|---|
| [SIAARS_December_Research_Evidence.zip](SIAARS_December_Research_Evidence.zip) | 105,300 bytes | Per-case timing tables, new public-corpus structural profiles, arithmetic-screen observations, replay code, and recorded release and interactive-lab results. |
| [SIAARS_Holdout_Scoring_Kit.zip](SIAARS_Holdout_Scoring_Kit.zip) | 17,800 bytes | Proposed external holdout policy, a three-arm scorer, synthetic examples and ten regression tests. |

The evidence archive distinguishes published end-to-end timings from fresh public-corpus structural timings. The scorer contains four toy cases with invented timings. The independent blinded trial is pending.

## Verify and use

Download both archives and [SHA256SUMS.txt](SHA256SUMS.txt) to one folder. On Linux run `sha256sum -c SHA256SUMS.txt`. In Windows PowerShell run `Get-FileHash -Algorithm SHA256 *.zip` and compare the two hashes to the supplied list. Extract each ZIP to its own folder and start with its README.

Both archives were checked after extraction. The packaged scorer passed all ten tests and regenerated its expected synthetic report. The public research replay rebuilt the route timing table, checked witnesses in the pinned interactive lab, and reproduced all six public-release command outputs, with text line endings normalized for comparison. The evidence archive also includes a complete SHA-256 file inventory.

Source revisions and reproduction commands appear in each package.
