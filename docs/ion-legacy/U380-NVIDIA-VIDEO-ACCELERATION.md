# U380 – NVIDIA video acceleration preflight

## Scope and evidence

The active branch is ion-legacy-kernel7; ion-legacy remains a reference.
The goal is one x86-64 X11 image with hardware acceleration wherever the
GPU and drivers support it. Do not equate 3D rendering, advertised decode
profiles, and successful hardware-decoded playback.

The GTX 750 Ti report showed Nouveau (NV117), X11, disconnected connectors
and only VAProfileNone/VAEntrypointVideoProc. This is not successful video
decode. Connector recovery and video acceleration are separate requirements.

## Reuse upstream LibreELEC

- LibreELEC's existing packages/multimedia/nvidia-vaapi-driver recipe
  (upstream master, 0.0.19) is the source of the version/hash/dependencies.
- Source: https://github.com/LibreELEC/LibreELEC.tv/blob/master/packages/multimedia/nvidia-vaapi-driver/package.mk
- Driver source and requirements: https://github.com/elFarto/nvidia-vaapi-driver/tree/v0.0.19
- Direct backend is intended for compatible modern NVIDIA drivers. It is
  not a substitute for NVIDIA 340 VDPAU, Nouveau firmware, or Mesa VA-API.
- ION staging relocates nvidia_drv_video.so to an isolated directory.
  The package remains unselected by this change; build it explicitly first.
- The diagnostic only attempts the private bridge when the selected BDF
  matches a render node bound to nvidia, the loaded version is 580.196.11,
  DRM modeset is enabled, and the isolated NVIDIA libraries are present.
  No global libva configuration or default X11/Flatpak policy changes.

## Other GPU generations and validation

| GPU family | Existing intended path | Evidence / remaining work |
| --- | --- | --- |
| NVIDIA ION / supported Tesla | 340.108 + VDPAU/GLX | Preserve earlier successful user tests; retest latest image |
| NVIDIA Fermi / Kepler | Nouveau, historical 390/470 where applicable | Decode firmware and PCI-specific profiles; no verified strict 7.4 proprietary port |
| NVIDIA Maxwell / Pascal / Volta | Nouveau; compatible proprietary branch requires separate validation | GTX 750 Ti connector and decode test unresolved |
| NVIDIA Turing and newer | Isolated 580 open + matching userspace | Kernel build evidence, not hardware acceptance; NVDEC bridge candidate |
| Intel older iGPU | i915/crocus, applicable i965 video driver | Actual PCI/codec tests still missing |
| Intel newer iGPU | iris and Intel media driver | Actual PCI/codec tests still missing |
| ATI/AMD older Radeon | r300/r600, native radeon; optional ATI DDX | DDX staged under explicit opt-in; actual decode varies by silicon |
| AMD GCN/RDNA | radeonsi/amdgpu where supported | Ryzen 2400G previously confirmed; retest latest image |
| Virtual/other | vmware/virtio where available | No physical video-decoding assurance |

Historical LibreELEC 8.2/11 NVIDIA recipes are reference material, not proof
of compatibility with the current kernel and Xorg. Do not import community
patches that bypass kernel license/export checks or suppress failures
without a precise reviewed reason. GMA500 and pre-R300 hardware require
separate review; no promise of hardware video decode. Vulkan is currently
disabled in the ION profile; modern Vulkan support is a separate candidate
requiring upstream Mesa configuration and regression analysis.

## Verification

Host tests: package staging (ION isolation, Generic unchanged), fake
render-node selection (matching GPU only, environment isolation, legacy
and absent-driver rejection), and existing native render-node test PASS.
These tests do not compile the driver or open a real DRM device.

Next gate: explicitly build nvidia-vaapi-driver with the active ION
toolchain; inspect the installed binary and matching userspace dependencies.
Only then select the package for a new image. On compatible physical NVIDIA
hardware, verify native VDPAU and isolated VA-API profiles and actual
codec playback; test Kodi and Flatpak separately. Preserve prior image and
regression-test ION 330 and Ryzen 2400G, DVI/VGA/HDMI/DP and internal panels
where available. A profile query is not playback proof. No global
environment overrides or browser sandbox disabling.
