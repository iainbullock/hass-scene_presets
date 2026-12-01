# Fork installation and maintenance

This repository maintains Scene Presets with live dynamic-scene brightness.
It is a separate Marketplace repository from upstream and from any other
integration owned by iainbullock. The original project remains
https://github.com/Hypfer/hass-scene_presets .

## Marketplace packaging

- Repository: `https://github.com/iainbullock/hass-scene_presets`.
- Marketplace name: `Scene Presets (iainbullock fork)`.
- Integration domain: `scene_presets`, unchanged for service compatibility.
- Minimum Home Assistant: `2026.11.0`, inherited from upstream.
- First pre-release: `2.5.0.post1`; first full release: `2.5.0.post2`, both based on upstream 2.5.0.
- `hacs.json` preserves the integration's `userdata` directory across updates.
- No extra ZIP asset or frontend build is required for this backend patch; the
  existing frontend bundle is already committed.

Add this public repository by link under Settings > Marketplace. It does not
need to be submitted to the shared Marketplace catalog for personal use.
Marketplace may ask you to connect GitHub to read custom repositories.
When the fork has no eligible regular release, Marketplace may offer the default
branch commit even with pre-releases disabled. For the testing release, enable
pre-releases and select `2.5.0.post1` explicitly; for the first full release select
`2.5.0.post2`. Do not treat disabling pre-releases as blocking branch installs.

## Migrating an existing upstream installation

Do not install both sources and leave both offering updates to `scene_presets`.
Marketplace does not provide a verified one-click source-transfer procedure.
Use its supported uninstall/install operations with a backup and maintenance
window. Do not edit Marketplace's `.storage` files while Home Assistant runs.

1. Record the current version and configuration. Back up the integration folder,
   including `userdata`, plus the dashboard and any separately stored images.
2. Identify entities, devices and settings belonging to the integration setup
   before removing it; do not assume every installation has none.
3. Add this repository by link so its release is ready to install.
4. Remove the upstream Scene Presets integration setup, then uninstall its
   package through Marketplace. Read any entity/device deletion confirmation.
5. Install this fork's published release. Restore custom `userdata` from your
   backup if uninstall removed it; update preservation is not an uninstall backup.
6. Restart Home Assistant when requested and add the Scene Presets integration
   again. Check its reported version and registered actions.
7. Confirm only this fork offers updates for the installed integration. Verify
   dashboard references, images, scripts and automations, then test a controlled
   dynamic scene with the [live brightness service](./Live%20Brightness.md).

Dashboard images under `/config/www/` and uploaded HA image files are outside
this integration's directory. Keep them in your own HA backups; do not publish
personal dashboard assets in this repository. Preserve their existing URLs.
Removing an integration setup is different from deleting its light providers,
which are outside this migration.

If verification fails, restore the original integration files and its saved
configuration from the backup and restart Home Assistant. Restore Marketplace
ownership consistently too; do not leave a failed fork install offering updates
for restored upstream code.

## Releases

Use PEP 440 post-release versions to distinguish this fork, for example
`2.5.0.post1`, `2.5.0.post2`. When rebasing the maintained distribution on a new
upstream release, use that version as the base, for example `2.6.0.post1`.
A version identifies reviewed source, not just the upstream version string.

1. Open a packaging/release PR against this fork's `master`.
2. Set `manifest.json` version and prepare release notes together.
3. Run local tests and review the hosted Python and Hassfest checks.
4. After review and merge, publish a GitHub release targeting the exact merged
   commit, with its tag equal to the manifest version. A tag alone is insufficient.
5. Install that release from Marketplace; do not expect merging a PR to deploy it.
6. Restart HA when requested and perform live verification.

Example after an approved merge and release publication:

```powershell
gh release create 2.5.0.post2 --repo iainbullock/hass-scene_presets --target <reviewed-merge-SHA> --title "2.5.0.post2: live dynamic-scene brightness" --notes-file docs/releases/2.5.0.post2.md
```

Publishing a release, installing it and restarting HA are separate steps.
Release notes must describe actual checks and limitations. The completed scoped
physical checks are recorded in [Validation](./Validation.md).

## Keeping feature contributions separate

`master` is the maintained distribution, including fork packaging. Keep reusable
features on branches based on `upstream/master`. The existing
`feature/live-dynamic-scene-brightness` branch contains the feature, tests and
API documentation without this fork's packaging changes. Retain it after merge.
Do not merge the packaged fork master back into that contribution branch.

For official updates, fetch upstream, create a maintenance branch from fork
master, merge `upstream/master`, resolve conflicts, retain fork metadata, test,
and review a PR into fork master before publishing a new fork release. These
updates do not arrive automatically through Marketplace while using the fork.

An upstream PR would compare the focused feature branch with upstream master.
Check that comparison before submission. Upstream currently has pull requests
disabled, so contribution is conditional on its maintainer enabling them.
