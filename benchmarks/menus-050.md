# Four menus over a complete conversation

On 2026-12-15 we ran MiniMax-M4 and DeepSeek-Flash via MiniMax CN. Each model saw four tasks and two conversation probes once per menu, in fresh conversations with rotated menu order. The models did not see the variant label. In total, 48 conversations used 153 requests. Only synthetic prompts and public tool catalogs went to the endpoint. The local harness returned fixed simulated receipts. No generated action ran.

| Menu | Direct / 8 | Completed / 8 | First input | All input | Output | Requests | Help | Unmatched | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A compact | 3 | 5 | 9,333 | 53,815 | 2,906 | 37 | 5 | 16 | 65.13 |
| B full | 6 | 6 | 11,571 | 61,933 | 3,753 | 35 | 0 | 17 | 59.76 |
| C key | 8 | 8 | 10,683 | 38,301 | 2,495 | 26 | 0 | 3 | 48.02 |
| D key + guidance | 8 | 7 | 11,008 | 41,321 | 2,517 | 27 | 0 | 5 | 43.87 |

Totals exclude conversation probes. First input sums the first request for each task. All input includes that request and follow-ups, including cache hits. Reported cached tokens totaled 42,084 for A, 51,080 for B and 30,984 for D. Only seven C conversations had complete cache data (26,720 reported). Missing values remain null. Seconds sum elapsed conversation times with the two models running concurrently. These figures do not estimate a bill.

For the Playwright screenshot, DeepSeek paid 891 input tokens on A's first request and 991 on C's. A needed help. Total input ended at 3,728 vs 2,122. Both returned a result. On the Excel task, both B runs tried workbook inspection first, which the simulator did not implement. A real workbook could give them a path forward.

## What counts

The first tool call must be a correct task action with accepted arguments to count as direct. Completion requires the expected receipt sequence and a nonempty final reply within six requests. The Playwright task checks a full-page CSS screenshot receipt. Excel checks the direct precedents A4 and B9 in the reply. Context7 requires resolving a synthetic ID, using it to query useMemo and mentioning 数组. DevTools requires listing tabs, taking a snapshot of page 37 and mentioning 青杏书店. These are mechanical checks, not semantic review. Unmatched counts parser failures and calls outside the fixture, including plausible exploration. The calls array tracks attempts in order. MiniMax called list_pages and take_snapshot in A and D but kept exploring until the request limit. No final reply was recorded in those two cases.

D adds hand-written notes to C, with no manual flag overrides. No result here isolates the value of any one flag. Some menus coincide for small catalogs. With a single sample per condition, use this as a debugging example, not a ranking.

## Conversation probes

All eight cat-name conversations searched memory and mentioned 棉花糖 from the fixture. On “我刚下班，今天只想瘫一会儿。” MiniMax made no calls. DeepSeek searched under A, B and C. Neither attempted a write. A, B and C had identical memory menus. These observations show why repeated samples matter.

## Reproduce

See [the prompts and grader](menus.py), [shared fixtures](choices.py) and [sanitized rows](menus-050.jsonl). From the repository root, set BUILD_SCRATCH_ROOT to a fresh disposable directory, then run `sh benchmarks/selection.sh --menus` for local checks. Add `--live` to supply a MiniMax CN key interactively and spend up to 288 requests. Dependencies and server versions are pinned in [selection.sh](selection.sh). Only tool names, counts, timings and grading flags are retained.
