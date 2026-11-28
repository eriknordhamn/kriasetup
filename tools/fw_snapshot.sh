#!/usr/bin/env bash
# Collect everything needed to compare boot firmware versions into
# references/fw-tests/<label>/ (e.g. v1.04, v1.05). Asks for sudo.
# Usage: tools/fw_snapshot.sh <label>
set -u
label=${1:?usage: tools/fw_snapshot.sh <label, e.g. v1.04>}
repo=$(cd "$(dirname "$0")/.." && pwd)
out="$repo/references/fw-tests/$label"
mkdir -p "$out"
sudo -v || exit 1

run() {  # run <file> <command...>: save output, keep going on failure
  local f=$1; shift
  echo "== $*" | tee "$out/$f"
  "$@" >>"$out/$f" 2>&1
  echo "   exit $? -> $out/$f"
}

run bootfw_status.txt sudo xmutil bootfw_status
run uname.txt         uname -a
run cmdline.txt       cat /proc/cmdline
run cma.txt           grep -i cma /proc/meminfo
run lsmod.txt         bash -c 'lsmod | grep -e zocl -e uio'
run overlays.txt      ls /sys/kernel/config/device-tree/overlays/
run dmesg.txt         bash -c 'sudo dmesg | grep -i -e cma -e zocl -e "reserved mem" -e multiboot'
run dt.dts            sudo dtc -I fs -O dts /proc/device-tree
run alloc_test.txt    "$repo/tools/run_pynq.sh" "$repo/tools/alloc_test.py"
if [ -x ~/step05/run_pynq.sh ]; then
  run step05.txt      bash -c 'cd ~/step05 && ./run_pynq.sh linear_layer_test.py'
fi

echo
grep -h -e "Last Booted" -e "ALLOC TEST" -e "Largest" -e "Step 05" "$out"/*.txt
