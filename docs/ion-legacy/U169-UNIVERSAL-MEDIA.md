# U169 — universal internal storage and optical media (Kernel 7)

## Evidence and scope

- Active branch only: ion-legacy-kernel7. U163 on the Ryzen test device reports an older U161 SYSTEM (5bb60c4970867298e90aaefbee5236f374e4443b), in which the detected NVMe data partition is not mounted. U164 (d680df652c4270b42f5d895fe5f04970529a8bc5) addresses the NVMe rule/helper omission; physical mount validation remains pending.
- The maintainer subsequently reports all Flatpak starters working on ION after installing the add-ons, correct splash and detected HDD, but all four external applications return immediately to Kodi when the same USB is booted on Ryzen. This is a physical user report, not a confirmed application root cause. The full external service journal is still needed. Existing Kodi movie logs are sufficient for checking the ION VDPAU decoder; no test movie is requested.
- The current Linux config enables CDROM, BLK_DEV_SR, BLK_DEV_NVME, ATA, AHCI, ATA_PIIX, SATA_NV, USB_STORAGE, ISO9660_FS (module) and UDF_FS (module). U163 does not enumerate an sr block device on Ryzen; no conclusion about a connected drive or an inserted disc can be made from that result.
- The custom udev rule/helper allow USB, AHCI and (U164) NVMe, although the configuration supports non-AHCI native ATA controllers. This is a separate verified source-level coverage gap. It is not proof of the physical cause for an unenumerated drive.
- Existing upstream reference: [LibreELEC udevil rule at the pinned baseline](https://github.com/LibreELEC/LibreELEC.tv/blob/e5bcf0982d66f82e8ce08b1626993810268c8a57/packages/sysutils/udevil/udev.d/95-udevil-mount.rules) matches optical block devices without an AHCI or USB controller condition.

## Correction

- Adopt the upstream controller-independent optical event selection for recognised optical media: sr devices, ID_CDROM, ISO9660/UDF, add/change; retain synthetic-event guard, existing asynchronous service, and optical/filesystem eligibility checks.
- Allow PCI-class native IDE/SATA controllers (0x0101/0x0106) with a bound driver in addition to the prior AHCI, USB and NVMe rules. Independently validate the classification in the existing helper. Keep the existing guarded read-only paths, boot-disk exclusions, filesystem allowlist, UUID collision protection and ext4 noload. Do not select arbitrary non-ATA PCI disks or add RAID support.
- No kernel, NVIDIA, Mesa, Flatpak, user profile, or splash changes in this patch.

## Verification

- POSIX shell syntax: PASS.
- udevadm verify (host systemd 257): PASS, one rules file.
- Extended test-internal-media-nvme.py synthetic fixture: PASS. Covers AHCI, NVMe, non-AHCI IDE/SATA device eligibility, a non-storage PCI rejection, boot exclusion for SATA/NVMe, optical identity and filesystem gating, and expected read-only mount flags. It uses mock system paths and mount commands, not real devices.
- Physical test pending on ASRock ION 330 and HP EliteDesk 705 G4; use a connected optical drive with readable DVD/BD data media for a mount test. Kodi visibility, eject/reinsert and playback are separate verification tasks. No changes were made to a physical test machine.
