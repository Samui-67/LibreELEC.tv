# U501: supply pinned SDK build-only Python modules

U500 log 20261223-111542: 26.08 SDK installed successfully, Mesa
25.1.9 SHA256 verified, C23 patch applied, custom extension metadata
validly initialized. SDK commit
70c90e913d4355dc4295e354e5ea9e163317782fbbf9795ece52f96079637dce;
runtime commit
55c0997eecae4eeeb6701b6f95c830388eee17280bb4d9e48f5e50368200188b.
Failure before Meson: ModuleNotFoundError: No module named 'yaml'.

U501 reuses previously pinned Python source archives from the LibreELEC
package recipes (pyyaml 6.0.3, Mako 1.4.3, MarkupSafe 3.0.4); checks
each hash and makes only their Python module directories available via
PYTHONPATH in the SDK build. No pip downloads or installation inside the
sandbox, no Python binary modules from the native host, and no new
runtime dependency in the GL extension. Existing SDKs are reused.
Shell syntax checked; actual Mesa compile remains pending.
Run scripts/ion-r300-flatpak-build --install-sdk again, or specify branch.
