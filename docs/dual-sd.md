# Two SD cards: Ubuntu 22.04 Desktop and Ubuntu 24.04 Server

**Status:** plan. The 24.04 card isn't set up yet.

## How it fits together
- The boot firmware (`BOOT.BIN`) is in QSPI on the SOM and is **shared** by every card.
- Each SD card is a complete, independent OS, including its own `/boot/firmware` (boot script,
  `cma=` value, kernel, device tree). Settings and installed workarounds don't carry over.
- Swapping cards switches OS, as long as one firmware suits both. Whether v1.05 runs 24.04 is
  **not known yet**: test it before relying on this setup.

## Firmware: v1.05 (Image A) active, validated 2026-11-29
| OS | AMD's requirement (wiki snapshot in `references/`) | v1.05 |
|---|---|---|
| Ubuntu Desktop 22.04 | 2022.1 or later, except 1.04 (DP on first boot only) | Proven here, including PYNQ (`docs/fw-test-plan.md`, 2026-11-29) |
| Ubuntu Server 24.04 | 1.02 or later | Qualifies on paper; not yet tested here |

v1.04 stays in Image B as a fallback (also proven with PYNQ on 22.04).

v1.08 also qualifies for 24.04 but breaks PYNQ on 22.04, so it isn't a common choice.
Different firmware per slot (A/B) is possible but impractical: every card swap would need the
recovery tool and the desktop PC (`docs/firmware-updates.md`).

## What "Server" means for 24.04
AMD provides only a **server** image for 24.04 on Kria (no Desktop image).
- **Interface:** no GUI. You get a text login on the serial console or DisplayPort, and work
  over **SSH**. Your workflow (bitstream, PYNQ scripts, Jupyter in a browser on the PC) doesn't
  need a desktop.
- **Underneath:** full Ubuntu (`apt`, Python, services) with a newer Xilinx kernel than
  22.04's 5.15.
- **Adding a desktop:** `sudo apt install ubuntu-desktop-minimal` is possible, but neither
  AMD nor Canonical tests it on Kria. Expect display and GPU rough edges.
- **Workarounds:** `dp-wake-fix` and the GNOME idle settings don't apply.
- **CMA:** expected to have much more free CMA without GNOME on DisplayPort (`docs/cma.md`).
  Not measured.

## Open questions before setting up the 24.04 card
- [ ] Does Kria-PYNQ support Ubuntu 24.04? Check the `Xilinx/Kria-PYNQ` README first.
- [ ] Boot the 24.04 card on v1.05 and record `uname -r`, `/proc/cmdline` and the CMA numbers.
- [ ] Run `tools/alloc_test.py` and `kr260intro` step 05 there (if PYNQ installs).
