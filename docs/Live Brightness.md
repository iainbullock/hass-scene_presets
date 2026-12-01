# Live brightness for dynamic scenes

Use `scene_presets.update_dynamic_scene_brightness` to adjust running scenes
without selecting a new preset or restarting the animation. This is a service
API; the panel brightness control still configures the next scene start.

```yaml
action: scene_presets.update_dynamic_scene_brightness
data:
  targets:
    entity_id:
      - light.example
  brightness: 128
  transition: 0.3
```

Alternatively, replace `targets` with `id: <scene UUID>` from
`scene_presets.get_dynamic_scenes`. Supply exactly one of `id` or `targets`.
Targets use the same entity, group, device, area, floor, label and exclusion
resolution as the existing services. Any overlap selects the **whole scene**,
including its other lights. Multiple matching scenes are updated once each.
An unknown ID or targets matching no running scenes are a no-op; omitting a
selection is an error. There is no implicit "all scenes" selection.

`brightness` is a required integer from 1 through 255. Zero is deliberately
excluded: use the light services to turn lights off. `transition` defaults to
zero and accepts seconds from 0 through 300, including fractions. It applies
only to this adjustment, leaving the scene's colour transition unchanged.

The adjustment sends only brightness and transition, preserving current colour.
It commands only dimmable lights whose HA state is `on` at dispatch; off,
unavailable, unknown and missing entities are skipped. The stored brightness is
updated even when no lights currently qualify. Future colour iterations use it.
As with other light services, a simultaneous external light command can race
with HA's state snapshot; device handling and physical response are not atomic.

The same scene ID, task, preset, shuffle settings, interval and current sleep
remain in place. There is no new initial iteration or palette shuffle. Colour
iterations and brightness updates share a per-scene lock. Dynamic colour calls
wait for HA light handlers before releasing that lock, preventing a previously
scheduled old-brightness command from overtaking the update. This waits for
service completion, not the physical transition to finish. Slow handlers can
delay an update or the next interval; independent scenes use independent locks.
Static preset calls retain their existing nonblocking behavior.

Updates queued for a scene stopped or replaced while waiting do not start it
again or affect its replacement. As before, dynamic scenes are not persistent
across HA restarts, and naturally stop when a later colour iteration finds all
their lights off.

## Local regression tests

Use Python 3.12 or later in an isolated environment:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests exercise the actual service schema, registration, manager, dynamic
loop and preset command generation with fake HA boundaries. They need no live
HA instance and issue no device commands. HA registry resolution and physical
bulb behavior still require integration testing.

## Optional live verification

On an approved test installation, start a scene containing two lights with a
long interval. Record its ID and parameters using `get_dynamic_scenes`. Adjust
brightness by ID, confirm the immediate brightness-only change, then wait for
the next colour change and confirm the brightness persists. Turn one light off
and repeat; it must stay off. Check that ID, interval and transition stay the
same and colour timing is not reset. Repeat with overlapping targets and two
separate scenes; only matching whole scenes should change. Exercise rapid
slider changes, a stop during an update, and unavailable/missing entities.
No live test or installation is implied by the local test suite.
