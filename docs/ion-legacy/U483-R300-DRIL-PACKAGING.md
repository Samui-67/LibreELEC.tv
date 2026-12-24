# U483 — private Mesa R300 DRIL packaging

U482 compiled all Mesa objects and linked libgallium-25.1.9.so and
libGLX_mesa.so.0.0.0. The private makeinstall_target failed after Meson
install (build host .threads/logs/234.log). The U480 fixture incorrectly
assumed that driver aliases link directly to the Gallium library.
Mesa 25.1 actually builds separate DRIL loader stubs only when GBM is
enabled; the stub obtains framebuffer configs through EGL on GBM.

The corrected private package enables Mesa's own EGL and GBM, copies
DRIL plus R300/softpipe DRI aliases, the GBM backend and GLVND EGL vendor
library/manifest into /usr/lib/ion-r300-legacy only. No target sysroot,
global vendor manifest, headers or pkgconfig exports. The generated
RS690M native session selects its private vendor manifest and GBM backend;
Kodi continues to use GLX/DRI2. Vulkan, LLVM, video frontends and additional
hardware drivers remain disabled. No changes to the common Mesa package,
NVIDIA, primary GPU policies or kernel. This supersedes U480's original
EGL/GBM exclusion for this private candidate only.

Source checked at mesa-25.1.9:
- https://github.com/chaotic-cx/mesa-mirror/blob/mesa-25.1.9/src/meson.build
- https://github.com/chaotic-cx/mesa-mirror/blob/mesa-25.1.9/src/gallium/targets/dril/meson.build
- https://github.com/chaotic-cx/mesa-mirror/blob/mesa-25.1.9/src/gallium/targets/dril/dril_target.c
- https://github.com/chaotic-cx/mesa-mirror/blob/mesa-25.1.9/src/gbm/backends/dri/meson.build
- https://github.com/chaotic-cx/mesa-mirror/blob/mesa-25.1.9/src/egl/meson.build

Validation: shell syntax, revised private staging fixture (real DRIL
symlink topology, private GBM backend and EGL manifest), Xorg restart,
RS690M/multi-GPU/other-PCI/custom-layout/missing-payload selection fixtures,
and native environment fixture all pass. Full build and actual Xorg/Kodi
acceptance pending. Resume make system without cleaning other packages.
