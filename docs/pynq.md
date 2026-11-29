# PYNQ on the KR260 (Ubuntu 22.04 and 24.04)

**Status:** 22.04 card: Kria-PYNQ (PYNQ 3.0.1) installed and working on boot FW v1.05.
24.04 card: no PYNQ yet. Sources read 2026-11-29 (URLs below); nothing here is tested on 24.04.

## `pynq` vs Kria-PYNQ
`pynq` on PyPI is only the Python library. On PYNQ's own board images, everything around it is
already built in. On stock Kria Ubuntu, the **Kria-PYNQ** installer adds that:
- XRT and `zocl`, which `allocate()` and bitstream loading go through;
- a device-tree overlay that registers `zocl` (`pynq-dts/insert_dtbo.py`, run at every login);
- `XILINX_XRT=/usr` and a working `xclbinutil` on `PATH` (`/etc/profile.d/pynq_venv.sh`);
- a venv at `/usr/local/share/pynq-venv` with PYNQ built from source, and JupyterLab on :9090.

A plain `pip install pynq` on 22.04 failed for lack of exactly these pieces (`kr260intro`
STATUS.md, "PYNQ install on the KR260": no ARM wheel, `xf86drm.h`, `libxlnk_cma.h`).

## Why Kria-PYNQ exists, and why it lags
**On PYNQ's own boards** (PYNQ-Z2, ZCU104, …), PYNQ ships the **whole SD image**. PYNQ's build
system (`sdbuild`) takes an Ubuntu root filesystem, a Xilinx kernel and boot files, XRT, Python
and the library, and builds and tests them together. It's effectively a small distribution with
PYNQ preinstalled. "PYNQ 4.0 supports Ubuntu 24.04" means *those images* are now Noble-based.

**On Kria, Canonical and AMD own the OS** (the official Kria Ubuntu image), so PYNQ can't ship
its own image there. Kria-PYNQ is an *add-on* that retrofits what a PYNQ image would contain:
- **XRT matched to the kernel:** since PYNQ 3.0, `allocate()` and bitstream loading go through XRT
  and its kernel driver `zocl` (replacing the old `libxlnk` CMA allocator). XRT user space must
  match the `zocl` module in that Ubuntu kernel.
- **A device-tree node for `zocl`:** the Kria Ubuntu device tree has none, so the driver never
  binds. `insert_dtbo.py` adds an overlay at every login. That's the piece most tied to the
  kernel and firmware.
- **Environment for root:** `XILINX_XRT`, the venv, a working `xclbinutil`.
- **KR260 extras:** board overlays, notebooks, Jupyter.

Each of these is tied to one Ubuntu release (its kernel, the Xilinx PPA's XRT, its Python
version). A new LTS breaks the glue and someone has to redo it. Kria-PYNQ is a small separate
repo (23 commits) and hasn't been redone for 24.04, while AMD's Kria effort moved to EDF/Yocto +
XRT. That's an inference: it looks unmaintained for 24.04 rather than deliberately unsupported.

## Assessment (2026-11-29)
PYNQ itself is maintained (4.0: Ubuntu 24.04, Python 3.12, JupyterLab 4, Versal, Vivado 2025.2),
but for its own images. **PYNQ on Kria is what's outdated.** Ubuntu 22.04 standard support ends
in April 2027, so the working 22.04 + Kria-PYNQ setup has a shelf life.

For the goal here (an AXI block in the PL driven from Python), PYNQ is convenience, not a
requirement. `MMIO` and `allocate()` are thin wrappers over:
- registers: `mmap` of the AXI window (UIO or `/dev/mem`), read and written with numpy;
- DMA buffers: physically contiguous memory from XRT (`pyxrt`) or `u-dma-buf`, plus driving the
  AXI DMA registers directly;
- bitstream loading: `xmutil loadapp` / `fpgautil` with a device-tree overlay. That's AMD's
  supported Kria path, with no PYNQ involved.

**Plan:**
1. Keep PYNQ on the 22.04 card for now (works; fine for `kr260intro` until 2027).
2. Next, learn that layer underneath. It works on 24.04 and survives Ubuntu upgrades. A good
   candidate for a `kr260intro` step.
3. Port Kria-PYNQ to 24.04 only if PYNQ on 24.04 becomes a must (most effort, stays fragile).

## What exists (2026-11-29)
| Item | Version | Ubuntu / Python | Source |
|---|---|---|---|
| Kria-PYNQ `install.sh` | installs PYNQ **3.0.1** | **22.04 only**: `case $DISTRIB_RELEASE` exits with "Incompatible version of Ubuntu" on anything else; `jammy` PPA, `python3.10-venv` | github.com/Xilinx/Kria-PYNQ |
| PYNQ | **4.0.0** "Verona", 2026-09-29 | "Updated to Ubuntu 24.04 (Noble) based packages", "Updated to Python 3.12" | github.com/Xilinx/PYNQ/releases, pypi.org/project/pynq |
| PYNQ 3.1.x | 3.1.2, 2025-09-30 | (not checked) | pypi.org/project/pynq |

- PYNQ 4.0.0 on PyPI is source only (`pynq-4.0.0.tar.gz`), no wheel.
- `pynq/metadata` moved to a separate `PYNQ-Metadata` package in 4.0.
- The PYNQ docs point Kria users only to Kria-PYNQ; there's no documented Kria + 24.04 path.
  Kria-PYNQ hasn't been updated for PYNQ 4.0 (its `pynq` submodule is still the v3.0 commit).

So PYNQ 4.0 matches 24.04 (Noble, Python 3.12), but nobody has published the Kria glue for it.

## Options for the 24.04 card
1. **Keep PYNQ on the 22.04 card** (current recommendation). Proven; that's what the two-card
   setup is for (`docs/dual-sd.md`).
2. **Modern PYNQ: port Kria-PYNQ to 24.04 + PYNQ 4.0.** A project, not an install. Outline (unverified):
   1. Fork/clone Kria-PYNQ on the board. Read `install.sh` fully before changing it.
   2. Version check: accept `24.04`.
   3. apt: Xilinx PPA for `noble` instead of `jammy`; check what provides XRT/`zocl` first
      (`apt-cache policy xrt`, `lsmod | grep zocl`, `ls /lib/firmware/xilinx`).
   4. Python: `python3.12-venv`, `python3-dev`, `build-essential`, `libdrm-dev`.
   5. PYNQ: replace the v3.0.1 clone/pin with `pynq==4.0.0` (plus `pynq-metadata` if needed),
      built with `--no-build-isolation` (PYNQ's documented pip form for 3.1).
   6. Keep the device-tree overlay (`insert_dtbo.py`) and `profile.d` environment steps; check
      whether the bundled v3.0 `xclbinutil` still works or the XRT one does.
   7. Test with `tools/alloc_test.py` and `kr260intro` step 05 (via `tools/run_pynq.sh`).
   Risk: kernel 6.8 + newer XRT/`zocl` may behave differently from 22.04; stop at the first
   step that fails and record it here.
3. **No PYNQ on 24.04:** drive the PL with XRT's Python bindings (`pyxrt`) or UIO + DMA
   buffers. More code than `Overlay` / `allocate`.
