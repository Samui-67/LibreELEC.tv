# U386 – Standalone AMD display fixes from YBLOD

Source: https://github.com/dangerouslaser/libreelec-yblod/tree/yblod-0.6.1/yblod/patches/linux

Two independent original patches credited to big-fella, carried by Bryan
Hoban/dangerouslaser before YBLOD 0.6.1, are imported as device-specific
patches with their original attribution and explanations.

- linux-9922: when a selected HDMI AVI content type is No Data, send
  ITC=0 rather than falsely advertising Graphics. Explicit
  Graphics/Photo/Cinema/Game content types remain unchanged. Some TVs
  can consequently classify the input differently than before.
- linux-9924: choose black in the output color space as the MPC
  background on pre-DCN2 AMD display hardware, rather than zeroed
  YCbCr color (which could display green). YBLOD describes a test on
  Raven/Vega-class Ryzen 3500U; the ION project still needs its own
  EliteDesk 705 / Ryzen 2400G hardware regression.

## Source preflight

The active branch's ION kernel is Linux 7.4-rc6, torvalds/linux commit
292ac9b693fa0ccb541abb54c60a8507507ce364. Retrieved both affected source
files at that exact commit: dc_resource.c blob
225dfada44a5a2e2ea3644906fb782e586ccabb3 and dcn10_hwseq.c blob
771555ec143198cbd083daae15a341cee8121bf2. The two patches apply with
GNU patch --fuzz=0 (offsets 142 and 18 lines, respectively); reversal
restored both exact original blobs. ION already enables AMDGPU and
AMD Display Core. Existing default kernel/device patches affect other
subsystems or Intel i915, not these two AMD sources.

No kernel build or physical display tests have been performed here.
Verify ordinary RGB output, HDMI and DVI/DP routes as available, 4K24
and 4K60 YCbCr on compatible hardware, GUI/video overlay and screen
blanks, HDMI audio, and ION/Ryzen regression. No NVIDIA/Intel driver
code or default selection is changed.

## Remaining HDR and Dolby Vision prerequisites

YBLOD linux-9923 (HDR 10bpc YCbCr420 link-budget handling) depends on
fields added by its Dolby Vision tunnel patch, e.g.
intel_state->dv_lab_standard, so it is not a standalone import.
The Intel SPD device-type patch changes the default input
classification from PC to digital STB; keep normal behavior until
there is an explicit requirement and hardware evidence. The larger
Dolby Vision, QMS and VRR series must be evaluated together with the
matching GBM/GLES renderer and kernel interfaces. Do not equate these
two AMD fixes with HDR output support.
