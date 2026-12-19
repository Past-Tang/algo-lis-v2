# algo-lis-v2

[![Bounty](https://make.fun/badge/u-namduong-dev1809-lis-blitz-fastest-longest-4ca92bd3.svg)](https://make.fun/bounty/u-namduong-dev1809-lis-blitz-fastest-longest-4ca92bd3)
[![Rank](https://make.fun/badge/u-namduong-dev1809-lis-blitz-fastest-longest-4ca92bd3/Past-Tang/algo-lis-v2/rank.svg)](https://make.fun/bounty/u-namduong-dev1809-lis-blitz-fastest-longest-4ca92bd3)
[![Reward](https://make.fun/badge/u-namduong-dev1809-lis-blitz-fastest-longest-4ca92bd3/Past-Tang/algo-lis-v2/reward.svg)](https://make.fun/bounty/u-namduong-dev1809-lis-blitz-fastest-longest-4ca92bd3)

Exact longest strictly increasing subsequence (LIS) length solver in pure Python 3.13 standard library for [LIS Blitz: Fastest Longest Increasing Subsequence in Python](https://make.fun/bounty/u-namduong-dev1809-lis-blitz-fastest-longest-4ca92bd3).

## Architecture & Optimizations

- **Zero `.py` stdlib import cold-start**: imports only built-in C modules (`gc`, `_io`, `_bisect`, `posix`/`nt`), removing `os` module startup CPU across every per-file container run.
- **L2-cache `32 KB` chunked token streaming**: splits long sequence lines along space boundaries in `32 KB` chunks (`~4,000` tokens per chunk) so temporary `PyBytesObject` allocations stay hot in L2 cache and reuse small-object arenas rather than faulting multi-megabyte token lists.
- **Hybrid branchless `try/except` + 3-register patience sorting**: scans non-increasing prefixes in one comparison per item, runs zero-branch `tails[bisect_left(tails, x)] = x` inside low-growth chunks, and switches automatically to `last` / `prev_last` / `first` register-guarded patience sorting on rising or nearly sorted runs without exception storms.
- **Zero-deallocation fast exit**: disables cyclic GC and exits via `_os._exit(0)` immediately after writing raw output bytes to bypass interpreter teardown.

## License

MIT (`SPDX-License-Identifier: MIT`). See [LICENSE](LICENSE).
