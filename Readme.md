<div align="center">
    <img src="assets/logo/github_banner.svg" width="600" alt="scene_presets">
</div>
<br/>

This custom_component is an implementation of an idea not all too dissimilar to what the Philips Hue app calls Scenes.
Apart from that though, it has nothing to do with Hue. No bridge required.

Everything has been implemented entirely inside this custom_component, meaning that it works with every `light` entity.
No vendor restrictions. No need for special bridges.
And, most importantly, no account required :-)

## About this fork

This is [iainbullock's maintained fork](https://github.com/iainbullock/hass-scene_presets)
of [Hypfer's Scene Presets](https://github.com/Hypfer/hass-scene_presets).
It adds live brightness adjustment for running dynamic scenes.
**Original integration by [Hypfer](https://github.com/Hypfer) and contributors.
This fork is maintained by [iainbullock](https://github.com/iainbullock).**

In Home Assistant Marketplace, look for **Scene Presets (iainbullock fork)**.
The integration itself keeps the `scene_presets` domain and Scene Presets name,
so service calls remain compatible. This repository is independent of other
integrations maintained under the same GitHub account.

See [fork installation and maintenance](./docs/Fork%20Maintenance.md) for releases,
migration from upstream, backups and keeping official changes up to date.

## Feedback and contributions

Bug reports and suggestions are welcome in this fork's
[Issues](https://github.com/iainbullock/hass-scene_presets/issues).
Please include the installed version, Home Assistant version, relevant light
models and a brief description of the behaviour you expected and observed.
Do not include credentials or private configuration.

Please open an issue to discuss a proposed contribution before preparing a
pull request. PR creation is normally restricted to repository collaborators
to keep review work manageable. You can link your fork, focused comparison or
patch in the issue; if a PR is appropriate, the maintainer can temporarily open
PR submissions. This does not require granting contributors write access.

## Development approach and validation

The implementation, tests and documentation for this fork's modifications were
generated primarily using OpenAI Codex under my direction. I specified the
required behaviour and reviewed the proposed approach and automated test
results. I have not independently reviewed every implementation detail.
Automated tests and Home Assistant validation pass, and I have physically tested
the changes on my own hardware for my use case. This does not establish
compatibility with other setups. This fork is shared openly for others who may
find it useful.

The live-brightness change has been tested on Home Assistant 2026.11.2 with
Zigbee2MQTT: a Philips Hue Play light and a three-light scene containing two
Philips Hue colour E27 bulbs and a Paulmann 291.45 bulb. Checks covered immediate
brightness changes, retention through later colour changes, whole-scene target
selection, an individually switched-off light staying off, and an independent
scene remaining unaffected. See the [test record](./docs/Validation.md) for scope
and limitations.

## Screenshots

![ui.png](./img/ui.png)

![service.png](./img/service.png)


## Installation

1. In Home Assistant 2026.11 or later, open **Settings > Marketplace > Add from link**.
2. Enter `https://github.com/iainbullock/hass-scene_presets` and add it as an integration.
3. Install a published release of **Scene Presets (iainbullock fork)**.
4. Restart Home Assistant when requested.
5. Under **Settings > Devices & services > Add integration**, search for **Scene Presets** and complete setup.

**Already using Hypfer's version?** Follow the migration checklist in
[Fork Maintenance](./docs/Fork%20Maintenance.md) first. Both repositories install
to the same directory; they must not independently manage updates to it.

You should now have a new item in your sidebar.

## Usage

The `scene_presets` component can either be used via its UI or by calling its services in automations, scripts etc.

It is compatible with any color-capable light entity. Additionally, it will also try its best to map colors to a matching
color temperature if it encounters a light that only features tunable white capabilities.


### UI Usage

To get to know what is possible, I'd recommend opening up the UI first and playing around for a bit.<br/>
For that, simply open the Home Assistant sidebar, navigate to "Scene Presets", select your lights and then click on a preset tile to apply it.

The UI will remember your favorite presets, your last selected targets and the last state of your tunables in your browser's local storage.<br/>
This means that it is persistent but not synced across devices.

The tunables section allows you to further customize how the preset should be applied.<br/>
In normal mode, you have the following options:
- Shuffle - Whether or not the colors should be shuffled before applying them to the provided list of targets
- Smart Shuffle - Attempt to create smooth color transitions when shuffling. See [the docs](./docs/Smart%20Shuffle.md) for more info
- Custom brightness - Override the brightness specified in the preset
- Custom transition - Default transition time in normal mode is 1s

#### Dynamic Scenes

If you enable the `dynamic` toggle, you will have `Dynamic Scenes`.<br/>
These are endless loops that apply the same preset with `smart shuffled` colors every `interval` with a `transition` as specified.

`Dynamic Scenes` can be useful to e.g. have ambient lighting that constantly changes but does so mostly unnoticeable.<br/>
For that effect to work, you of course need to pick suitably long durations for `interval` and `transition`.

You can see all active dynamic scenes at the top of the UI. To stop them, just tap them.

Furthermore, you should know that<br/>
- a dynamic scene will automatically stop once you turn off all lights it was active on.
- a dynamic scene will be stopped if a second one is started that would also interact with a light that is already part of the first one.
- if you turn off parts of the lights that are part of a dynamic scene, they will not be turned back on by it.
- dynamic scenes can put a lot of strain on your zigbee network if you pick many lights and very short intervals.
- dynamic scenes may suffer from different lights having different command delays. Picking a longer transition time helps to mask that.
- dynamic scenes do not survive a restart of home assistant. This is intentional.
- dynamic scenes will on first iteration always use a transition of 0.5s and no smart shuffle for instant results and to make sure to get all colors of the selected preset into the rotation.

### Service usage

The UI is not the only way to use this component. In fact, it too just calls the services provided by it.

You can use the services to e.g. bind scene presets to a button on a remote or someone entering a room or maybe even a voice command.

To make this easier, you can use the UI, do the action you'd like to do and then click on the robot icon on the top right.<br/>
This will then open a dialog that looks like this with a copy-pasteable service call for easy automation:

![last_action_payload.png](./img/last_action_payload.png)

Running dynamic scenes can also be dimmed immediately using
`scene_presets.update_dynamic_scene_brightness`, without restarting or changing
their colours. See [Live Brightness](./docs/Live%20Brightness.md) for selection
rules, examples and testing.

### Advanced usage

For advanced usage, use the Home Assistant DevTools and call the services provided by the custom_component directly.<br/>
Preset IDs can be found in the overview here: [assets](./custom_components/scene_presets/assets/Readme.md)

If you're a developer, you can also add your own presets by creating a json file.<br/>
Check the [docs page on that](./docs/Custom%20Presets.md) for more info.


## Docs

Check out the [./docs/](./docs) folder.

## Misc

Check out the [assets](./custom_components/scene_presets/assets/Readme.md) folder for a list with all presets available.
All of them have been manually extracted in a clean-room way by setting a group of lights to a scene and then noting the different x,y values + its name.
