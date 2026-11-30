# Two SD cards: Ubuntu 22.04 Desktop and Ubuntu 24.04 Server

**Status:** both cards boot on v1.05. The 24.04 card is installed and updated (2026-11-29), and
`ubuntu-desktop-minimal` was added on 2026-11-30 (results pending, see "Desktop on the 24.04 card").
PYNQ on 24.04 isn't tried yet.

## How it fits together
- The boot firmware (`BOOT.BIN`) is in QSPI on the SOM and is **shared** by every card.
- Each SD card is a complete, independent OS, including its own `/boot/firmware` (boot script,
  `cma=` value, kernel, device tree). Settings and installed workarounds don't carry over.
- Swapping cards switches OS. v1.05 boots both (22.04 with PYNQ verified, 24.04 booted
  2026-11-29).

## Firmware: v1.05 (Image A) active, validated 2026-11-29
| OS | AMD's requirement (wiki snapshot in `references/`) | v1.05 |
|---|---|---|
| Ubuntu Desktop 22.04 | 2022.1 or later, except 1.04 (DP on first boot only) | Proven here, including PYNQ (`docs/fw-test-plan.md`, 2026-11-29) |
| Ubuntu Server 24.04 | 1.02 or later | Boots here (2026-11-29); PYNQ not yet tried |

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
- **CMA:** `cma=800M` on this card, and almost all of it is free with no desktop
  (`CmaTotal` 800 MB, `CmaFree` 793 MB; see below). Compare 22.04 with GNOME: often <150 MB free
  (`docs/cma.md`).
- **Don't run `do-release-upgrade`:** the login banner offers 26.04, which AMD's page doesn't
  list for Kria.

## 24.04 card: state on this board (2026-11-29, boot FW v1.05)
```
$ uname -r
6.8.0-1015-xilinx
$ cat /proc/cmdline
 root=LABEL=writable rootwait earlycon console=ttyPS1,115200 console=tty1 clk_ignore_unused … xilinx_tsn_ep.st_pcp=4 cma=800M
$ grep -i cma /proc/meminfo
CmaTotal:         819200 kB
CmaFree:          812508 kB
```
(The middle of the cmdline was cut off on screen.) Network by DHCP on the router; user
`ubuntu`. **DisplayPort works:** the text console and login show on the Dell monitor, with a
USB keyboard (US layout until `loadkeys se`). Installed with `sudo apt update && sudo apt full-upgrade`, then rebooted.

## 24.04 card: first boot and troubleshooting
- **Console:** log in on the serial console (micro-USB, second COM port, 115200, PuTTY) or a
  USB keyboard + DisplayPort. Default login `ubuntu`/`ubuntu`, which must be changed at first
  login. Wait a few minutes on first boot for cloud-init.
- **`ZynqMP>` prompt** = U-Boot found nothing to boot and fell through to network boot
  (DHCP/TFTP lines) and JTAG. Usually a key was pressed during U-Boot's countdown (type `boot`)
  or the card isn't detected.
- **The KR260 microSD slot is behind a USB card reader**, not an MMC controller.
  `boot_targets=usb0 … usb4 pxe dhcp jtag`, and `mmc list` → "No MMC device" is normal.
  Check the card with:
  ```
  usb reset
  usb tree        # reader shows as "Generic Ultra Fast Media" mass storage
  usb storage
  ls usb 0:1
  ```
  `Device NOT ready` / `Request Sense returned 02 3A 00` = **no card in the reader**. On
  2026-11-29 that was a card that wasn't pushed in fully.
- **Keyboard on the board's console is US layout.** `sudo loadkeys se` (no special characters
  needed) until reboot. Permanent: `sudo dpkg-reconfigure keyboard-configuration` (the package
  name is `keyboard-configuration`). Until fixed, `-` is on the Swedish `+` key and `/` on `-`.
  A password typed with symbols or å/ä/ö under the wrong layout won't match later.

## Adding your own user with sudo
Logged in as `ubuntu`:
```sh
sudo adduser erik              # sets the password; Enter through the name fields
sudo usermod -aG sudo erik     # sudo rights
su - erik
sudo whoami                    # check: prints root
```
- Same hardware access as `ubuntu`: `groups ubuntu`, then `sudo usermod -aG <g1>,<g2> erik`
  (typically `dialout`, `video`, `render`).
- SSH key login: copy the PC key as in "Headless setup", using `erik@<ip>`.
- Once `erik` works, optionally lock the default account: `sudo passwd -l ubuntu`
  (undo: `sudo passwd -u ubuntu`).

## Headless setup (SSH, keys, logins without a browser on the board)
Use the PC as screen and browser, and the board as an SSH target.
1. Get the IP on the console: `ip -4 a`. From the PC: `ssh ubuntu@<ip>` (Windows has `ssh` in
   `cmd`/PowerShell). Copy and paste then work, and the PC's keyboard layout applies.
2. Key login from the PC (Windows has no `ssh-copy-id`):
   ```
   ssh-keygen -t ed25519
   type %USERPROFILE%\.ssh\id_ed25519.pub | ssh ubuntu@<ip> "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
   ```
3. GitHub from the board: `ssh-keygen -t ed25519` on the board, `cat ~/.ssh/id_ed25519.pub`,
   and add the key in GitHub (Settings → SSH keys) from the PC's browser. Or `gh auth login`
   → web browser: it prints a URL and a one-time code to enter on the PC.
4. Claude Code: `claude` prints a login URL; open it on the PC and paste the code back.
5. Optional: VS Code **Remote-SSH** on the PC for editing, a terminal and file transfer.

## Desktop on the 24.04 card (optional)
**Installed 2026-11-30** by the user (`ubuntu-desktop-minimal`). Still to record: whether GNOME
shows on DP-1 and at what mode, Wayland or Xorg session, and `grep -i cma /proc/meminfo` with
the desktop running.

```sh
sudo apt update
sudo apt install ubuntu-desktop-minimal
sudo reboot
```
- Not tested by AMD or Canonical on Kria: expect display/GPU rough edges.
- **CMA:** the pool is 800 MB (793 MB free without a desktop). GNOME took ~880 MB of CMA on
  22.04, so check `grep -i cma /proc/meminfo` once the desktop is up. If it's nearly full, raise
  `cma=` (`docs/cma.md`) or use a lighter desktop (`xubuntu-core`).
- 24.04's GNOME defaults to Wayland; `xrandr`-based fixes like `dp-wake-fix` need **Ubuntu on
  Xorg** (pick it on the login screen).
- Remove: `sudo apt remove ubuntu-desktop-minimal && sudo apt autoremove`.

## Turning the desktop off (both cards)
Run from **SSH or the serial console**: a terminal inside the desktop (and a Claude Code session in
one) closes with it.

Until the next reboot:
```sh
sudo systemctl stop display-manager     # desktop off (login screen + GNOME)
sudo systemctl start display-manager    # back on
```
`display-manager` is an alias for whatever runs the login screen (`gdm3` on Ubuntu). A more
thorough variant is `sudo systemctl isolate multi-user.target` (undo: `… graphical.target`):
`isolate` switches the system to that target and stops every unit it doesn't need, i.e. the
systemd version of runlevel 3 vs 5.
On the 22.04 Kria image, AMD's commands do the same: `sudo xmutil desktop_disable` /
`sudo xmutil desktop_enable`.

Boot without the desktop until changed back:
```sh
sudo systemctl set-default multi-user.target   # boot to text mode
sudo systemctl set-default graphical.target    # undo
```
`systemctl get-default` shows the current setting. The desktop's display and GPU buffers come from
CMA, so turning it off should free most of the pool: compare `grep -i cma /proc/meminfo` before
and after, and record it in `docs/cma.md`.

## Open questions (24.04 card)
- [x] Does Kria-PYNQ support Ubuntu 24.04? **No**: `install.sh` exits on anything but 22.04.
  PYNQ 4.0 targets 24.04 but has no Kria installer. Options: `docs/pynq.md`.
- [x] Boot the 24.04 card on v1.05 and record `uname -r`, `/proc/cmdline` and the CMA numbers.
- [ ] Run `tools/alloc_test.py` and `kr260intro` step 05 there (if PYNQ installs).
