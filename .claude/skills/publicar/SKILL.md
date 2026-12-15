---
name: publicar
description: Publica una nueva versión de VFSMOD GUI. Hace commit y push a master, sigue la compilación en GitHub Actions y comprueba que la release sale con los tres instaladores. Úsala cuando el usuario escriba /publicar en este repositorio.
disable-model-invocation: true
---

# Publicar VFSMOD GUI

Habla en español y sé breve. El usuario irá añadiendo los errores que encuentre en «Errores conocidos».

## Qué es automático (no lo hagas a mano)
- **Versión**: es convencional (`MAJOR.MINOR.PATCH`, por ejemplo `1.0.22`), **nunca una fecha**. Está en `VERSION` de `Source_code/version.py` y la subes tú en el paso 2. El workflow la usa para el tag (`v1.0.22`) y el título de la release. Si ya existe una release con esa versión (ejecución del lunes o push sin subirla), el workflow añade el número de ejecución (`1.0.22.57`).
- **Fecha**: la escribe `packaging/build.py` en `DATE` solo mientras compila. En el repo `DATE = ""`: no la edites. La GUI las muestra en la página de inicio y en About (los marcadores `__VERSION__` y `__DATE__` del texto en `vfsmod-gui.py`). La fecha va en formato europeo DD/MM/AAAA. No vuelvas a escribir a mano una versión ni una fecha en ese texto.
- **Aviso de actualización**: `Source_code/update_checker.py` consulta `releases/latest` al abrir la GUI. Si hay una versión mayor, muestra un enlace pequeño en la barra de estado que descarga el instalador de su plataforma. Por eso los nombres de los assets (`vfsmod_gui_setup.exe`, `vfsmod_gui_macos_arm64.pkg`, `vfsmod_gui_macos_intel.pkg`) no deben cambiar.
- **Abrir al terminar la instalación**: en Windows, casilla del `[Run]` del `.iss`; en Mac, el instalador de Apple no admite botones propios, así que el final de `packaging/macos/scripts/postinstall` muestra un diálogo «Open it now?» (Open / Close) y abre la app como el usuario. No lo quites.
- **Ejemplos y ejecutables**: vienen de carpena1/VFSMOD (`packaging/sync_upstream.py`).

- **Notas de la release**: se generan en inglés en el job `publicar` de `.github/workflows/build.yml`. Todo lo que se ve en GitHub va en **inglés**: mensajes de commit, títulos y notas de las releases, README y nombres de archivos publicados. Con el usuario se habla en español.

## Pasos
1. Revisa `git status` y `git diff --stat`. No incluyas `build_ci/`, ni secretos, ni instaladores nuevos en `VFSMOD_GUI_Distributions/`. Si `vfsmod-gui.py` tiene `sys.excepthook = global_exception_handler` sin comentar porque lo dejó una compilación local, avisa al usuario.
2. Sube `VERSION` en `Source_code/version.py`. Por defecto sube PATCH (`1.0.21` → `1.0.22`). Si los cambios son grandes (funciones nuevas o cambios incompatibles), pregunta al usuario si prefiere MINOR (`1.1.0`) o MAJOR (`2.0.0`). Dile qué versión se va a publicar. Luego haz commit de todo lo demás, con un mensaje corto **en inglés** que diga qué cambia (por ejemplo «Fix installer leaving old psutil files»). **Sin línea `Co-Authored-By: Claude`** ni ninguna otra atribución a Claude: el usuario no quiere que Claude salga como contributor. Luego `git push origin master`. **Nunca pongas un token en la URL del remoto.**
3. El push lanza el workflow «Compilar y empaquetar» si toca `Source_code/`, `packaging/` o el workflow. Si no toca nada de eso, dile al usuario que lo lance a mano: Actions > Compilar y empaquetar > Run workflow.
4. Sigue la ejecución. `gh` no está instalado, así que usa la API pública con curl:
   - `curl -s "https://api.github.com/repos/Inigobarbe/VFSMOD-GUI/actions/runs?branch=master&per_page=1"`: mira `status`, `conclusion` y `html_url`.
   - Tarda unos 15-30 minutos. Espera con Monitor o ScheduleWakeup (cada ~5 min), sin dormir en primer plano.
   - Si falla: `curl -s <jobs_url>` para ver qué job y qué paso han fallado. Los logs necesitan autenticación, así que pídele al usuario que pegue el error de la web o díselo con el enlace. Corrige, añade el error a «Errores conocidos» y vuelve al paso 2.
5. Comprueba la release: `curl -s https://api.github.com/repos/Inigobarbe/VFSMOD-GUI/releases/latest`. El `tag_name` debe ser el nuevo y deben estar los 3 assets.
6. Acaba con una línea: versión publicada y enlace https://github.com/Inigobarbe/VFSMOD-GUI/releases/latest.

## Errores conocidos
<!-- Formato: síntoma -> causa -> solución -->
- El job «Mac arm64» sale «cancelled», sin pasos y sin runner asignado. Causa probable: el runner `macos-14` ya no está disponible. Solución: usar `macos-15` en `build.yml` (cambiado el 15/12/2026). Si vuelve a pasar, mira los avisos de GitHub sobre imágenes de macOS que se retiran.
- La app instalada no arranca y dice «C extension module was built for another version of psutil». Causa: el instalador se instaló encima de una versión anterior y quedaron sus `.pyd`/`.so` viejos. Solución: `[InstallDelete]` de `{app}\_internal` en el `.iss` y `packaging/macos/scripts/preinstall`, que borra la `.app`. Si cambias el instalador, no quites esas dos cosas.
- La app de Mac no arranca: «No module named 'backports'» en `pyi_rth_pkgres` / `jaraco/context.py`. Causa: setuptools ≥ 71 necesita `backports.tarfile` en Python < 3.12. Solución: `backports.tarfile` en `packaging/requirements-build.txt` y en `HIDDEN_IMPORTS` de `build.py` (1.0.23).
- En un Mac Apple Silicon macOS avisa de que la app es «for Mac computers with Intel processors» (necesita Rosetta, que Apple está retirando). Causa: la app antigua se compilaba con un Python Intel. Solución: el `.pkg` arm64 se compila en un runner arm64 (`macos-15`) y `comprobar_arquitectura()` de `build.py` hace fallar la compilación si algún binario de la app no es de la arquitectura de la máquina. No quites esa comprobación.
- `git push` falla con «Invalid username or token». Causa: Git Credential Manager tiene guardado un token revocado. Solución: el usuario ejecuta `! printf "protocol=https\nhost=github.com\n" | git credential reject` y luego `! git push origin master` para iniciar sesión en el navegador. No lo intentes tú, porque necesita al usuario.
- El push dice «This repository moved». Causa: el repositorio se renombró (el 15/12/2026 pasó de `Vfsmod` a `VFSMOD-GUI`). Solución: `git remote set-url origin <nueva>` y cambiar el nombre en `update_checker.py` (REPO), en `packaging/windows/vfsmod-gui.iss`, en esta skill y en `CLAUDE.md`.
