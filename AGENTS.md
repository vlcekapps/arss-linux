# ARSS Linux project rules

- The application is accessibility-first. Every user action must remain reachable by keyboard and Orca, without relying on icons, colour, pointer gestures, hover, or context menus alone.
- Prefer standard GTK 4/libadwaita widgets and their native AT-SPI semantics. Any custom accessible role, state, name, relation, announcement, or focus change needs a test or a documented manual Orca check.
- Keep the domain, parser, storage, directory, guide, monitor and playback policy modules independent of GTK wherever practical.
- Unit tests must be deterministic and offline. Put explicitly requested live endpoint checks behind `ARSS_RUN_LIVE_TESTS=1`.
- Preserve feed and OPML security limits, HTTPS downgrade protection, XML DTD/entity rejection, and atomic persistence.
- Articles always open in the external browser. Podcast playback is internal and continues when its window/application loses focus; it stops when the player/application closes and pauses only on an explicit user/MPRIS command or a genuine audio-session interruption.
- Do not add autostart, a user systemd service/timer, or background operation after the app closes without an explicit user opt-in design.
- Notification feedback is owned by GNOME through `GNotification`; do not bundle or play application-specific notification audio.
- Preserve the project license as GPL-3.0-or-later and retain the CC0 notice for the bundled RSS directory.
- Never change or test against the Android Debug/Production packages or connected devices from this Linux repository.
- For each source, interface, packaging, bug fix or feature change, build and test the final source on Sona Linux, Fedora 44 and Fedora 45. Run the relevant unit, metadata, GUI and accessibility checks in isolated environments. Keep the Sona package and its installation instructions in sync with application changes.
- Build separate upgradeable RPMs in Fedora 44 and Fedora 45 using each release's native Python and RPM macros. Verify installation and the Python module path on both releases. Check upgrades where a previous RPM exists. Run `tools/check-fedora-rpms.sh` with both binary RPMs in the output directory. Report the absolute path and SHA-256 of each binary RPM and the result of the Sona checks.
- Bump the upstream version for a user-visible release and reset the RPM Release to 1. For a packaging change to the same version, increment the default `arss_release` in `packaging/arss.spec` for both builds.
