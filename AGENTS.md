# RG353V-PortMaster

- Use main as the shared development branch unless the owner explicitly asks for another branch.
- Root install.py, mods/, src/, tools/ and tests/ are the Stardew Valley addons. Keep the existing installer interface and mod identifiers stable.
- Independent games live under ports/<port-id>/. Keep their launchers, metadata, tests and packaging self-contained.
- Last Call BBS: work from ports/lastcallbbs/; run `python3 -m unittest discover -s tests -v`, `bash -n 'Last Call BBS.sh'`, `bash -n lastcallbbs/diagnose.bash`, `python3 tools/build_release.py` there.
- Root checks: `python3 -m unittest discover -s tests -v`, `sha256sum -c SHA256SUMS`, `bash -n tools/launcher-addon.sh`, `bash -n tools/rumble-helper`.
- Do not distribute commercial game assets, installers, save files or third-party runtime binaries. Preserve user data and rollback behavior.
- RG353V hardware-specific PWM and DMC settings require physical-device validation; do not claim hardware tests from CI alone.
- Update the relevant README, version/changelog and TASKS.md after changes. Keep components independently installable.
