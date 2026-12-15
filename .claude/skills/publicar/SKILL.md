---
name: publicar
description: Publica una nueva versión de VFSMOD GUI. Hace commit y push a master, sigue la compilación en GitHub Actions y comprueba que la release sale con los tres instaladores. Úsala cuando el usuario escriba /publicar en este repositorio.
disable-model-invocation: true
---

# Publicar VFSMOD GUI

Habla en español y sé breve. El usuario irá añadiendo los errores que encuentre en «Errores conocidos».

## Qué es automático (no lo hagas a mano)
- **Versión y fecha**: las decide el workflow (`AAAA.MM.DD.<run>`). `packaging/build.py` las escribe en `Source_code/version.py` solo mientras compila. En el repo, `version.py` siempre dice `VERSION = "dev"`: **no lo edites**. La GUI las muestra en la página de inicio y en About (los marcadores `__VERSION__` y `__DATE__` del texto en `vfsmod-gui.py`). La fecha va en formato europeo DD/MM/AAAA. No vuelvas a escribir a mano una versión ni una fecha en ese texto.
- **Aviso de actualización**: `Source_code/update_checker.py` consulta `releases/latest` al abrir la GUI. Si hay una versión mayor, muestra un enlace pequeño en la barra de estado que descarga el instalador de su plataforma. Por eso los nombres de los assets (`vfsmod_gui_setup.exe`, `vfsmod_gui_macos_arm64.pkg`, `vfsmod_gui_macos_intel.pkg`) no deben cambiar.
- **Ejemplos y ejecutables**: vienen de carpena1/VFSMOD (`packaging/sync_upstream.py`).

## Pasos
1. Revisa `git status` y `git diff --stat`. No incluyas `build_ci/`, ni secretos, ni instaladores nuevos en `VFSMOD_GUI_Distributions/`. Si `vfsmod-gui.py` tiene `sys.excepthook = global_exception_handler` sin comentar porque lo dejó una compilación local, avisa al usuario.
2. Haz commit de todo lo demás, con un mensaje corto en español que diga qué cambia. Luego `git push origin master`. **Nunca pongas un token en la URL del remoto.**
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
- `git push` falla con «Invalid username or token». Causa: Git Credential Manager tiene guardado un token revocado. Solución: el usuario ejecuta `! printf "protocol=https\nhost=github.com\n" | git credential reject` y luego `! git push origin master` para iniciar sesión en el navegador. No lo intentes tú, porque necesita al usuario.
- El push dice «This repository moved». Causa: el repositorio se renombró (el 15/12/2026 pasó de `Vfsmod` a `VFSMOD-GUI`). Solución: `git remote set-url origin <nueva>` y cambiar el nombre en `update_checker.py` (REPO), en `packaging/windows/vfsmod-gui.iss`, en esta skill y en `CLAUDE.md`.
