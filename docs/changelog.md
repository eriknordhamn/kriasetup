# Changelog: changes made to this KR260

Every change made to the system, why it was made, and how to undo it. Newest first.
Details and background: `docs/display.md`.

---

## 2026-11-30: Desktop installed on the 24.04 card

**What:** `sudo apt install ubuntu-desktop-minimal` on the Ubuntu 24.04 Server card, by the user.
Applies only to that SD card; the 22.04 card is unchanged.

**Why:** a local GUI on the 24.04 card (`docs/dual-sd.md` → "Desktop on the 24.04 card").

**How it was verified:** pending: display on DP-1, session type (Wayland/Xorg), CMA free with
GNOME running (GNOME took ~880 MB of CMA on 22.04; the 24.04 card has `cma=800M`).

**Is it still needed?** Only if you use the desktop on that card; SSH works without it.

**How to remove it:** `sudo apt remove ubuntu-desktop-minimal && sudo apt autoremove`, then reboot.

---

## 2026-11-29: Boot firmware v1.05 flashed into Image A and validated

**What:** v1.05 (`K26-BootFW-v1.05.bin`, SDT build) written to Image A (overwrote v1.08) by the
user with `sudo xmutil bootfw_update -i`, rebooted, tested, then marked good with
`sudo xmutil bootfw_update -v`. Image A (v1.05) is now the active slot; v1.04 stays in Image B.

**Why:** test whether the SDT build flow (first in v1.05) breaks PYNQ buffer allocation like
v1.08 does (`docs/fw-test-plan.md`), and if not, move to a firmware AMD lists for Ubuntu 24.04
so the same firmware can serve both SD cards (`docs/dual-sd.md`).

**Before** (`references/fw-tests/v1.04/bootfw_status.txt`):
```
Image A: Bootable
Image B: Bootable
Requested Boot Image: Image B
Last Booted Image: Image B
XilinxSom_QspiImage-k26-v2.1-06140636
ImageA Revision Info: k26-smk-kr-sdt-v1.08-20261107132709
ImageB Revision Info: k26-smk-v1.04-20250410071436
```
**After validation** (`references/fw-tests/v1.05/bootfw_status_validated.txt`):
```
Image A: Bootable
Image B: Bootable
Requested Boot Image: Image A
Last Booted Image: Image A
XilinxSom_QspiImage-k26-v2.1-06140636
ImageA Revision Info: k26-smk-sdt-v1.05-20250912165210
ImageB Revision Info: k26-smk-v1.04-20250410071436
```
(Before `-v` it showed `Image A: Non Bootable`, as expected for an unvalidated trial.)

**How it was verified:** `tools/fw_snapshot.sh v1.05` on Ubuntu 22.04, compared with v1.04
(`references/fw-tests/`): `ALLOC TEST PASS` (largest buffer 768 MB vs 256 MB on v1.04),
`Step 05 PASS`. Kernel, cmdline (`cma=1000M`), CMA pool, `zocl`, modules and overlays are
identical. The device tree differs only in the U-Boot version (`2024.01` → `2025.01`) and the
initrd addresses. The bigger buffer most likely comes from less CMA being pinned in this boot
(513 MB free before the test vs 80 MB on v1.04), not from the firmware.

**Is it still needed?** It's the active firmware, not a workaround. Recheck PYNQ
(`tools/run_pynq.sh tools/alloc_test.py`) after any further firmware change.

**Note:** A is now active, so the next `bootfw_update -i` writes to **Image B and overwrites
v1.04**.

**How to go back to v1.04:** Boot Image Recovery Tool → **Requested Boot Image → Image B →
Configure** (`docs/firmware-updates.md`; PC Ethernet forced to 100 Mbps). Nothing needs flashing.

---

## 2026-11-27: Requested boot image switched from A (v1.08) to B (v1.04)

**Problem:** on boot FW v1.08 (Image A), `pynq.allocate()` fails, so `kr260intro` step 05
(`sw/step05_linear_layer/linear_layer_test.py`) no longer runs. The same Ubuntu 22.04 install ran
step 05 fine (`Step 05 PASS`) on v1.04.

**Why:** suspected firmware/OS mismatch. From v1.05 AMD builds boot FW with the SDT flow and
EDF distro, and v1.07/v1.08 are 2026 "flat" per-kit images. AMD's wiki doesn't list them for
Ubuntu 22.04 Desktop. The mechanism (CMA/reserved-memory or `zocl` setup) is a guess, not yet
checked. Details: `docs/firmware-updates.md` → "Which firmware for Ubuntu 22.04 + PYNQ".

**What was done:**
1. Saved AMD's "Kria SOMs & Starter Kits" wiki page in `references/` (snapshot 2026-11-27).
2. Started the Boot Image Recovery Tool: the desktop PC on J10C, PC static IP 192.168.0.x/24, FWUEN held at
   power-on, UART on the second USB COM port at 115200 (PuTTY on Windows).
   - First try: auto-negotiation error on the UART, no link.
   - **Fixed by forcing the PC's Ethernet adapter to 100 Mbps Full Duplex.**
   - Then `http://192.168.0.111` loaded. The tool shows only each slot's Bootable flag, not its
     version. The versions come from the 2026-11-26 `bootfw_status`.
3. **Requested Boot Image → Image B → Configure.** Nothing was flashed; both slots are unchanged
   and Bootable.

**To verify (pending):**
```sh
sudo xmutil bootfw_status          # expect Requested/Last Booted: Image B, ImageB k26-smk-v1.04-…
cat /proc/cmdline
grep -i cma /proc/meminfo
lsmod | grep zocl
cd ~/kr260intro/sw/step05_linear_layer && ./run_pynq.sh linear_layer_test.py
```
The UART should show `MultiBootOffset: 0x1F0` (Image B) during boot. Also check that a second
reboot still boots B without `bootfw_update -v`.
**Result (verified 2026-11-27): v1.04 fixes it; the firmware is confirmed as the cause.**
```
$ sudo xmutil bootfw_status
Image A: Bootable
Image B: Bootable
Requested Boot Image: Image B
Last Booted Image: Image B
XilinxSom_QspiImage-k26-v2.1-06140636
ImageA Revision Info: k26-smk-kr-sdt-v1.08-20261107132709
ImageB Revision Info: k26-smk-v1.04-20250410071436

$ cat /proc/cmdline
 root=LABEL=writable rootwait earlycon console=ttyPS1,115200 console=tty1 clk_ignore_unused uio_pdrv_genirq.of_id=generic-uio xilinx_tsn_ep.st_pcp=4 cma=1000M
$ grep -i cma /proc/meminfo
CmaTotal:        1024000 kB
CmaFree:          140828 kB      (117792–140828 kB across three reads)
$ lsmod | grep zocl
zocl                  204800  1

~/step05$ ./run_pynq.sh linear_layer_test.py
Overlay loaded successfully.
IP cores in overlay: ['axi_dma_0', 'zynq_ultra_ps_e_0']
... 11 cases PASS (minimal … max vector N=4096) ...
Step 05 PASS
```
On the board, the step 05 files are in `~/step05/`, not a `kr260intro` checkout.

Not checked yet:
- The same numbers on v1.08 (`cmdline`, `CmaTotal`/`CmaFree`, `zocl`, the exact `allocate()`
  error). Without them, the mechanism is still a guess.
- Whether B stays selected after a second reboot without `bootfw_update -v`.
- Only ~120–140 MB of the 1000 MB CMA pool is free, even on v1.04. Worth knowing before
  allocating large buffers.

### Is it still needed?
Keep booting B for as long as v1.08 breaks PYNQ buffer allocation on Ubuntu 22.04. Look again
after a kernel, PYNQ or boot FW change, or before moving to Ubuntu 24.04.

### Revert
Recovery tool (same steps, PC at 100 Mbps): **Requested Boot Image → Image A → Configure**,
then power-cycle. Restore the PC adapter to Auto Negotiation afterwards.

---

## 2026-11-26: Boot firmware baseline recorded (no change)

`sudo xmutil bootfw_status`: QSPI `XilinxSom_QspiImage-k26-v2.1-06140636`.
Booting **Image A** `k26-smk-kr-sdt-v1.08-20261107132709` (both slots bootable);
Image B `k26-smk-v1.04-20250410071436`. Display issues and the `dp-wake-fix` workaround were
observed on Image A v1.08. Details: `docs/firmware-updates.md`.

---

## 2026-11-26: DP wake-fix service (workaround)

**Problem:** after the screen blanks (GNOME idle → DPMS off), moving the mouse did not
bring the picture back; the monitor showed "no signal" until it was replugged.

**Why:** on wake the `zynqmp_dp` kernel driver trains the DisplayPort link once. The
Dell P2317H is still in deep sleep, so training fails
(`zynqmp-display fd4a0000.display: failed to train the DP link`) and the driver never
retries. The monitor has no setting to disable deep sleep. Reproduced on purpose with
`xset dpms force off`, then `xset dpms force on`.

**What was added:**
| File | Purpose |
|---|---|
| `~/.local/bin/dp-wake-fix` | Watches `journalctl -k` for the training error and cycles `xrandr --output DP-1 --off` then back to the current mode (up to 3 tries, 10 s cooldown) |
| `~/.config/systemd/user/dp-wake-fix.service` | User service, enabled, starts with the graphical session |
| `~/.config/systemd/user/graphical-session.target.wants/dp-wake-fix.service` | Symlink created by `systemctl --user enable` |

Source copies and installer: `files/dp-wake-fix/` (`install.sh` reinstalls and enables it).

**Verified:** forced DPMS off for 25 s then woke it; the service recovered the picture on the first attempt about 5 s after wake.
Confirmed in real use: after a normal idle blank, moving the mouse woke the display
(service log at 19:01:55, retrained on attempt 1).

### Is it still needed?
The service is a workaround for a driver bug. Check it again after a kernel or firmware update
(`uname -r` was `5.15.0-1080-xilinx-zynqmp`) or after changing the monitor.

1. See whether it has been doing anything:
   ```sh
   journalctl --user -u dp-wake-fix --no-pager | grep retrain
   ```
   No "retraining" lines over a long period means it is not being used.
2. Test without it:
   ```sh
   systemctl --user stop dp-wake-fix.service
   DISPLAY=:1 xset dpms force off; sleep 25; DISPLAY=:1 xset dpms force on
   journalctl -k --since "-1min" | grep "train the DP link"
   ```
   If the picture comes back **and** there is no training error, the service is no longer needed.
   If the screen stays black, recover with
   `DISPLAY=:1 xrandr --output DP-1 --off && DISPLAY=:1 xrandr --output DP-1 --mode 1024x768`
   (run over SSH if needed) and start the service again: `systemctl --user start dp-wake-fix.service`.

### Remove it
```sh
systemctl --user disable --now dp-wake-fix.service
rm ~/.config/systemd/user/dp-wake-fix.service ~/.local/bin/dp-wake-fix
systemctl --user daemon-reload
```

---

## 2026-11-26: GNOME idle settings

| Setting | Original | Now | Why |
|---|---|---|---|
| `org.gnome.desktop.session idle-delay` | `300` | `300` | Briefly set to `0` to prevent the blank. Restored once the wake-fix service handled recovery |
| `org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type` | `'suspend'` | `'nothing'` | Idle suspend of the whole board risks the same DP/resume failures; the wake-fix service only covers screen blanking |

Revert idle suspend: `gsettings set org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type 'suspend'`

---

## 2026-11-26: Resolution experiments (no lasting change)

Tried custom xrandr modes to get past 1024x768 (the single DP lane caps the pixel clock at ~90 MHz).
All were removed; the system is on the original 1024x768@60. Nothing persistent was
installed. See `docs/display.md`.
