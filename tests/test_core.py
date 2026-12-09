import json
import tempfile
import unittest
from pathlib import Path
from random import Random

from core.behavior import Behavior
from core.needs import Needs
from core.persistence import FutureSaveError, SaveStore, decode
from core.pet import Pet
from core.state_machine import State


class NeedsTests(unittest.TestCase):
    def test_offline_is_capped_and_nonfatal(self):
        needs = Needs()
        needs.advance(365 * 86400, offline=True)
        self.assertAlmostEqual(needs.satiety, 57)
        needs = Needs(satiety=0, hygiene=0, health=16)
        needs.advance(365 * 86400, offline=True)
        self.assertEqual(needs.health, 15)

    def test_sleep_recovers_energy(self):
        needs = Needs(energy=30)
        needs.advance(180, sleeping=True)
        self.assertEqual(needs.energy, 60)


class BehaviorTests(unittest.TestCase):
    def test_curiosity_requires_an_approach(self):
        behavior = Behavior(Pet(), 100, Random(1))
        behavior.tick(101, cursor_near=True)
        self.assertIs(behavior.fsm.state, State.CURIOUS)
        behavior.tick(104, cursor_near=True)
        behavior.tick(105, cursor_near=True)
        self.assertIs(behavior.fsm.state, State.IDLE)

    def test_tired_pet_yawns_then_sleeps(self):
        pet = Pet(needs=Needs(energy=20))
        behavior = Behavior(pet, 100, Random(1))
        behavior.tick(101, cursor_near=False)
        self.assertIs(behavior.fsm.state, State.YAWNING)
        behavior.tick(103, cursor_near=False)
        self.assertIs(behavior.fsm.state, State.SLEEPING)

    def test_quiet_prevents_roaming(self):
        pet = Pet()
        pet.settings.quiet = True
        behavior = Behavior(pet, 100, Random(1))
        behavior.tick(116, cursor_near=True)
        self.assertIs(behavior.fsm.state, State.SITTING)

    def test_fall_height_and_faint_duration(self):
        behavior = Behavior(Pet(), 100, Random(1))
        behavior.land(100, 179)
        self.assertIs(behavior.fsm.state, State.LANDING)
        behavior.land(101, 180)
        self.assertIs(behavior.fsm.state, State.FAINTED)
        behavior.tick(103.99, cursor_near=True)
        self.assertIs(behavior.fsm.state, State.FAINTED)
        behavior.tick(104, cursor_near=True)
        self.assertIs(behavior.fsm.state, State.IDLE)

    def test_care_unlocks_leaf(self):
        pet = Pet()
        for _ in range(5):
            pet.care("love")
        self.assertIn("leaf", pet.inventory)
        self.assertEqual(pet.needs.bond, 20)


class SaveTests(unittest.TestCase):
    def test_roundtrip_and_corrupt_main_restores_backup(self):
        with tempfile.TemporaryDirectory() as folder:
            store = SaveStore(Path(folder))
            store.save(Pet(name="Pofuduk", position=(-200, 35), last_active=100))
            store.save(Pet(name="Yeni", last_active=100))
            self.assertEqual(store.load(now=100).name, "Yeni")
            store.path.write_text("{broken", encoding="utf-8")
            restored = store.load(now=100)
            self.assertEqual(restored.name, "Pofuduk")
            self.assertEqual(restored.position, (-200, 35))
            store.save(restored)
            self.assertEqual(store.load(now=100).name, "Pofuduk")
            self.assertEqual(json.loads(store.backup.read_bytes())["pet"]["name"], "Pofuduk")

    def test_future_save_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            store = SaveStore(Path(folder))
            source = b'{"version":999,"pet":{}}'
            store.path.write_bytes(source)
            with self.assertRaises(FutureSaveError):
                store.load()
            with self.assertRaises(FutureSaveError):
                store.save(Pet())
            self.assertEqual(store.path.read_bytes(), source)

    def test_malformed_fields_use_defaults(self):
        pet = decode({"version": 1, "pet": {
            "name": "\n\0", "settings": {"quiet": 1, "size": -1},
            "needs": {"satiety": float("nan")}, "inventory": [{}, 42, "leaf"],
            "outfit": 12, "position": [False, 5],
        }})
        self.assertEqual(pet.name, "Popo")
        self.assertEqual(pet.settings.size, 100)
        self.assertFalse(pet.settings.quiet)
        self.assertEqual(pet.needs.satiety, 85)
        self.assertEqual(pet.inventory, ["leaf", "plain"])
        self.assertIsNone(pet.position)
