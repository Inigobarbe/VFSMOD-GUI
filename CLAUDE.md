# VFSMOD GUI: contexto del proyecto

Repositorio de la GUI de VFSMOD (Python + PyQt5), autor Iñigo Barberena.
Remoto: https://github.com/Inigobarbe/VFSMOD-GUI (público), rama `master`.
Se habla en español con el usuario.

## Estructura
- `Source_code/`: código de la GUI (`vfsmod-gui.py`, `ui/`, `libraries/`, `images/`, `executables/`, `docs/`, `documentation/`, `help/`, `i18n/`, `scripts/`, `source_code/`, `inputs/`, `output/`...).
- `VFSMOD_GUI_Distributions/`: instaladores antiguos subidos a mano con Git LFS (`*.exe`, `*.pkg` están en LFS). La idea es dejar de subirlos aquí y usar GitHub Releases.
- `packaging/`: compilación y empaquetado (nuevo, diciembre de 2026).
- `.github/workflows/build.yml`: GitHub Actions (nuevo).

## Compilación automática (GitHub Actions)
`build.yml` se ejecuta en cada push a master que toque `Source_code/**` o `packaging/**`, cada lunes a las 06:00 UTC (solo compila si hay novedades) y a mano con workflow_dispatch.
- Job `comprobar` (ubuntu): `packaging/sync_upstream.py --info` saca la última release de carpena1/VFSMOD, el último commit y una huella de inputs/ y output/. En la ejecución programada compara la huella con el cuerpo de la última release (`<!-- huella: ... -->`) y, si no hay cambios, no compila.
- Jobs `windows` (windows-latest), `mac` arm64 (macos-15) y `mac` intel (macos-15-intel): ejecutan `python packaging/build.py --tag ... --ref ... --version ...`. Se usa Python 3.10 con `packaging/requirements-build.txt`. El checkout se hace con `lfs: false`, porque los ejecutables se descargan.
- Job `publicar`: crea la release `v<VERSION>` (versión convencional de `Source_code/version.py`, p. ej. 1.0.22, que sube `/publicar`) con `vfsmod_gui_setup.exe`, `vfsmod_gui_macos_arm64.pkg` y `vfsmod_gui_macos_intel.pkg`.

## Scripts de packaging
- `packaging/sync_upstream.py`: descarga del repo del profesor https://github.com/carpena1/VFSMOD:
  - `inputs/` y `output/`, que sustituyen enteras a las de `Source_code`. El usuario quiere SOLO esas carpetas como ejemplos; no se incluye ningún `sample*.prj` ni `*.lis` suelto.
  - Los ejecutables de la última release (assets `vfsmod-vX-windows-x86_64.zip`, `-macos-arm64.tar.gz` y `-macos-x86_64.tar.gz`, comprobados con `SHA256SUMS.txt`). Se guardan en `Source_code/executables/` como `uh.exe`/`vfsm.exe`, `uh_mac`/`vfsm_mac` (Apple Silicon) y `uh_intel`/`vfsm_intel`, y la versión se escribe en `VFSMOD_VERSION.txt`.
- `packaging/build.py`: sustituye a los antiguos `script_compilation_windows.py` y `script_compilation_mac.py`. Pasos: sincroniza, activa `sys.excepthook = global_exception_handler`, ejecuta PyInstaller (`--collect-data scipy` en lugar de copiar a mano `_sobol_direction_numbers.npz`) y genera el instalador.
  - Windows: Inno Setup con `packaging/windows/vfsmod-gui.iss` (mismo AppId que el antiguo, UTF-8 con BOM).
  - Mac: pkgbuild. La app va en `/Applications/vfsmod-gui.app`; la carpeta de soporte en `/Library/Application Support/vfsmod-gui` lleva solo los `uh`/`vfsm` de su arquitectura. El identificador es `com.vfsmod.pkg.vfsmod-w`, el mismo del proyecto de Packages antiguo.
  - En local (fuera de CI) copia también el instalador a `VFSMOD_GUI_Distributions/`.
- `packaging/macos/scripts/postinstall`: es el postinstall original del usuario (del proyecto de Packages `vfsmod-w.pkgproj`) con tres retoques: carpeta por defecto si se cancela el diálogo, chown al usuario y quitar la cuarentena. Debe tener finales de línea LF (regla en `.gitattributes`).

## Estado (15/12/2026)
- Packaging, workflow, aviso de actualización (`Source_code/update_checker.py`, versión en `Source_code/version.py`, que build.py rellena al compilar) y skill `/publicar` (`.claude/skills/publicar`) subidos a master el 15/12/2026. Siguiente paso: revisar la primera ejecución en Actions.
- `sync_upstream.py` está probado en local. La compilación completa (PyInstaller, Inno Setup, pkgbuild) NO se ha probado todavía en GitHub.
- Token: el token antiguo, que estaba metido en la URL del remoto, se revocó el 15/12/2026. El remoto ya no lleva credenciales (se usa Git Credential Manager). Nunca hay que volver a poner un token en la URL.
- Pendiente:
  - Quitar los instaladores grandes de `VFSMOD_GUI_Distributions/` (cuota de LFS) y cambiar el README para que enlace a https://github.com/Inigobarbe/VFSMOD-GUI/releases/latest.
  - Confirmar si la GUI necesita los `sample*.prj` de ejemplo.
  - El runner `macos-15-intel` desaparecerá en algún momento de 2027.
