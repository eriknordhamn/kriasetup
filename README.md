# kriasetup

Fixes, setup notes and maintenance procedures for an AMD/Xilinx **Kria KR260** robotics starter kit
running Ubuntu 22.04 (kernel `xilinx-zynqmp`, GNOME on X11).

## Contents

| Doc | Topic |
|---|---|
| [docs/changelog.md](docs/changelog.md) | **Every change made to the board**: what, why, how to check it's still needed, how to remove it |
| [docs/display.md](docs/display.md) | DisplayPort: 1024x768 limit (single lane), no signal after screen blank |
| [docs/firmware-updates.md](docs/firmware-updates.md) | How boot firmware, OS boot files, kernel/packages and PL apps are updated |
| [docs/fw-test-plan.md](docs/fw-test-plan.md) | Done: v1.04 vs v1.05 firmware test for PYNQ buffer allocation (v1.05 passes, now active), with `tools/` scripts |
| [docs/dual-sd.md](docs/dual-sd.md) | Two SD cards (22.04 Desktop, 24.04 Server) on one firmware; what "Server" means |
| [docs/pynq.md](docs/pynq.md) | PYNQ vs Kria-PYNQ, versions (3.0.1 on 22.04, 4.0 for 24.04), options for the 24.04 card |
| [docs/cma.md](docs/cma.md) | CMA pool for PYNQ buffers: what uses it, how to enlarge it (`cma=` boot arg), why there is none on boot FW v1.08 |
| [references/Kria_SOMs_Starter_Kits-271126-155240.pdf](references/Kria_SOMs_Starter_Kits-271126-155240.pdf) | Snapshot of AMD's "Kria SOMs & Starter Kits" wiki page, 2026-11-27: boot FW versions, Ubuntu compatibility, QSPI map |

## Installed on the board

| What | Where | Why |
|---|---|---|
| `dp-wake-fix` user service | `~/.local/bin/dp-wake-fix`, `~/.config/systemd/user/dp-wake-fix.service` | Restores the picture after the screen blanks |
| Boot firmware v1.05 (QSPI Image A, validated 2026-11-29) | QSPI on the SOM; v1.04 in Image B as fallback | Passes PYNQ allocation on 22.04 and is listed by AMD for 24.04 (`docs/fw-test-plan.md`) |
| gsettings: idle suspend off | `org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type 'nothing'` | Avoid suspend and resume failures |

Copies of installed files are kept in `files/` (one folder per fix, each with an `install.sh`).
Reinstall after an OS reinstall, e.g. `files/dp-wake-fix/install.sh`.
If you edit an installed file on the board, copy it back into `files/` and commit.

## After a kernel or firmware update
1. Check `docs/changelog.md` → each workaround's "Is it still needed?" section.
2. Record the update in `docs/changelog.md`.
