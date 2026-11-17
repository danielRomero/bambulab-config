"""Tests estructurales de los presets: formato, nombres, claves y políticas.

Rápidos, sin slicer: `python3 -m unittest discover -s tests -t . -v`
"""
from __future__ import annotations

import difflib
import json
import re
import subprocess
import unittest

from tests import support as S

FILAMENT_NAME_RE = re.compile(r"^A1 · [^·]+$")
PROCESS_NAME_RE = re.compile(r"^A1 · [^·]+ · [^·]+$")


class TestFormato(unittest.TestCase):
    """Los JSON se editan a mano: mismo formato siempre, diffs limpios."""

    def test_json_valido_y_formato(self):
        for path, data in S.repo_presets():
            with self.subTest(preset=path.name):
                raw = path.read_text(encoding="utf-8")
                deseado = (
                    json.dumps(data, ensure_ascii=False, indent=4, sort_keys=True) + "\n"
                )
                self.assertEqual(
                    raw,
                    deseado,
                    f"{path.name}: se espera indentación de 4 espacios, claves "
                    "ordenadas, sin escapes ASCII y salto de línea final",
                )

    def test_valores_str_o_lista_de_str(self):
        for path, data in S.repo_presets():
            for key, value in data.items():
                with self.subTest(preset=path.name, clave=key):
                    if isinstance(value, list):
                        self.assertTrue(value, f"{path.name}: '{key}' vacío")
                        for item in value:
                            self.assertIsInstance(item, str, f"{path.name}: {key}")
                    else:
                        self.assertIsInstance(value, str, f"{path.name}: {key}")


class TestNombres(unittest.TestCase):
    def test_fichero_y_name_coinciden(self):
        for path, data in S.repo_presets():
            with self.subTest(preset=path.name):
                self.assertEqual(path.stem, data.get("name"))

    def test_convencion_de_nombres(self):
        for path in S.FILAMENT_PRESETS:
            data = S.load_json(path)
            with self.subTest(preset=path.stem):
                self.assertRegex(data["name"], FILAMENT_NAME_RE)
                self.assertEqual(data.get("filament_settings_id"), [data["name"]])
        for path in S.PROCESS_PRESETS:
            data = S.load_json(path)
            with self.subTest(preset=path.stem):
                self.assertRegex(data["name"], PROCESS_NAME_RE)
                self.assertEqual(data.get("print_settings_id"), data["name"])

    def test_nombres_unicos(self):
        nombres = [data["name"] for _, data in S.repo_presets()]
        self.assertEqual(len(nombres), len(set(nombres)), "hay nombres repetidos")


class TestHerencia(unittest.TestCase):
    def test_inherits_declarado(self):
        for path, data in S.repo_presets():
            with self.subTest(preset=path.name):
                self.assertIsInstance(data.get("inherits"), str)
                self.assertTrue(data["inherits"].strip())

    @unittest.skipUnless(S.slicer_available(), "slicer no instalado")
    def test_inherits_existe_en_el_slicer(self):
        index = S.profile_index()
        for path, data in S.repo_presets():
            with self.subTest(preset=path.name):
                self.assertIn(
                    data["inherits"],
                    index,
                    f"{path.name}: '{data['inherits']}' no existe en el slicer "
                    "(¿cambió de nombre en una versión nueva?)",
                )

    @unittest.skipUnless(S.slicer_available(), "slicer no instalado")
    def test_inherits_aplana(self):
        for path, _ in S.repo_presets():
            with self.subTest(preset=path.name):
                plano = S.flatten_preset(path)
                self.assertGreater(len(plano), 50, "el perfil aplanado quedó vacío")
                self.assertNotIn("inherits", plano)


class TestClaves(unittest.TestCase):
    @unittest.skipUnless(
        S.slicer_binary() is not None,
        "no se encuentra el binario del slicer",
    )
    def test_claves_conocidas_por_el_slicer(self):
        conocidas = S.known_config_keys()
        self.assertGreater(len(conocidas), 500, "no se pudieron leer las claves")
        for path, data in S.repo_presets():
            desconocidas = [k for k in data if k not in conocidas]
            with self.subTest(preset=path.name):
                sugerencias = {
                    k: difflib.get_close_matches(k, conocidas, n=2) for k in desconocidas
                }
                self.assertEqual(
                    desconocidas,
                    [],
                    f"{path.name}: claves que el slicer no conoce (typos) "
                    f"(¿quizá {sugerencias}?)",
                )

    def test_sin_claves_legacy_ni_pressure_advance(self):
        prohibidas = {
            "only_one_wall_top": "clave legacy; usar top_one_wall_type",
            "pressure_advance": "el slicer la ignora en impresoras Bambu",
            "enable_pressure_advance": "el slicer la ignora en impresoras Bambu",
        }
        for path, data in S.repo_presets():
            for key, motivo in prohibidas.items():
                with self.subTest(preset=path.name, clave=key):
                    self.assertNotIn(key, data, f"{path.name}: {motivo}")

    def test_proceso_no_pisa_ajustes_de_filamento(self):
        for path in S.PROCESS_PRESETS:
            data = S.load_json(path)
            for key in data:
                if key.startswith("filament_") or key.startswith("nozzle_temperature"):
                    with self.subTest(preset=path.name, clave=key):
                        self.fail(
                            f"{path.name}: '{key}' pertenece al filamento, no al proceso"
                        )


class TestPoliticas(unittest.TestCase):
    """Decisiones documentadas en AGENTS.md que no queremos perder."""

    def test_fuzzy_skin_solo_por_objeto(self):
        for path in S.PROCESS_PRESETS:
            data = S.load_json(path)
            with self.subTest(preset=path.name):
                self.assertEqual(
                    data.get("fuzzy_skin", "none"),
                    "none",
                    "el fuzzy skin del preset texturiza todas las piezas: "
                    "se aplica por objeto en Bambu Studio",
                )

    def test_scarf_coherente(self):
        esperado = {
            "A1 · PLA · Decorativo": "external",
            "A1 · PLA · Funcional": "none",
            "A1 · PLA · Miniatura 0.4": "none",
            "A1 · TPU · Lento": "none",
        }
        for path in S.PROCESS_PRESETS:
            data = S.load_json(path)
            with self.subTest(preset=path.name):
                self.assertEqual(
                    data.get("override_filament_scarf_seam_setting"),
                    "1",
                    "el proceso debe fijar el scarf explícitamente",
                )
                self.assertIn(data.get("seam_slope_type"), {"none", "external"})
                self.assertEqual(
                    data["seam_slope_type"],
                    esperado[data["name"]],
                    "cambió la política de scarf de este proceso",
                )

    def test_ironing_decorativo(self):
        data = S.load_json(S.PRESETS_DIR / "process" / "A1 · PLA · Decorativo.json")
        self.assertEqual(data.get("ironing_type"), "top")
        self.assertEqual(
            data.get("ironing_pattern"),
            "archimedeanchords",
            "el patrón Archimedean es el elegido para el acabado; "
            "no confundir con 'archimedeanspiral', que el slicer ignora",
        )

    def test_flow_ratio_en_rango(self):
        for path in S.FILAMENT_PRESETS:
            data = S.load_json(path)
            flow = data.get("filament_flow_ratio")
            if flow is None:
                continue
            with self.subTest(preset=path.stem):
                valor = float(flow[0])
                self.assertGreaterEqual(valor, 0.90)
                self.assertLessEqual(valor, 1.10)

    def test_misma_version_en_todos(self):
        versiones = {data.get("version") for _, data in S.repo_presets()}
        self.assertEqual(versiones, {"2.8.2.61"}, f"versiones mezcladas: {versiones}")


class TestDocumentacion(unittest.TestCase):
    def test_presets_documentados(self):
        readme = (S.REPO / "README.md").read_text(encoding="utf-8")
        agents = (S.REPO / "AGENTS.md").read_text(encoding="utf-8")
        for _, data in S.repo_presets():
            nombre = data["name"]
            with self.subTest(preset=nombre):
                self.assertIn(nombre, readme, "falta en README.md")
                self.assertIn(nombre, agents, "falta en AGENTS.md")

    def test_agentes_menciona_la_version_del_slicer(self):
        agents = (S.REPO / "AGENTS.md").read_text(encoding="utf-8")
        self.assertRegex(agents, r"Bambu Studio: .*\*\*2\.\d+\.\d+\*\*")


class TestRepositorio(unittest.TestCase):
    def test_gitignore_cubre_datos_locales(self):
        gitignore = (S.REPO / ".gitignore").read_text(encoding="utf-8")
        for entrada in ("BambuStudio.conf", "archive/", "*.info"):
            with self.subTest(entrada=entrada):
                self.assertIn(entrada, gitignore)

    def test_no_hay_ficheros_sensibles_versionados(self):
        if not (S.REPO / ".git").is_dir():
            self.skipTest("no es un repositorio git")
        tracked = subprocess.run(
            ["git", "-C", str(S.REPO), "ls-files"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.splitlines()
        for name in tracked:
            with self.subTest(fichero=name):
                base = name.rsplit("/", 1)[-1]
                self.assertNotEqual(base, "BambuStudio.conf")
                self.assertFalse(base.endswith(".info"), "metadata del slicer")
                self.assertFalse(name.startswith("archive/"))

    def test_sin_secretos_en_ficheros_versionados(self):
        if not (S.REPO / ".git").is_dir():
            self.skipTest("no es un repositorio git")
        patrones = [
            (re.compile(r"access_code\s*[:=]\s*[\"']?[A-Za-z0-9]{6,}"), "access_code"),
            (re.compile(r"slicer_uuid\s*[:=]"), "slicer_uuid"),
            (re.compile(r"\b\d{10}\b"), "ID de cuenta de Bambu"),
            (re.compile(r"/home/[a-z]+/"), "ruta personal"),
        ]
        tracked = subprocess.run(
            ["git", "-C", str(S.REPO), "ls-files"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.splitlines()
        for name in tracked:
            path = S.REPO / name
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            for patron, etiqueta in patrones:
                with self.subTest(fichero=name, patron=etiqueta):
                    self.assertIsNone(
                        patron.search(text), f"{name}: posible {etiqueta}"
                    )


if __name__ == "__main__":
    unittest.main()
