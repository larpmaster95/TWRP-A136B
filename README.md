# This repository is dead

## Please check https://github.com/larpmaster95/TWRP-3-A13

# TWRP SM-A136B / a13x — R1 diagnostic bring-up

**Status: experimental source, not a proven bootable recovery.** No Android compilation or physical device test has been performed. Built from the supplied SM-A136B stock recovery (A136BXXSDDYK2, Android 14, patch 2025-11-01), not the A136M binaries. The supplied stock recovery is included; no boot or vbmeta images, raw getprop logs, or personal identifiers are included. Keep the repo private if you are not authorized to redistribute the stock image.

## Build in GitHub Actions
Create a repository, upload the contents of this ZIP including `.github/workflows/build-twrp.yml`, then open Actions > Build TWRP SM-A136B (bring-up) > Run workflow. The workflow uses the TWRP minimal manifest `twrp-12.1`, generates the matching stock kernel/DTB, compiles recovery, and reconstructs the final image using the original stock geometry. A successful job produces the `twrp-a136b-r1` artifact containing `recovery.img`, `TWRP_A136B_AP.tar`, checksums and logs. A failed job uploads the available diagnostics instead. The original Samsung signature is not reusable after changing the ramdisk, and no vbmeta is generated or modified. Bootloader acceptance is not proven. Do not install on a locked device or a different firmware/variant; have a complete backup and matching official firmware available. Test only if you understand the risk of a nonbooting device and data loss.

## Local validation (Python 3.9+)
```
python3 tools/image.py prepare stock/recovery.img device/samsung/a13x
python3 -m unittest discover -s tools -v
```
The tests validate the actual stock image and the transplant algorithm with a stock-to-stock test fixture; they do not compile or boot TWRP. The package command rejects a stock recovery presented as a TWRP build.

## Changes and limitations
- 32-bit ARM userspace with 64-bit kernel; stock boot header v2, 2048-byte pages; exact kernel, recovery DTBO and DTB retained in final image. Stock gzip compression, OS version, board name and cmdline preserved. SHA-1 image ID and DTBO offset recalculated. Old signature and partition padding removed; original SEANDROIDENFORCE marker retained. This does not generate a Samsung signature.
- Correct 40 MiB recovery and 32 MiB boot limits; final package checked after reconstruction. Super is 6,777,995,264 bytes. Added system_ext and corrected ext4 logical filesystems. The 4 MiB dynamic-group reserve is a configuration assumption rather than verified LP metadata.
- Split fs_mgr recovery.fstab and TWRP flags. No internal mmcblk0 partition mistakenly exposed as removable SD. The external SD/OTG device paths are candidates, not verified with a card inserted. Touchscreen sec_touchscreen, 720x1600; brightness max 306. No arbitrary display offsets. Stock kernel enables DRM; actual minui renderer compatibility remains unknown.
- Upstream USB initialization with MT6833 configfs and musb-hdrc controller (stock init refers to that UDC). ADB remains a runtime test; MTP and fastbootd are not enabled in this initial profile. No copied preloader aliases or absent vendor utilities.
- FBE and userdata mounting deliberately deferred; no multidisabler, encryption changes, fake security patch dates, or vbmeta patches. No automatic formatting or partition-writing commands. This is not yet a full-featured TWRP release. It may still fail due to SELinux policy incompatibility, Samsung kernel security behavior, bootloader verification, or display/USB support. Do not treat the stock kernel as patched or permissive.

## What to report if it fails
Send the Actions build.log and stock.json (or the failing step), and distinguish a compile error, bootloader rejection, Samsung-logo hang, black screen, working display with dead touch, or ADB-only recovery. If recovery starts and ADB is available, `adb shell getprop ro.hardware`, `adb shell ls /sys/class/udc`, `adb shell ls /dev/dri`, `adb shell getevent -p`, `adb shell cat /tmp/recovery.log`, and `adb shell dmesg` are read-only diagnostics. Redact identifying information before sharing. If Android boots normally after a failed recovery, check whether previous-boot kernel logs exist in `/sys/fs/pstore` or `/proc/last_kmsg` using your existing authorized diagnostic access. Do not erase userdata to troubleshoot this build.

Upstream references: https://github.com/minimal-manifest-twrp/platform_manifest_twrp_aosp and https://github.com/TeamWin/android_bootable_recovery/tree/android-12.1
