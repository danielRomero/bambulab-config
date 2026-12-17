# Contexto técnico — Bambu Studio (Bambu Lab A1)

> Notas para sesiones de IA: estado de la máquina, decisiones tomadas y detalles que no
> se deducen del repo. El `README.md` explica **cómo se usa** (importar, guardar cambios);
> aquí está el **porqué**.

## Máquina y entorno

- Impresora: **Bambu Lab A1**, boquilla 0.4, placa **PEI texturizada**.
- Fedora 44, KDE Wayland. CPU Broadwell 2c/4t, 7.6 GB RAM.
- Bambu Studio: Flatpak oficial `com.bambulab.BambuStudio` **2.9.2** (build `02.09.02.65`,
  Flathub 2026-11-24), con override `--socket=wayland`. Los presets llevan
  `version: 2.8.2.61` y se importan sin avisos. La caché de claves de los tests
  (`~/.cache/bambu-config-tests/`) se regeneró con el binario 2.9.2 (2026-12-17).
- Datos del slicer (Flatpak): `~/.var/app/com.bambulab.BambuStudio/`.
- El slicer sube la CPU a 93–100 °C → **cerrarlo** cuando no se esté usando.

## Repo y flujo de trabajo

- Ubicación: `~/code/bambu-config/` · remoto público: `github.com/danielRomero/bambulab-config`.
- Contenido versionado: `presets/filament/` (4 JSON), `presets/process/` (4 JSON),
  `AGENTS.md`, `README.md`.
- **No versionado a propósito**:
  - `BambuStudio.conf`: contiene el `access_code` LAN y el número de serie. Se conserva
    una copia local (ignorada) como **documentación del estado de la máquina** (AMS,
    `calis`, última config); se refresca con `cp` y nunca se commitea tal cual.
    Si falta tras un clone, Bambu Studio la regenera sola.
  - `archive/`: backup de los presets anteriores al renombrado. Ignorado y **no borrar**:
    no existe otra copia.
  - `*.info`: metadata del slicer, se regenera al reimportar.
- **Regla crítica de sincronización**: editar los ficheros **no** sincroniza con Bambu
  Cloud (al reiniciar vuelven las versiones de la nube). Solo sincroniza **importar por
  la interfaz** (`File → Import → Import Preset`, `Yes to all`), y lo viejo se borra en
  `File → Batch Preset Management`. **Nunca** escribir presets con Bambu Studio abierto:
  al cerrar sobreescribe con lo que tiene en memoria.
- Reparto de tareas: **la IA mantiene el repo**, **el usuario importa por la UI**.
- Antes de publicar el repo se reescribió el historial para purgar el `.conf`
  (código LAN, serial, rutas personales e ID de cuenta).

## Convención de nombres

- **Filamento:** `A1 · <Marca> <Tipo>` (sin color ni "calibrado").
- **Proceso:** `A1 · <tipo de material> · <uso>`.

## Presets actuales

### Filamentos (material)

- `A1 · eSUN PLA+` → hereda `eSUN PLA+ @BBL A1` (`GFSL03_05`). 215 °C, cama 65 (textured),
  **flow 1.029 (calibrado)**, máx. vol 15 mm³/s, ventilador 100 % tras 2 capas, scarf seam
  `external`. K (Flow Dynamics) = **0.025 en la impresora**.
- `A1 · Geeetech TPU` → hereda `Generic TPU @BBL A1`. 215 °C (validado en torre de
  temperatura), retracción 0.4 mm.
- `A1 · SUNLU PLA` → hereda `Generic PLA @BBL A1`. 210/205 °C, scarf seam.
  **flow 0.98 (calibrado)**, K = **0.02**.
- `A1 · Bambu PLA Basic` → hereda `Bambu PLA Basic @BBL A1`. 220 °C, cama 65 (textured),
  scarf seam `external`, máx. vol 21 mm³/s y ventilador 60–80 % del base.
  K = **0.024 en la impresora**; flow sin calibrar (hereda 0.98).

### Procesos (independientes del material)

- `A1 · PLA · Funcional` → `0.20mm Strength @BBL A1` (`GP080`): 6 paredes, **20 %** grid,
  orden `outer wall/inner wall`, `alternate_extra_wall`, top monotonic,
  `top_one_wall_type = not apply`. Costura **`aligned`** y **sin scarf** (el scarf dejaba
  un *scar* visible en piezas planas).
- `A1 · PLA · Decorativo` → `0.12mm Fine @BBL A1` (`GP077`): 2 paredes, 15 % gyroid, ironing
  (12 %, 0.2 mm, 80 mm/s, patrón `archimedeanchords`), **sin fuzzy skin** (va por objeto), scarf
  `external` explícito en el proceso,
  `wall_generator = arachne`, `detect_thin_wall`, evitar cruces, top monotonic. Sin overrides
  de velocidad/aceleración: hereda los del `0.12mm Fine`.
- `A1 · PLA · Miniatura 0.4` → `0.08mm Extra Fine @BBL A1` (`GP076`): pared ext. 80 mm/s
  (interior 120, relleno 120, top 60), soportes árbol, interfaz `auto` (2 capas / 0.5 mm),
  `support_*_z_distance = 0.12` (fáciles de quitar), `arachne`, `detect_thin_wall`, sin scarf.
- `A1 · TPU · Lento` → `0.20mm Standard @BBL A1` (`GP079`): velocidades bajas (pared
  30 mm/s, interior/relleno 50), gyroid 20 %, brim, evitar cruces, top monotonic, sin scarf.

## Calibración

### Perfiles PA (K) de la impresora

| Nombre del perfil | K | Vendor / material | Filamento del slicer | Ranura AMS | Estado |
|---|---|---|---|---|---|
| `A1 eSUN PLA+` | **0.025** | eSUN / PLA | `A1 · eSUN PLA+` | eSUN PLA+ | calibrado |
| `A1 SUNLU PLA` | **0.020** | Generic / PLA | `A1 · SUNLU PLA` | Generic PLA | calibrado |
| `A1 · Bambu PLA basic` | **0.024** | Bambu Lab / PLA | `A1 · Bambu PLA Basic` | Bambu PLA Basic | K calibrado, flow pendiente |
| `A1 Geeetech TPU` | — | Generic / TPU | `A1 · Geeetech TPU` | Generic TPU | pendiente |

- El **nombre** del perfil es cosmético: el enlace con el filamento es por **vendor + material**
  (y boquilla), no por el nombre. Se usa sin `·` porque el teclado de la A1 no lo tiene.
- La pantalla de la impresora **solo lista los perfiles que coinciden con el filamento del AMS**.
  Si no aparecen los nuevos: revisar el tipo del AMS o abrir `Manage Result` en Studio (fuerza
  la recarga). Se borran/editan en `Calibration → Flow Dynamics → Manage Result`.
- Límite: **16 perfiles por boquilla**.

### Flow Rate (va en el preset del filamento, no en la impresora)

- eSUN: **1.029** (calibrado, test +5). Completado.
- SUNLU: **0.98** (calibrado; resultado 0 → sin cambio). Completado.
- TPU: sin calibrar (temperatura validada a 215 °C en torre).

## Claves técnicas aprendidas

- **Scarf seam**: el valor vive en el filamento (`filament_scarf_seam_type`) y el proceso
  solo lo puede apagar/encender con `override_filament_scarf_seam_setting = 1` +
  `seam_slope_type` (`none` / `external`). Verificado en el gcode: aparece
  `; override_filament_scarf_seam_setting = 1` y el valor efectivo. Ojo: el scarf puede
  leerse como un *scar* visible en paredes rectas; en piezas funcionales va apagado.
- **Fuzzy skin** es por objeto, no del preset: clic derecho → *Per-object settings* →
  *Fuzzy skin*, o pintando caras con la herramienta *Fuzzy Skin*. Un preset que lo active
  texturiza **todas** las piezas del plato (pasó en Decorativo).
- `only_one_wall_top` es una clave **LEGACY** que Bambu 2.8 ignora; la real es
  **`top_one_wall_type`** con valores `not apply` / `all top` / `topmost`. Usamos
  `not apply` (= paredes completas en la cara superior).
- `pressure_advance` / `enable_pressure_advance` están marcados **"Useless for Bambu
  Printer"** (el slicer no los usa). El K (Flow Dynamics) es **por filamento** y se guarda
  como **PA profile en la memoria de la impresora** (`Calibration → Flow Dynamics →
  Manage Result`, o Device tab → AMS → PA Profile), **NO** en ficheros del slicer.
- El PA profile se asocia al filamento por **marca + material (vendor/material)**, no por
  el `name` del preset. Renombrar el `name` (sin cambiar `inherits`) **no rompe** el enlace.
- El K se pierde solo con: **factory reset** de la impresora, borrado manual en
  **Manage Result**, o el límite de **16 resultados por boquilla**. Bugs de visualización:
  si no aparece, abrir `Manage Result` fuerza la recarga.
- El K se puede **re-crear a mano** en `Calibration → Flow Dynamics → Manage Result`
  tecleando el valor, sin recalibrar. API programable: no hay oficial; se usa MQTT (TLS
  8883, `device/{serial}/request|report`), p. ej. `bambulan` ("set K-values"), `pybambu`,
  `bambu-rs`. ⚠️ Firmware A1 ≥ 01.05.00.00 bloquea escritura de terceros en cloud: hace
  falta LAN + Developer Mode (pierde nube).
- El flow rate (`filament_flow_ratio`) vive en el JSON del filamento (y en la sección
  `calis` del `BambuStudio.conf` local, que no se versiona).
- Fórmula Flow Rate: `nuevo = viejo × (100 + modifier) / 100`. Ej.: 0.98 × 1.05 = **1.029**.
- Base IDs: eSUN PLA+ `GFSL03_05`; 0.20 Strength `GP080`; 0.12 Fine `GP077`; 0.08 Extra
  Fine `GP076`; 0.20 Standard `GP079`.
- `preset_folder` = ID de la carpeta de usuario de Bambu, en
  `~/.var/app/com.bambulab.BambuStudio/config/BambuStudio/user/` (identificador de cuenta;
  no se publica).
- Temperatura de cama: va por placa en claves `textured_plate_temp`, `hot_plate_temp`, etc.
  (del filamento). eSUN ya trae 65 en textured.
- Retracción es de **máquina** (A1 = 0.8 mm, 30 mm/s); override por filamento con
  `filament_retraction_length`.

## Tiempos medidos (laminado real, no estimación de la UI)

Método: `bambu-studio --slice` en CLI (flatpak) sobre una caja de 30×30×40 mm, presets
aplanados (`inherits` resuelto) y filamento eSUN. El tiempo sale de
`result.json → sliced_plates[0].total_predication`.

| Proceso | Antes | Ahora | Base equivalente |
|---|---|---|---|
| `A1 · PLA · Decorativo` | 68.1 min (+30 %) | **53.7 min** (+3 %) | 52.2 min (`0.12mm Fine`) |
| `A1 · PLA · Funcional` | 36.7 min | **35.2 min** | 35.8 min (`0.20mm Strength`) |
| `A1 · PLA · Miniatura 0.4` | 111.0 min (+45 %) | **89.0 min** (+17 %) | 76.3 min (`0.08mm Extra Fine`) |
| `A1 · TPU · Lento` | — | 77.0 min | 58.5 min (`0.20mm Standard`) |

- El resto de diferencia en Decorativo es el **ironing** + `arachne`; merece la pena.
- TPU es lento **por material**: imprimir TPU a las velocidades del base no es viable.
  No se persigue igualar el base.
- El coste grande de Decorativo era el fuzzy skin (**+8.6 min**) y las velocidades
  capadas a mano; el de Miniatura, velocidades 40/60 mm/s en todo.
- El ironing Archimedean añade **+0.9 min** en esta caja (30×30 mm de tapa). **Escala con el
  área superior**: en un organizador de 25×14 cm costaba **145 min** con la config vieja
  (spacing 0.1, speed 30) y **58 min** con la nueva (0.2/80). Medido 2026-12-17 laminando el
  modelo real con el CLI: el ironing manda, scarf/arachne/evitar-cruces no cuestan tiempo.
- En piezas con tapa grande, para quitar el ironing solo ahí: clic derecho → *Per-object
  settings* → Ironing (o pintar caras), igual que el fuzzy skin.

## Actualizaciones del slicer (revisado 2026-12, 2.9.2)

### 2.9.2 (2026-11-24, build 02.09.02.65)

Instalado 2026-12; tests de formato y laminado pasan sin cambios (sin regresión en
tiempos ni claves). Lo que trae que **nos** afecta:

- **Soporte árbol y soportes normales mejorados**: menos espera de laminado en modelos
  con muchas caras de soporte. Afecta a Miniatura; el test de tiempos sigue pasando
  (límites sin tocar).
- **Fix del CLI**: ya no se queda colgado esperando al thread de backup al salir
  (#12875). Importante para `tests/test_slicing.py`.
- **Fix de temperatura**: la boquilla ya no se resetea tras la primera capa anulando
  ajustes manuales (#13012).
- Aviso nuevo de vibración con gyroid/honeycomb + aceleración alta (informativo; usamos
  gyroid en Decorativo 15 % y TPU 20 % con aceleraciones del base, sin incidencias).
- Costura mejorada en **multicolor** (no aplica: monocolor); densidad de relleno con
  decimales (cosmético); soporte H2D/P3C y boquillas mixtas (otras máquinas).

### 2.9.1 y betas 2.8.3/2.8.4

Lo que trae 2.9.1 que **nos** afecta:

- **Ironing Archimedean** (`ironing_pattern = archimedeanchords`, cuidado: no es
  `archimedeanspiral`, ese valor se ignora en silencio). Aplicado en Decorativo:
  reparte el recorrido desde el centro y evita las marcas del patrón concéntrico.
- **Sub-capa superior separada** (`sub_top_surface_pattern`): desde 2.8.3 el relleno
  justo bajo la tapa es monotonic en vez de rectilíneo. Es automático al heredar, mejora
  las tapas de Funcional/TPU sin tocar nada. Nuestros perfiles ya lo reflejan en el gcode.
- **`initial_layer_infill_line_width`** (nuevo, separado del ancho de pared): Bambu
  recomienda **0.55 mm** con boquilla de 0.4 para mejorar la adherencia de la primera
  capa. **No aplicado** (candidato; probar antes en piezas con detalle en la base).
- **`tree_support_tip_diameter`** (Developer mode): puntas de soporte más finas, útil en
  miniaturas. Base 0.8. **No aplicado**: 0.6 podría debilitar soportes altos; probar con
  una miniatura real antes de fijarlo.
- **Optimización del recorrido de `top_surface_pattern = monotonicline`** (2.8.4): menos
  desplazamientos; es automática con el slicer nuevo.
- TPU 75A preset nuevo (nosotros usamos 95A); AMS backup y color mixing no aplican (sin AMS).

Firmware de la A1: **01.09.00.00** (2026-11-09) sigue siendo la última versión a
2026-12-16 — no hay firmware más nuevo. Seguridad, no se puede calibrar durante una
impresión, arreglos de pantalla/recarga de filamento/recuperación tras corte. Lo
relevante para nosotros: desde **01.08.00.00** los PA (K) están protegidos frente a
cortes de luz, y hay **multicolor con bobina externa** (cambio manual a mitad de impresión,
requiere Studio ≥ 2.5.2.65). Si se actualiza por SD: 01.08.01.00 es firmware puente
obligatorio para saltar a 01.09.

## Tests

- `python3 -m unittest discover -s tests -t . -v` (unos 6 s con slicer instalado).
- `tests/test_presets.py` (sin slicer): formato exacto (indent 4, claves ordenadas, salto
  final), nombres, `inherits` resoluble, claves conocidas por el slicer, políticas y
  secretos. La lista de claves válidas sale de los JSON del slicer + `strings` del binario
  (caché en `~/.cache/bambu-config-tests/`, se refresca al actualizar el slicer).
- `tests/test_slicing.py`: lamina la caja de 30×30×40 con el CLI y exige que **cada clave
  del preset** aparezca con ese valor en la cabecera del gcode. Es lo único que detecta
  claves inválidas: el slicer **ignora en silencio** las que no conoce (probado con un typo).
- Límites de tiempo respecto al perfil base: Decorativo **1.20×**, Funcional **1.10×**,
  Miniatura **1.25×**, TPU **1.40×**. Si se cambia un preset a propósito, se actualiza el
  límite en `tests/test_slicing.py`; si salta sin querer, es una regresión.
- El test de laminado se salta si no hay flatpak/slicer (CI sin GUI).

## Mantenimiento (lubricación)

- Raíles X e Y + poleas tensoras: **ACEITE** (mensual). **Nunca grasa en el raíl X.**
- Husillos Z (la A1 tiene doble husillo): **GRASA** (trimestral).
- Equivalentes aceptados: grasa **Super Lube 92003** / **Lucas Oil 10533**; aceite
  **WD-40 Multi-Use Product** (solo ese modelo de WD-40).

## Pendiente / opcional

- **Boquilla 0.2** + preset `0.06mm Fine @BBL A1 0.2 nozzle` para miniaturas (el salto real
  de calidad).
- Calibrar el flow del TPU si se usa de verdad.
- Torre de temperatura eSUN/SUNLU (los 215 °C del eSUN no están validados por torre; el TPU sí).
