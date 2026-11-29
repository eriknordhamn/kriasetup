# Firmware test plan: v1.04 vs v1.05 (PYNQ buffer allocation)

**Status:** done 2026-11-29. v1.05 passes on Ubuntu 22.04 (same as v1.04) and was validated;
Image A (v1.05) is now the active firmware, v1.04 stays in B as a fallback. Result under Phase 2.
Next firmware question, if ever needed: v1.06 (EDF), same procedure. Note that the next
`bootfw_update -i` now writes to B and overwrites v1.04.

Goal: find out whether the SDT build flow (first used in v1.05) is what breaks PYNQ buffer
allocation, and keep a known-good reference for later comparisons.

## Tools (in this repo)
| File | What it does |
|---|---|
| `tools/alloc_test.py` | Loads the step 05 overlay, allocates 1 MB … 768 MB buffers (one at a time), checks a write/read pattern, prints the exact exception on failure and the largest buffer that worked. `ALLOC TEST PASS` = 1 MB and 16 MB work |
| `tools/run_pynq.sh` | PYNQ environment wrapper (copy of `kr260intro/sw/run_pynq.sh`). Uses sudo itself |
| `tools/fw_snapshot.sh <label>` | Collects `bootfw_status`, `uname`, cmdline, CMA, `zocl`, overlays, `dmesg` lines, a device-tree dump, the allocation test and step 05 into `references/fw-tests/<label>/` |

Run the allocation test on its own with `tools/run_pynq.sh tools/alloc_test.py`.

## Phase 0: v1.04 reference (do this first, before flashing anything)
```sh
sudo apt install device-tree-compiler    # once, for the DT dump
tools/fw_snapshot.sh v1.04
```
Expect: `Last Booted Image: Image B`, `ALLOC TEST PASS`, `Step 05 PASS`.
Commit `references/fw-tests/v1.04/`.

**Result (2026-11-29):** all as expected. `Last Booted Image: Image B` (v1.04), `ALLOC TEST PASS`,
`Step 05 PASS` (all 11 cases).
- Kernel 5.15.0-1080, `cma=1000M`, CMA reserved at `0x35c00000`; `zocl` loaded, overlays
  `k26-starter-kits_image_1` and `pynq`.
- Buffers of 1–256 MB allocate and pass the write/read check; **512 MB fails**
  (`RuntimeError: Allocate failed: 4294967295`, i.e. -1). Largest buffer: 256 MB.
- `CmaFree` read only 80 MB before the test, yet 256 MB still allocated, and it was 665 MB
  afterwards. `CmaFree` doesn't count CMA pages that hold movable data (page cache, user
  memory); the kernel moves those out when a contiguous buffer is requested. A low `CmaFree` is
  not a hard limit. 512 MB probably fails because pages that can't be moved (e.g. the GNOME
  framebuffers, `docs/cma.md`) are scattered across the pool.
- Step 05's DMA ceiling is 26 bits (64 MB per transfer), so the 512 MB limit doesn't affect it.
- `dt.dts` begins with the `==` header line and two `dtc` warnings (stderr). Ignore them when
  diffing.

Compare a later firmware against these numbers: passing means at least 256 MB.

## Phase 1: v1.05 trial boot in slot A (needs the user's go-ahead)
The repo rules require explicit approval for `bootfw_update -i`. Flashing writes to **A**
(overwrites v1.08); v1.04 in B is not touched.

1. Download `K26-BootFW-v1.05.bin` (K26, KV260/KR260) from the boot FW table on AMD's Kria wiki
   (see `references/` PDF). Check the checksum if one is published.
2. ```sh
   sudo xmutil bootfw_status            # must show Requested/Last Booted: Image B
   sudo xmutil bootfw_update -i ~/Downloads/K26-BootFW-v1.05.bin   # should report Image A
   sudo xmutil bootfw_status            # Requested: Image A
   sudo reboot
   ```
3. After it boots, **don't run `bootfw_update -v` yet**. Unvalidated, the board falls back to B
   on the next reboot, so the test costs nothing.
   ```sh
   tools/fw_snapshot.sh v1.05
   ```
4. If it doesn't boot at all: power-cycle and it falls back to B. Record that as the result.

## Phase 2: compare
```sh
cd references/fw-tests
diff v1.04/cmdline.txt v1.05/cmdline.txt
diff v1.04/cma.txt     v1.05/cma.txt
diff v1.04/dt.dts      v1.05/dt.dts | less    # reserved-memory, chosen, PL / zocl nodes
grep -h -e "ALLOC TEST" -e Largest -e FAIL -e "Step 05" v1.0*/alloc_test.txt v1.0*/step05.txt
```
Reading it:
- v1.05 **passes**: SDT and the 2025.1 update are fine. Suspect EDF (v1.06) or flat images
  (v1.07+); v1.06 is the next test, same procedure.
- v1.05 **fails**: the cause is SDT or the 2025.1 update. The DT and cmdline diffs should show
  what changed.

**Result (2026-11-29): v1.05 passes.** Booted Image A `k26-smk-sdt-v1.05-20250912165210`.
- `ALLOC TEST PASS`, all sizes 1–768 MB ok (v1.04: 256 MB, 512 MB failed). `Step 05 PASS`.
- cmdline, CMA (1000 MB), modules, overlays identical; `zocl` 2.13.479 loads.
- `dt.dts`: only `u-boot,version` (`2024.01` → `2025.01-g95ca2579c337`) and the initrd addresses differ.
- The larger buffer is most likely boot-to-boot CMA fragmentation (513 MB `CmaFree` before the test
  vs 80 MB on v1.04), not the firmware. Conclusion: at least as good as v1.04.
- So SDT and the 2025.1 update don't break PYNQ; v1.08's failure comes from EDF (v1.06) or the
  flat images (v1.07+).
- Validated with `bootfw_update -v`; status before/after in `docs/changelog.md`.

## Phase 3: back to v1.04
- v1.05 not validated: `sudo reboot` → boots B again. Check with `sudo xmutil bootfw_status`.
- If it was validated or still boots A: use the recovery tool (`docs/firmware-updates.md`), then
  **Requested Boot Image → Image B → Configure**. The PC needs 100 Mbps forced.

## Afterwards
Record the result in `docs/changelog.md` (before/after `bootfw_status`) and
`docs/firmware-updates.md`, set this file's status, commit `references/fw-tests/`, and remove
the "Open task" pointer from `CLAUDE.md` once done.
