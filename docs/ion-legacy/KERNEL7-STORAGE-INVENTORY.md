# Read-only storage inventory checkpoint

Status: diagnostic aid only; no mount policy change, no image build and no hardware validation.

The ION runtime mount helper currently accepts USB and AHCI sd devices, but does not support NVMe or MMC block names. This does not imply a storage driver is absent. Kernel device detection and mounting are separate stages.

Hades source reviewed at commit 221ceeda886afcf69747b9f8226c9f792a3f68d2:
https://github.com/hadesdevls/LibreELEC-Hades/blob/221ceeda886afcf69747b9f8226c9f792a3f68d2/packages/sysutils/udevil/udev.d/95-udevil-mount.rules
https://github.com/hadesdevls/LibreELEC-Hades/blob/221ceeda886afcf69747b9f8226c9f792a3f68d2/packages/sysutils/udevil/scripts/internal-mount

Hades identifies NVMe, SATA/SCSI, and eMMC, and its mount policy relies on additional settings, safety checks, and read-only handling. Copying a rule alone would not reproduce that policy. No Hades code or packages are imported here.

The new storage-inventory helper reads sysfs and mountinfo and reports block name, broad device family, parent disk, removable flag, whether the exact device is mounted, and whether the exact device is mounted at /flash or /storage. It does not report labels, UUIDs, serials, mount paths or filesystem contents; it does not open block devices or modify mounts. A disk row is not marked as system merely because one of its partitions is mounted as system: inspect the partition rows as well. Unknown is explicit where sysfs data is missing. MMC includes SD and eMMC and is not proof of either subtype.

Validation: fixture tests cover SCSI, NVMe and MMC partitions, boot/storage and other mounts, unknown sysfs properties and missing mountinfo. They test the helper only, not hardware detection by drivers or device mounting. BusyBox and target-hardware testing remain open.

Next: collect the helper output on the actual target, then compare its disks, partitions and mount results with Hades policy and targeted udev diagnostics. Before changing automatic mounting, add fixture coverage for boot-device exclusion, removable and internal devices, duplicate UUIDs, read-only safety, service failures, and physical target regression tests.

## Ryzen 2400G: earlier target-device evidence

The saved U60-Ryzen-Diagnostics(2).log records a LibreELEC portable boot with Linux 7.4.0-rc6 on 16 December. This was an earlier image, not the current source revision. Its PCI listing shows an SK hynix NVMe controller bound to the nvme driver. Its lsblk and /proc/partitions output shows an internal 238.5 GiB nvme0n1 and four partitions. The approximately 237.5 GiB NTFS partition is present in blkid but has no mountpoint in that lsblk snapshot. The USB system and storage partitions are separate.

Conclusion: in this particular session, the hardware and NTFS filesystem were detected; the missing step was visibility or mounting. This does not establish why mounting did not occur or describe later boots. The current ION helper and udev rules do not accept nvme names, making their scope a concrete integration gap. Do not mount firmware, reserved or recovery partitions automatically, and do not infer filesystem safety from identification alone.

U106 on 18 December independently tested the read-only inventory on the Firebat host, not on LibreELEC or the Ryzen: fixture tests passed and the host NVMe and partitions were listed. This is diagnostic validation, not a mount or target-device test.
