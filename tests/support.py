"""Utilidades compartidas por los tests de presets.

Solo stdlib: los tests se ejecutan con `python3` sin instalar nada.
"""
from __future__ import annotations

import glob
import json
import os
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PRESETS_DIR = REPO / "presets"
FILAMENT_PRESETS = sorted((PRESETS_DIR / "filament").glob("*.json"))
PROCESS_PRESETS = sorted((PRESETS_DIR / "process").glob("*.json"))

APP_ID = "com.bambulab.BambuStudio"
HOME = Path.home()

# Claves que describen el preset, no la impresión: el gcode no las repite.
METADATA_KEYS = {
    "name",
    "from",
    "inherits",
    "version",
    "type",
    "instantiation",
    "setting_id",
    "description",
    "compatible_printers",
    "compatible_printers_condition",
    "compatible_prints",
    "compatible_prints_condition",
    "print_settings_id",
    "filament_settings_id",
    "filament_ids",
    "filament_extruder_variant",
    "print_extruder_variant",
    "print_extruder_id",
    "filament_notes",
}


def load_json(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def dump_json(data: dict, path: Path) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4, sort_keys=True)
        f.write("\n")


def repo_presets() -> list[tuple[Path, dict]]:
    return [(p, load_json(p)) for p in FILAMENT_PRESETS + PROCESS_PRESETS]


# --------------------------------------------------------------------------
# Perfiles del slicer instalado
# --------------------------------------------------------------------------


def slicer_profile_dirs() -> list[Path]:
    """Directorios de perfiles del slicer, por orden de prioridad."""
    candidates = [
        HOME / ".var/app" / APP_ID / "config/BambuStudio/system/BBL",
        HOME / ".local/share/flatpak/app" / APP_ID
        / "current/active/files/share/BambuStudio/profiles/BBL",
        Path("/var/lib/flatpak/app") / APP_ID
        / "current/active/files/share/BambuStudio/profiles/BBL",
    ]
    return [d for d in candidates if d.is_dir()]


def slicer_available() -> bool:
    return bool(slicer_profile_dirs())


@lru_cache(maxsize=1)
def profile_index() -> dict[str, Path]:
    """name -> fichero JSON de un perfil del slicer (system, luego flatpak)."""
    index: dict[str, Path] = {}
    for d in slicer_profile_dirs():
        for sub in ("filament", "process", "machine"):
            for f in sorted((d / sub).glob("*.json")):
                index.setdefault(f.stem, f)
    return index


def flatten(name: str, seen: set[str] | None = None) -> dict:
    """Devuelve el perfil `name` con todos sus `inherits` resueltos."""
    index = profile_index()
    seen = set() if seen is None else seen
    if name in seen or name not in index:
        return {}
    seen.add(name)
    data = load_json(index[name])
    out: dict = {}
    parent = data.get("inherits")
    for p in [parent] if isinstance(parent, str) else parent or []:
        out.update(flatten(p, seen))
    out.update(data)
    out.pop("inherits", None)
    out.setdefault("from", "User")
    out.setdefault("name", name)
    return out


def flatten_preset(path: Path) -> dict:
    """Aplana un preset del repo sobre los perfiles del slicer."""
    data = load_json(path)
    out: dict = {}
    parent = data.get("inherits")
    for p in [parent] if isinstance(parent, str) else parent or []:
        out.update(flatten(p))
    out.update(data)
    out.pop("inherits", None)
    return out


# --------------------------------------------------------------------------
# Claves válidas del slicer (para detectar typos)
# --------------------------------------------------------------------------


def slicer_binary() -> Path | None:
    patterns = [
        HOME / ".local/share/flatpak/app" / APP_ID / "current/active/files/bin/bambu-studio",
        Path("/var/lib/flatpak/app") / APP_ID / "current/active/files/bin/bambu-studio",
    ]
    for p in patterns:
        if p.is_file():
            return p
    for p in glob.glob(
        str(HOME / ".local/share/flatpak/app" / APP_ID / "*/active/files/bin/bambu-studio")
    ):
        return Path(p)
    return None


@lru_cache(maxsize=1)
def known_config_keys() -> set[str]:
    """Claves de configuración que conoce el slicer.

    Fuentes: JSON de los perfiles instalados + identificadores snake_case del
    binario (muchas claves no aparecen en los JSON, p. ej. `wall_sequence`).
    """
    keys: set[str] = set()
    for d in slicer_profile_dirs():
        for sub in ("filament", "process", "machine"):
            for f in (d / sub).glob("*.json"):
                try:
                    data = load_json(f)
                except (json.JSONDecodeError, OSError):
                    continue
                if isinstance(data, dict):
                    keys.update(data)

    binary = slicer_binary()
    strings = shutil.which("strings")
    if binary and strings:
        cache = _keys_cache_path(binary)
        cached = _read_keys_cache(cache, binary)
        if cached:
            keys.update(cached)
        else:
            out = subprocess.run(
                [strings, "-n", "4", str(binary)], capture_output=True, text=True
            ).stdout
            found: set[str] = set()
            for line in out.splitlines():
                if not (
                    line.isascii()
                    and line
                    and line[0].islower()
                    and line.replace("_", "").isalnum()
                    and 3 <= len(line) <= 60
                    and "_" in line
                ):
                    continue
                # Las cadenas se agrupan en el binario: de
                # `support_ironing_pattern` también sale `ironing_pattern`.
                parts = line.split("_")
                for i in range(len(parts) - 1):
                    sufijo = "_".join(parts[i:])
                    if len(sufijo) >= 3:
                        found.add(sufijo)
            keys.update(found)
            _write_keys_cache(cache, binary, found)
    return keys


def _keys_cache_path(binary: Path) -> Path:
    base = Path(os.environ.get("XDG_CACHE_HOME", HOME / ".cache"))
    return base / "bambu-config-tests" / "slicer-keys.txt"


def _read_keys_cache(path: Path, binary: Path) -> set[str]:
    try:
        stat = binary.stat()
        with open(path, encoding="utf-8") as f:
            header = f.readline().strip()
            if header != f"v2:{stat.st_mtime_ns}:{stat.st_size}":
                return set()
            return {line.strip() for line in f if line.strip()}
    except OSError:
        return set()


def _write_keys_cache(path: Path, binary: Path, keys: set[str]) -> None:
    try:
        stat = binary.stat()
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"v2:{stat.st_mtime_ns}:{stat.st_size}\n")
            f.writelines(f"{k}\n" for k in sorted(keys))
    except OSError:
        pass


# --------------------------------------------------------------------------
# Laminado real con el CLI del slicer
# --------------------------------------------------------------------------


def slicer_cli_available() -> bool:
    return bool(shutil.which("flatpak")) and slicer_available()


def slice_preset(
    stl: Path, process: Path, filament: Path, machine: str, workdir: Path
) -> tuple[dict, dict]:
    """Lamina `stl` con un preset del repo y devuelve (result.json, cabecera gcode)."""
    return slice_profiles(
        stl,
        flatten_preset(process),
        flatten_preset(filament),
        machine,
        workdir,
    )


def slice_profiles(
    stl: Path, process: dict, filament: dict, machine: str, workdir: Path
) -> tuple[dict, dict]:
    """Lamina `stl` con perfiles ya aplanados.

    El sandbox de flatpak no lee /tmp, así que `workdir` tiene que estar bajo $HOME.
    """
    workdir.mkdir(parents=True, exist_ok=True)
    flat_process = workdir / "process.json"
    flat_filament = workdir / "filament.json"
    flat_machine = workdir / "machine.json"
    dump_json(process, flat_process)
    dump_json(filament, flat_filament)
    dump_json(flatten(machine), flat_machine)

    outdir = workdir / "out"
    outdir.mkdir(exist_ok=True)

    subprocess.run(
        [
            "flatpak",
            "run",
            APP_ID,
            "--slice",
            "0",
            "--outputdir",
            str(outdir),
            "--load-settings",
            f"{flat_process};{flat_machine}",
            "--load-filaments",
            str(flat_filament),
            str(stl),
        ],
        capture_output=True,
        text=True,
        timeout=900,
        check=False,
    )

    result_path = outdir / "result.json"
    result = load_json(result_path) if result_path.exists() else {}
    gcode = outdir / "plate_1.gcode"
    params = gcode_params(gcode) if gcode.exists() else {}
    return result, params


def gcode_params(gcode: Path) -> dict[str, str]:
    """Primera aparición de cada `; clave = valor` de la cabecera del gcode."""
    params: dict[str, str] = {}
    with open(gcode, encoding="utf-8", errors="replace") as f:
        for line in f:
            if not line.startswith(";"):
                if line.strip():
                    break
                continue
            body = line[1:].strip()
            if " = " not in body:
                continue
            key, value = body.split(" = ", 1)
            params.setdefault(key, value)
    return params


def make_box_stl(path: Path, size=(30.0, 30.0, 40.0)) -> Path:
    """Caja simple centrada en XY, apoyada en Z=0 (mismo modelo que las mediciones)."""
    import struct

    dx, dy, dz = size
    x0, y0, z0 = -dx / 2, -dy / 2, 0.0
    x1, y1, z1 = x0 + dx, y0 + dy, z0 + dz
    v = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    faces = [
        (0, 1, 2), (0, 2, 3),
        (4, 6, 5), (4, 7, 6),
        (0, 4, 5), (0, 5, 1),
        (1, 5, 6), (1, 6, 2),
        (2, 6, 7), (2, 7, 3),
        (3, 7, 4), (3, 4, 0),
    ]

    def normal(a, b, c):
        u = [b[i] - a[i] for i in range(3)]
        w = [c[i] - a[i] for i in range(3)]
        n = [
            u[1] * w[2] - u[2] * w[1],
            u[2] * w[0] - u[0] * w[2],
            u[0] * w[1] - u[1] * w[0],
        ]
        m = sum(k * k for k in n) ** 0.5 or 1.0
        return [k / m for k in n]

    with open(path, "wb") as f:
        f.write(b"bambu-config tests: caja".ljust(80, b" "))
        f.write(struct.pack("<I", len(faces)))
        for a, b, c in faces:
            f.write(struct.pack("<3f", *normal(v[a], v[b], v[c])))
            for i in (a, b, c):
                f.write(struct.pack("<3f", *v[i]))
            f.write(b"\0\0")
    return path


def norm(value) -> str:
    """Normaliza un valor de preset para compararlo con la cabecera del gcode."""
    if isinstance(value, list):
        value = value[0] if len(value) == 1 else "|".join(str(v) for v in value)
    text = str(value).strip()
    if text.endswith("%"):
        text = text[:-1]
    try:
        number = float(text)
    except ValueError:
        return text
    return f"{number:g}"
