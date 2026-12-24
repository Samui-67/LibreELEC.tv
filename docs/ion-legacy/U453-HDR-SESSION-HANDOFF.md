# U453 — opt-in automatic HDR session and X11 handoff

The physical HDR10 playback result is recorded in U452. This change uses the
existing windowing-plan policy, adds conservative HDR EDID/DRM checks, and
reuses the built-in Kodi OpenGL/GBM backend. It adds no graphics packages,
Vulkan, kernel options or drivers. Only ION-legacy is affected.

During candidate validation the default remains X11. Enable the portable
per-boot policy with `ion.hdr=auto` on the kernel command line or create
`/storage/.config/ion-hdr-auto`. Use `ion.hdr=0` to override either.
The policy requires a single selected DRM card and one connected HDR-capable
4K HDMI/DP sink, validated EDID, atomic DRM metadata/colorimetry properties,
10-bit capability, and the updated external helper. Custom display overrides
and ambiguous topologies retain X11. A GBM failure latches X11 for the current
boot. No display overrides or fabricated HDR metadata are applied.

Kodi releases Xorg and Fluxbox before starting GBM. ExternalHelper permits
a managed X11 launch from native Kodi; external-session journals restart
ownership before stopping Kodi and starting Xorg/Fluxbox. It reuses its
existing graphics, mode, audio, browser and recovery policies, then restarts
Kodi, which re-evaluates the HDR eligibility. Keeping Kodi in the background
is not possible while switching from native DRM. Legacy NVIDIA and ordinary
X11 sessions retain their previous path. The keyboard settings patch avoids
calling setxkbmap without DISPLAY while retaining the stored XKB settings.

Validation before enabling by default: successful image build and boot,
physical U452 HDR10 replay, SDR return, RetroArch and browser launch/exit
with preserved audio and GPU rendering, and an X11-only regression on ION
and GTX 750 Ti. Intel and NVIDIA HDR candidates require hardware validation.
The opt-in is deliberately retained until this is complete.

Host-side verification: existing windowing-plan fixture, HDR plan fixture,
actual U447 EDID and U452 DRM-property replay, simulated GBM failure and
X11 recovery, external handoff journal ordering, shell/Python syntax and
zero-fuzz settings patch preflight passed. No new hardware run or image
build is claimed by this commit.
