# Live-brightness validation

Validated on 1 December 2026. This records the tested use case, not a guarantee
for every Home Assistant installation, integration or light model.

## Automated checks

Fourteen regression tests exercise the actual service schema, registration,
manager, dynamic loop and preset command generation using fake HA boundaries.
They passed locally on Windows/Python 3.14.8 and in GitHub Actions on Python 3.12
and 3.14. They cover target selection, retained task/settings/brightness,
concurrent handlers, stopped/replaced scenes, and off/missing/unavailable lights.
Hassfest and Python syntax/whitespace checks passed for the feature and
Marketplace packaging. Check the final release commit's hosted results too.

The implementation and these tests were primarily AI-generated; the tests are
not an independent human code review. They do not execute a real HA instance.

## Physical and live HA checks

Environment: Home Assistant 2026.11.2, this fork's 2.5.0.post1 pre-release,
MQTT/Zigbee2MQTT, Philips Hue Play, two Philips Hue colour E27 1100 lm bulbs and
Paulmann 291.45. The maintainer observed the physical response on their hardware.

- On the Hue Play, brightness updates worked without an obvious animation
  restart and remained in place through later colour changes.
- An 80-second read-only observation sampled five times. Brightness stayed at 80,
  three XY colours were reported and the scene ID, parameters and interval stayed
  unchanged. No light commands were sent by this observer.
- A separate live test started all three Lounge bulbs at 180, then adjusted to 80
  by scene ID. All three retained 80 through two later colour changes. The first
  dimming adjustment left the reported colours unchanged.
- One light was switched off. Updating the scene to 160 by targeting one of the
  other lights updated both on lights, confirming whole-scene selection, while
  the off light remained off through another colour change.
- The independent Hue Play scene retained its ID, parameters and brightness
  throughout that test. The test scene was then stopped and starting Lounge
  light states were restored.
- The maintainer confirmed the physical behaviour matched the checks.

The scene used a 35-second interval and 30-second colour transition; brightness
adjustments in the automated live test used a 2-second transition.

## Limits

HA-reported states and physical observation do not establish the exact shuffled
colour sequence, internal task identity, or precise loop phase. Local regression
tests cover internal task retention separately. Other light models, providers,
HA versions and network conditions have not been physically validated. The
existing panel and a dashboard helper slider do not automatically call the new
live-brightness service; any such automation is separate from this feature.

All downloaded dashboard scene images and both uploaded backgrounds were
checked after the Marketplace migration. Their files matched the pre-migration
backup exactly. They are private HA assets outside this repository.
