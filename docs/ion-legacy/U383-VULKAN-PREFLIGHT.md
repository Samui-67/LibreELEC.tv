# U383 – Native Vulkan candidate for Intel and AMD

Existing LibreELEC support is reused: config/graphic already selects
Mesa ANV (intel) and RADV (amd), the Mesa recipe consumes the configured
Vulkan driver list, and vulkan-loader/vulkan-tools already implement
X11 WSI support. YBLOD 0.6.1 uses this same Vulkan loader with its GBM
profile; its specific Dolby Vision rendering code is not part of this step.

The Mesa 26.3.2 meson.options and meson.build also list intel_hasvk for
older compatible Intel GPUs. In the ION Vulkan candidate only, select it
along with existing ANV and RADV. This is not a claim that every Intel GPU
supports Vulkan.

## Build isolation

Use the existing LibreELEC BUILD_SUFFIX mechanism (config/path and
config/functions) with exactly BUILD_SUFFIX=ion-vulkan. This creates a
separate build/stamp/toolchain tree and persists the profile in .build.conf.
The normal ION image still uses VULKAN=no. A separate tree is a validation
step, not a second final distribution. Check free disk space before building.

For example, from a configured build container at the repository root:

    BUILD_SUFFIX=ion-vulkan PROJECT=Generic DEVICE=ION-legacy ARCH=x86_64 scripts/build mesa

The target compile is not yet executed. Use the project's usual logging
and performance settings. Do not mix the candidate's artifacts into the
existing standard build. Verify loader/ICD files and run vulkaninfo on
supported Intel/AMD hardware before promoting the profile.

Host preflight: default and unrelated suffix preserve X11/OpenGL, all existing
Gallium drivers and VAAPI/VDPAU; ion-vulkan selects amd,intel,intel_hasvk.
Generic is unchanged. Existing GPU and NVDEC probe isolation tests pass.
The diagnostic now queries Vulkan device inventory only when vulkaninfo
and timeout are present. Physical accelerators and actual decode/playback
require further validation; no global Vulkan driver override is set.

## NVIDIA follow-up

Mesa NVK plus Zink is the modern Nouveau OpenGL/Vulkan path for Turing
and newer, and NVK also targets older supported generations:
https://docs.mesa3d.org/drivers/nvk.html

Mesa 26.3.2 requires Rust >=1.85, Meson >=1.7, suitable bindgen >=0.71.1
and libelf for NVK. The branch already carries Rust 1.100.1 and
bindgen-cli 0.73.2 recipes, but Mesa's cross-Rust Meson wiring and NVK/Zink
dependencies must be verified before enabling them. Their presence does
not prove a working cross-build. NVIDIA 340/580 and all current OpenGL
driver selection remain unchanged. Vulkan does not itself guarantee
hardware video decoding or HDR/Dolby Vision signaling.

YBLOD's Dolby Vision engine, matching patch series, and GBM/GLES display
adapter need a separate integration design and actual display tests.
