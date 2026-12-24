# U456 — targeted ExternalHelper upgrade for HDR handoff

The U454 image build at 3fa901c4fc9b1e15003c2ec87be4f56648a75c76
passed image integration, permissions, starter staging and regression tests.
The kernel SHA256 remained identical to U440. ExternalHelper revision 21
is inside the image's verified starter seed.

U455 stopped before enabling HDR because the installed helper did not
contain the GBM handoff marker. The starter-seed policy deliberately
preserved already-installed add-ons and skipped completed registrations.
This left the old helper in STORAGE after an image update.

Allow only the known unmodified ION ExternalHelper revision 20 to advance
to revision 21 from the image's verified seed. Match the old source hash,
manifest and version pair; preserve modified, newer or unrelated add-ons.
For a completed seed, migrate only ExternalHelper using the existing
transaction, catalogue backup, activation acknowledgement and recovery logic.
Do not reset addon_data or recreate removed starters.

Host fixture: targeted migration, modified helper rejection, preserved
Flatpak directory and settings, transactional rollback: PASS.
A fresh image build and actual HDR/Flatpak handoff are still required.

Physical U456 (2026-12-22): the known installed 12.80.8.20 helper passed
the preflight, was replaced transactionally by the seeded 12.80.8.21
helper, and completed registration. HDR eligibility then failed because
this libdrm modetest interprets -D as a bus ID, not a /dev/dri pathname.
Use -M with the validated DRM driver instead, as in the successful U452
physical test. The policy still checks a single DRM card and its PCI owner.
The corrected host fixture validates the exact modetest argument vector.
A new runtime HDR/Flatpak handoff test remains pending.
