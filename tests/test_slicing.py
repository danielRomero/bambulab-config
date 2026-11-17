"""Tests funcionales: el slicer aplica de verdad los ajustes del preset.

Lentos (~30 s) porque laminan de verdad con el CLI de Bambu Studio. Se saltan si
el slicer no está instalado.
"""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from tests import support as S

MACHINE = "Bambu Lab A1 0.4 nozzle"

# preset de proceso -> (filament, perfil base, máximo tiempo relativo al base)
CASES = {
    "A1 · PLA · Decorativo": ("A1 · eSUN PLA+", "0.12mm Fine @BBL A1", 1.20),
    "A1 · PLA · Funcional": ("A1 · eSUN PLA+", "0.20mm Strength @BBL A1", 1.10),
    "A1 · PLA · Miniatura 0.4": ("A1 · eSUN PLA+", "0.08mm Extra Fine @BBL A1", 1.25),
    "A1 · TPU · Lento": ("A1 · Geeetech TPU", "0.20mm Standard @BBL A1", 1.40),
}

FILAMENT_BASE_PROCESS = "0.20mm Standard @BBL A1"


def preset_path(name: str) -> Path:
    for path, _ in S.repo_presets():
        if path.stem == name:
            return path
    raise AssertionError(f"no existe el preset {name}")


@unittest.skipUnless(S.slicer_cli_available(), "slicer/flatpak no disponible")
class TestLaminado(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix=".bambu-tests-", dir=S.HOME))
        cls.stl = S.make_box_stl(cls.tmp / "box.stl")
        cls.slices: dict[str, tuple[dict, dict]] = {}
        cls.bases: dict[str, float] = {}

        for name, (filament, base, _) in CASES.items():
            work = cls.tmp / name.replace(" ", "_").replace("·", "-")
            cls.slices[name] = S.slice_preset(
                cls.stl, preset_path(name), preset_path(filament), MACHINE, work
            )

            base_work = work / "base"
            result, _ = S.slice_profiles(
                cls.stl, S.flatten(base), S.flatten_preset(preset_path(filament)),
                MACHINE, base_work,
            )
            plates = result.get("sliced_plates") or [{}]
            cls.bases[base] = plates[0].get("total_predication", 0.0)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_laminado_correcto(self):
        for name in CASES:
            with self.subTest(preset=name):
                result, params = self.slices[name]
                self.assertEqual(
                    result.get("return_code"),
                    0,
                    f"{name}: {result.get('error_string')}",
                )
                self.assertTrue(params, "no se generó el gcode")

    def test_ajustes_efectivos_en_el_gcode(self):
        """Cada clave del preset debe aparecer aplicada en la cabecera del gcode.

        Si una clave está mal escrita o el slicer la rechaza, se queda con el
        valor del perfil base y este test lo detecta.
        """
        for name in CASES:
            data = S.load_json(preset_path(name))
            _, params = self.slices[name]
            for key, value in data.items():
                if key in S.METADATA_KEYS:
                    continue
                with self.subTest(preset=name, clave=key):
                    self.assertTrue(
                        key in params,
                        f"{name}: el slicer no aplicó '{key}' (¿clave inválida?)",
                    )
                    self.assertEqual(
                        S.norm(params[key]),
                        S.norm(value),
                        f"{name}: '{key}' quedó en {params[key]!r}",
                    )

    def test_ajustes_de_filamento_en_el_gcode(self):
        base = S.flatten(FILAMENT_BASE_PROCESS)
        for name in [p.stem for p in S.FILAMENT_PRESETS]:
            data = S.load_json(preset_path(name))
            work = self.tmp / ("fil-" + name.replace(" ", "_").replace("·", "-"))
            result, params = S.slice_profiles(
                self.stl, base, S.flatten_preset(preset_path(name)), MACHINE, work
            )
            with self.subTest(preset=name):
                self.assertEqual(
                    result.get("return_code"), 0, result.get("error_string")
                )
            for key, value in data.items():
                if key in S.METADATA_KEYS:
                    continue
                with self.subTest(preset=name, clave=key):
                    self.assertTrue(
                        key in params, f"{name}: el slicer no aplicó '{key}'"
                    )
                    self.assertEqual(S.norm(params[key]), S.norm(value))

    def test_tiempo_bajo_control(self):
        for name, (_, base, max_ratio) in CASES.items():
            result, _ = self.slices[name]
            plates = result.get("sliced_plates") or [{}]
            tiempo = plates[0].get("total_predication", 0.0)
            base_time = self.bases.get(base, 0.0)
            with self.subTest(preset=name):
                self.assertGreater(tiempo, 0)
                self.assertGreater(base_time, 0)
                ratio = tiempo / base_time
                self.assertLessEqual(
                    ratio,
                    max_ratio,
                    f"{name}: {tiempo / 60:.1f} min es {ratio:.2f}× el base "
                    f"({base_time / 60:.1f} min); límite {max_ratio:.2f}×",
                )


if __name__ == "__main__":
    unittest.main()
