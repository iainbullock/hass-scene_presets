"""Service/engine tests with real schemas and preset logic, fake HA boundaries.

Run: python -m unittest discover -s tests -v
"""
import asyncio
import importlib
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

import voluptuous as vol
import yaml

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components/scene_presets"


def module(name, **attributes):
    result = ModuleType(name)
    result.__dict__.update(attributes)
    sys.modules[name] = result
    return result


# No Home Assistant install or live instance is required. Keep these doubles
# under a test-only package name; the source files themselves are imported.
PACKAGE = "brightness_test_component"
module(PACKAGE, __path__=[str(COMPONENT)])
module(PACKAGE + ".file_utils", PRESET_DATA=json.loads(
    (COMPONENT / "presets.json").read_text(encoding="utf-8")))
module("homeassistant", __path__=[])
module("homeassistant.helpers", __path__=[])
cv = module("homeassistant.helpers.config_validation",
            empty_config_schema=lambda domain: vol.Schema(dict),
            string=str, boolean=bool)
module("homeassistant.core", HomeAssistant=object,
       SupportsResponse=SimpleNamespace(ONLY="only", OPTIONAL="optional"))
module("homeassistant.config_entries", ConfigEntry=object)
module(PACKAGE + ".color_temperature", find_closest_ct_match=lambda x, y: 3000)
module(PACKAGE + ".view", async_setup_view=AsyncMock(), async_remove_view=AsyncMock())
module(PACKAGE + ".websocket_api", async_setup_websocket_api=lambda *args: None)
module(PACKAGE + ".util", resolve_targets=lambda hass, targets: targets.get("entity_id", []))
engine = importlib.import_module(PACKAGE + ".dynamic_scenes")
presets = importlib.import_module(PACKAGE + ".presets")
spec = importlib.util.spec_from_file_location(PACKAGE + ".integration", COMPONENT / "__init__.py")
integration = importlib.util.module_from_spec(spec)
integration.__package__ = PACKAGE
spec.loader.exec_module(integration)


def state(value="on", modes=None):
    return SimpleNamespace(state=value, attributes={
        "supported_color_modes": modes if modes is not None else ["xy"],
        "xy_color": (0.3, 0.3),
    })


class BrightnessTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.states = {"light.a": state(), "light.b": state()}
        self.services = SimpleNamespace(async_call=AsyncMock(), async_register=self.register)
        self.hass = SimpleNamespace(states=SimpleNamespace(get=self.states.get),
                                    services=self.services, create_task=asyncio.create_task)
        self.manager = engine.DynamicSceneManager()
        self.handlers = {}
        self.preset = next(p["id"] for p in presets.PRESET_DATA["presets"])

    def register(self, domain, name, handler, **kwargs):
        self.handlers[name] = (handler, kwargs.get("schema"))

    async def asyncTearDown(self):
        tasks = [s._task for s in self.manager.get_all()]
        self.manager.stop_all()
        await asyncio.gather(*tasks, return_exceptions=True)

    async def scene(self, lights=None):
        data = self.manager.create_new(self.hass, {
            "preset_id": self.preset, "light_entity_ids": lights or ["light.a", "light.b"],
            "brightness": 180, "transition": 30, "shuffle": True,
        }, 3600)
        scene = self.manager.get_by_id(data["id"])
        # Wait for the initial iteration to settle, without a wall-clock sleep.
        async with scene._update_lock:
            pass
        for _ in range(4):
            await asyncio.sleep(0)
        async with scene._update_lock:
            pass
        self.services.async_call.reset_mock()
        return scene

    async def test_brightness_only_preserves_task_and_parameters(self):
        scene = await self.scene()
        task, scene_id = scene._task, scene.id
        before = {k: v for k, v in scene.parameters.items() if k != "brightness"}
        await self.manager.update_brightness(72, 0.2, scene_id=scene.id)
        self.assertIs(scene._task, task)
        self.assertEqual(scene.id, scene_id)
        self.assertEqual(scene.interval, 3600)
        self.assertEqual(before, {k: v for k, v in scene.parameters.items() if k != "brightness"})
        self.assertEqual(scene.parameters["brightness"], 72)
        self.assertEqual(self.services.async_call.await_count, 2)
        for call in self.services.async_call.await_args_list:
            self.assertEqual(set(call.args[2]), {"entity_id", "brightness", "transition"})
            self.assertEqual(call.args[2]["brightness"], 72)
            self.assertTrue(call.kwargs["blocking"])

    async def test_off_missing_unavailable_and_onoff_only_are_skipped(self):
        scene = await self.scene(["light.a", "light.b", "light.c", "light.d", "light.e"])
        self.states["light.b"] = state("off")
        self.states["light.c"] = state("unavailable")
        self.states["light.d"] = state(modes=["onoff"])
        await self.manager.update_brightness(50, 0, scene_id=scene.id)
        self.assertEqual(self.services.async_call.await_count, 1)
        self.assertEqual(self.services.async_call.await_args.args[2]["entity_id"], "light.a")

    async def test_targets_select_whole_scenes_once_and_leave_others_alone(self):
        first = await self.scene()
        second = await self.scene(["light.c"])
        await self.manager.update_brightness(65, 0, light_entity_ids=["light.a", "light.b", "light.a"])
        self.assertEqual(first.parameters["brightness"], 65)
        self.assertEqual(second.parameters["brightness"], 180)
        self.assertEqual(self.services.async_call.await_count, 2)
        self.services.async_call.reset_mock()
        await self.manager.update_brightness(90, 0, light_entity_ids=[])
        await self.manager.update_brightness(90, 0, scene_id="unknown")
        self.services.async_call.assert_not_awaited()

    async def test_target_selection_can_update_multiple_scenes(self):
        first = await self.scene(["light.a"])
        second = await self.scene(["light.b"])
        await self.manager.update_brightness(65, 0, light_entity_ids=["light.a", "light.b"])
        self.assertEqual([s.parameters["brightness"] for s in (first, second)], [65, 65])

    async def test_next_colour_iteration_retains_brightness_without_reset(self):
        scene = await self.scene()
        await scene.update_brightness(42, 0)
        self.services.async_call.reset_mock()
        scene._task.cancel()
        await asyncio.gather(scene._task, return_exceptions=True)
        # Drive two real loop iterations without waiting 3600 seconds.
        waits = 0
        async def tick(interval):
            nonlocal waits
            waits += 1
            if waits == 2:
                scene._running = False
        with patch.object(engine.asyncio, "sleep", tick):
            await scene._loop()
        self.assertEqual(waits, 2)
        self.assertEqual(self.services.async_call.await_count, 4)
        for call in self.services.async_call.await_args_list:
            self.assertEqual(call.args[2]["brightness"], 42)
            self.assertIn("xy_color", call.args[2])
            self.assertTrue(call.kwargs["blocking"])

    async def test_update_waits_for_inflight_colour_handler(self):
        entered, release = asyncio.Event(), asyncio.Event()
        async def delayed(*args, **kwargs):
            if "xy_color" in args[2]:
                entered.set()
                await release.wait()
        self.services.async_call.side_effect = delayed
        data = self.manager.create_new(self.hass, {
            "preset_id": self.preset, "light_entity_ids": ["light.a"],
            "brightness": 180, "transition": 30, "shuffle": True,
        }, 3600)
        await entered.wait()
        scene = self.manager.get_by_id(data["id"])
        update = asyncio.create_task(scene.update_brightness(25, 0))
        await asyncio.sleep(0)
        self.assertFalse(update.done())
        release.set()
        await update
        self.assertEqual([c.args[2]["brightness"] for c in self.services.async_call.await_args_list], [180, 25])

    async def test_concurrent_updates_are_serialized(self):
        scene = await self.scene()
        await asyncio.gather(scene.update_brightness(20, 0), scene.update_brightness(80, 0))
        self.assertEqual([c.args[2]["brightness"] for c in self.services.async_call.await_args_list], [20, 20, 80, 80])
        self.assertEqual(scene.parameters["brightness"], 80)

    async def test_stopped_scene_waiting_for_lock_does_not_send(self):
        scene = await self.scene()
        async with scene._update_lock:
            update = asyncio.create_task(self.manager.update_brightness(25, 0, scene_id=scene.id))
            await asyncio.sleep(0)
            await asyncio.sleep(0)
            self.manager.delete_by_id(scene.id)
        await update
        self.services.async_call.assert_not_awaited()

    async def test_update_does_not_wake_or_restart_interval_sleep(self):
        sleeping, resume = asyncio.Event(), asyncio.Event()
        intervals = []
        async def controlled_sleep(interval):
            intervals.append(interval)
            sleeping.set()
            await resume.wait()
        with patch.object(engine.asyncio, "sleep", controlled_sleep):
            data = self.manager.create_new(self.hass, {
                "preset_id": self.preset, "light_entity_ids": ["light.a"],
                "brightness": 180, "transition": 30, "shuffle": True,
            }, 35)
            scene = self.manager.get_by_id(data["id"])
            await sleeping.wait()
            task = scene._task
            await scene.update_brightness(55, 0)
            self.assertIs(task, scene._task)
            self.assertEqual(intervals, [35])
            self.assertEqual(self.services.async_call.await_count, 2)
            # Turn one light off before the next scheduled colour update.
            self.states["light.b"] = state("off")
            scene.parameters["light_entity_ids"].append("light.b")
            scene.parameters["light_entity_ids"].append("light.missing")
            resume.set()
            # The next sleep must yield rather than spin once resume is set.
            async def stop_after_iteration(interval):
                scene._running = False
            with patch.object(engine.asyncio, "sleep", stop_after_iteration):
                await task
            call = self.services.async_call.await_args
            self.assertEqual(call.args[2]["entity_id"], "light.a")
            self.assertEqual(call.args[2]["brightness"], 55)
            self.assertEqual(call.args[2]["transition"], 30)

    async def test_replacement_does_not_inherit_pending_old_scene_update(self):
        old = await self.scene(["light.a"])
        async with old._update_lock:
            update = asyncio.create_task(self.manager.update_brightness(25, 0, light_entity_ids=["light.a"]))
            await asyncio.sleep(0)
            await asyncio.sleep(0)
            self.manager.delete_by_id(old.id)
            replacement = await self.scene(["light.a"])
        await update
        self.assertEqual(replacement.parameters["brightness"], 180)
        self.services.async_call.assert_not_awaited()

    async def test_service_registration_and_resolved_target_routing(self):
        scene = await self.scene()
        with patch.object(integration, "dynamic_scene_manager", self.manager):
            await integration.async_setup(self.hass, {})
            handler, schema = self.handlers["update_dynamic_scene_brightness"]
            await handler(SimpleNamespace(data=schema({"targets": {"entity_id": ["light.a"]}, "brightness": 33})))
        self.assertEqual(scene.parameters["brightness"], 33)


class SchemaTests(unittest.TestCase):
    def test_valid_selection_and_defaults(self):
        schema = integration.UPDATE_DYNAMIC_SCENE_BRIGHTNESS_SCHEMA
        for selection in ({"id": "uuid"}, {"targets": {"entity_id": ["light.a"]}}):
            for brightness in (1, 255):
                result = schema(dict(selection, brightness=brightness))
                self.assertEqual(result["transition"], 0)

    def test_reject_invalid_or_ambiguous_calls(self):
        schema = integration.UPDATE_DYNAMIC_SCENE_BRIGHTNESS_SCHEMA
        invalid = [{"brightness": 20}, {"id": "a", "targets": {}, "brightness": 20},
                   {"id": "a"}, {"id": "a", "brightness": 20, "extra": True}]
        invalid += [{"id": "a", "brightness": value} for value in (0, -1, 256, 1.5, "20", None)]
        invalid += [{"id": "a", "brightness": 20, "transition": value} for value in (-1, 301, "bad", float("nan"), float("inf"))]
        for data in invalid:
            with self.subTest(data=data), self.assertRaises(vol.Invalid):
                schema(data)

    def test_service_metadata_matches_schema(self):
        services = yaml.safe_load((COMPONENT / "services.yaml").read_text())
        fields = services["update_dynamic_scene_brightness"]["fields"]
        self.assertEqual(set(fields), {"id", "targets", "brightness", "transition"})
        self.assertTrue(fields["brightness"]["required"])
