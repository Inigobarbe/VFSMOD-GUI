# -*- coding: utf-8 -*-
"""
Compila y empaqueta VFSMOD GUI. Sustituye a script_compilation_windows.py y
script_compilation_mac.py: el mismo script sirve para Windows y Mac, en tu
ordenador o en GitHub Actions.

  python packaging/build.py              # sincroniza con carpena1/VFSMOD y empaqueta
  python packaging/build.py --no-sync    # empaqueta con lo que ya hay en Source_code

Pasos:
  1. Trae inputs/, output/ y los ejecutables del repositorio del profesor (sync_upstream.py).
  2. Activa el sys.excepthook en vfsmod-gui.py.
  3. Ejecuta PyInstaller.
  4. Windows: monta la carpeta y genera el instalador con Inno Setup.
     Mac: monta el .app y la carpeta de Application Support y genera el .pkg.

Resultado en build_ci/out/. En local (fuera de GitHub Actions) el instalador
también se copia a VFSMOD_GUI_Distributions/, como hacía el script antiguo.
"""

import argparse
import datetime
import os
import platform
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SRC = RAIZ / "Source_code"
TRABAJO = RAIZ / "build_ci"
DIST = TRABAJO / "dist"
SALIDA = TRABAJO / "out"
EN_CI = os.environ.get("GITHUB_ACTIONS") == "true"
SEP = os.pathsep  # separador de --add-data (';' en Windows, ':' en Mac)

# Lo que va en la instalación además del ejecutable (antes salía de
# "C:\Archivos que tienen que ir en distribucion vfsmod-gui")
CARPETAS_DISTRIBUCION = ["docs", "documentation", "executables", "help", "i18n", "images",
                         "inputs", "output", "scripts", "source_code", "ui"]
ARCHIVOS_DISTRIBUCION = ["icon.ico", "license.txt", "meas_gso.txt", "meas_hyd.txt", "pylintrc",
                         "Qvfsmod.spec", "requirements.txt", "resources.py", "vfsmod.spec"]

HIDDEN_IMPORTS = ["pandas", "numpy", "PyQt5.uic", "PyQt5.QtWidgets", "multiprocessing",
                  "multiprocessing.Pool", "pathlib", "matplotlib.backends.backend_pdf",
                  "matplotlib.backends.backend_agg", "matplotlib.backends.backend_tkagg",
                  "matplotlib.backends.backend_ps", "matplotlib.backends.backend_svg",
                  "matplotlib.pyplot", "backports.tarfile"]
HIDDEN_IMPORTS_MAC = ["scipy._lib.messagestream", "scipy.special.cython_special",
                      "scipy.optimize._highs.pyhighs", "scipy.linalg._matfuncs_sqrtm_triu"]


def titulo(texto):
    print("--------------------------------")
    print(texto, flush=True)


def borrar(ruta):
    def on_rm_error(func, path, exc_info):
        os.chmod(path, 0o777)
        func(path)
    if ruta.exists():
        shutil.rmtree(ruta, onerror=on_rm_error)


def copiar_distribucion(destino):
    """Copia carpetas y archivos de Source_code a la carpeta de distribución.
    Los únicos ejemplos que se incluyen son inputs/ y output/ (vienen de carpena1/VFSMOD);
    los sample*.prj / *.lis sueltos de Source_code no se instalan."""
    destino.mkdir(parents=True, exist_ok=True)
    for c in CARPETAS_DISTRIBUCION:
        if (SRC / c).is_dir():
            shutil.copytree(SRC / c, destino / c, dirs_exist_ok=True)
        else:
            print(f"  AVISO: falta la carpeta Source_code/{c}")
    for f in ARCHIVOS_DISTRIBUCION:
        if (SRC / f).is_file():
            shutil.copy2(SRC / f, destino / f)


def activar_error_handling():
    titulo("Comprobando el error handling")
    script = SRC / "vfsmod-gui.py"
    codigo = script.read_text(encoding="utf-8")
    if "#sys.excepthook = global_exception_handler" in codigo:
        codigo = codigo.replace("#sys.excepthook = global_exception_handler",
                                "sys.excepthook = global_exception_handler")
        script.write_text(codigo, encoding="utf-8")
        print("Error handling corregido")
    print("Error handling comprobado")


def leer_version():
    """VERSION de Source_code/version.py (versión convencional, p. ej. 1.0.22)."""
    for linea in (SRC / "version.py").read_text(encoding="utf-8").splitlines():
        if linea.startswith("VERSION"):
            return linea.split("=", 1)[1].strip().strip('"')
    raise RuntimeError("No se encuentra VERSION en Source_code/version.py")


def escribir_version(version):
    """Pone la versión y la fecha en Source_code/version.py, que la GUI muestra en
    'About' y usa para avisar de versiones nuevas (update_checker.py)."""
    titulo(f"Versión {version}")
    fecha = datetime.date.today().strftime("%d/%m/%Y")  # formato europeo, p. ej. 15/12/2026
    (SRC / "version.py").write_text(
        "# -*- coding: utf-8 -*-\n# Generado por packaging/build.py\n"
        f'VERSION = "{version}"\nDATE = "{fecha}"\n', encoding="utf-8")


def pyinstaller():
    titulo("Ejecutando PyInstaller")
    borrar(DIST)
    datos = [("ui", "ui/"), ("resources.py", "."), ("libraries", "libraries/"),
             ("images", "images/"), ("executables", "executables/"), ("icon.ico", "."),
             ("license.txt", "."), ("images/about.png", ".")]
    if sys.platform == "darwin":
        datos += [("images/cc.svg", "."), ("images/by.svg", "."), ("images/nd.svg", ".")]

    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir", "--windowed",
           "--noupx", "--clean", "--log-level=WARN",
           "--name", "vfsmod-gui",
           "--icon", str(SRC / "icon.ico"),
           "--distpath", str(DIST),
           "--workpath", str(TRABAJO / "pyinstaller"),
           "--specpath", str(TRABAJO),
           # Incluye _sobol_direction_numbers.npz (antes se copiaba a mano)
           "--collect-data", "scipy"]
    for origen, destino in datos:
        cmd += ["--add-data", f"{SRC / origen}{SEP}{destino}"]
    for h in HIDDEN_IMPORTS + (HIDDEN_IMPORTS_MAC if sys.platform == "darwin" else []):
        cmd += ["--hidden-import", h]
    if sys.platform == "darwin":
        cmd += ["--collect-all", "scipy"]
    cmd.append(str(SRC / "vfsmod-gui.py"))
    subprocess.run(cmd, check=True, cwd=SRC)


def buscar_iscc():
    for c in [shutil.which("iscc"), shutil.which("ISCC"),
              r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
              r"C:\Program Files\Inno Setup 6\ISCC.exe"]:
        if c and Path(c).exists():
            return c
    raise RuntimeError("No se encuentra ISCC.exe (Inno Setup 6)")


def empaquetar_windows(version):
    carpeta = DIST / "vfsmod-gui"
    if not (carpeta / "vfsmod-gui.exe").exists():
        raise RuntimeError("PyInstaller no ha generado vfsmod-gui.exe")

    titulo("Metiendo carpetas y archivos en la distribución")
    copiar_distribucion(carpeta)
    for exe in ["uh.exe", "vfsm.exe"]:
        shutil.copy2(SRC / "executables" / exe, carpeta / exe)

    titulo("Generando el instalador con Inno Setup")
    SALIDA.mkdir(parents=True, exist_ok=True)
    subprocess.run([buscar_iscc(),
                    f"/DSourceDir={carpeta}",
                    f"/DOutputDir={SALIDA}",
                    f"/DMyAppVersion={version}",
                    str(RAIZ / "packaging" / "windows" / "vfsmod-gui.iss")], check=True)
    return SALIDA / "vfsmod_gui_setup.exe"


CPU_MACHO = {0x0100000C: "arm64", 0x01000007: "x86_64"}


def arquitecturas_macho(ruta):
    """Arquitecturas de un binario Mach-O (vacío si no lo es)."""
    try:
        with open(ruta, "rb") as f:
            cab = f.read(4096)
    except OSError:
        return set()
    if len(cab) < 8:
        return set()
    if cab[:4] == b"\xcf\xfa\xed\xfe":  # Mach-O de 64 bits (little endian)
        return {CPU_MACHO.get(int.from_bytes(cab[4:8], "little"), "otra")}
    if cab[:4] == b"\xca\xfe\xba\xbe":  # binario universal (fat)
        n = int.from_bytes(cab[4:8], "big")
        if n > 20:  # las clases de Java usan la misma firma
            return set()
        return {CPU_MACHO.get(int.from_bytes(cab[8 + 20 * i:12 + 20 * i], "big"), "otra")
                for i in range(n)}
    return set()


def comprobar_arquitectura(app, arq):
    """Falla si algún binario de la .app no trae la arquitectura de esta máquina.
    Evita publicar como Apple Silicon una app Intel (necesitaría Rosetta, que
    Apple está retirando) o al revés."""
    titulo(f"Comprobando que todos los binarios de la app son {arq}")
    malos, total = [], 0
    for ruta in app.rglob("*"):
        if ruta.is_symlink() or not ruta.is_file():
            continue
        # executables/ va dentro como datos con uh/vfsm de todas las plataformas; en Mac
        # la GUI usa los de /Library/Application Support (solo los de esta arquitectura)
        if "executables" in ruta.relative_to(app).parts:
            continue
        archs = arquitecturas_macho(ruta)
        if not archs:
            continue
        total += 1
        if arq not in archs:
            malos.append(f"{ruta.relative_to(app)} ({', '.join(sorted(archs))})")
    print(f"{total} binarios Mach-O, {len(malos)} sin {arq}")
    if malos:
        for m in malos[:50]:
            print("  " + m)
        raise RuntimeError(f"Hay {len(malos)} binarios que no son {arq}: la app no sería nativa")


def empaquetar_mac(version):
    app = DIST / "vfsmod-gui.app"
    if not app.exists():
        raise RuntimeError("PyInstaller no ha generado vfsmod-gui.app")

    arq = platform.machine()  # arm64 (Apple Silicon) o x86_64 (Intel)
    sufijo = "mac" if arq == "arm64" else "intel"
    nombre_arq = "arm64" if arq == "arm64" else "intel"

    comprobar_arquitectura(app, arq)

    titulo(f"Montando el paquete de Mac ({nombre_arq})")
    raiz_pkg = TRABAJO / "pkgroot"
    borrar(raiz_pkg)
    (raiz_pkg / "Applications").mkdir(parents=True)
    shutil.copytree(app, raiz_pkg / "Applications" / "vfsmod-gui.app", symlinks=True)

    soporte = raiz_pkg / "Library" / "Application Support" / "vfsmod-gui"
    copiar_distribucion(soporte)
    # Solo los ejecutables de esta arquitectura, con el nombre que espera la GUI (uh, vfsm)
    exes = soporte / "executables"
    for programa in ["uh", "vfsm"]:
        shutil.copy2(SRC / "executables" / f"{programa}_{sufijo}", exes / programa)
        os.chmod(exes / programa, 0o755)
    for sobra in ["uh.exe", "vfsm.exe", "uh_mac", "vfsm_mac", "uh_intel", "vfsm_intel", "execution.bat"]:
        (exes / sobra).unlink(missing_ok=True)

    # Plist de componentes: que el instalador no "reubique" el .app si ya existe otra copia
    componentes = TRABAJO / "components.plist"
    subprocess.run(["pkgbuild", "--analyze", "--root", str(raiz_pkg), str(componentes)], check=True)
    with open(componentes, "rb") as f:
        lista = plistlib.load(f)
    for c in lista:
        c["BundleIsRelocatable"] = False
    with open(componentes, "wb") as f:
        plistlib.dump(lista, f)

    scripts = TRABAJO / "pkgscripts"
    borrar(scripts)
    shutil.copytree(RAIZ / "packaging" / "macos" / "scripts", scripts)
    for s in scripts.iterdir():
        os.chmod(s, 0o755)

    SALIDA.mkdir(parents=True, exist_ok=True)
    pkg = SALIDA / f"vfsmod_gui_macos_{nombre_arq}.pkg"
    subprocess.run(["pkgbuild", "--root", str(raiz_pkg), "--component-plist", str(componentes),
                    "--scripts", str(scripts), "--identifier", "com.vfsmod.pkg.vfsmod-w",
                    "--version", version, "--install-location", "/", str(pkg)], check=True)
    return pkg


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--no-sync", action="store_true", help="No descargar nada de carpena1/VFSMOD")
    p.add_argument("--tag", help="Release de carpena1/VFSMOD a usar (por defecto la última)")
    p.add_argument("--ref", default="main", help="Commit de carpena1/VFSMOD para inputs/output")
    p.add_argument("--version", default=leer_version(),
                   help="Versión (por defecto la de Source_code/version.py, p. ej. 1.0.22)")
    a = p.parse_args()

    if not a.no_sync:
        titulo("Actualizando inputs, output y ejecutables desde carpena1/VFSMOD")
        cmd = [sys.executable, str(RAIZ / "packaging" / "sync_upstream.py"),
               "--dest", str(SRC), "--ref", a.ref]
        if a.tag:
            cmd += ["--tag", a.tag]
        subprocess.run(cmd, check=True)

    activar_error_handling()
    version_py = SRC / "version.py"
    original = version_py.read_text(encoding="utf-8")
    try:
        escribir_version(a.version)
        pyinstaller()
    finally:
        version_py.write_text(original, encoding="utf-8")  # el repo se queda con "dev"

    if sys.platform.startswith("win"):
        instalador = empaquetar_windows(a.version)
    elif sys.platform == "darwin":
        instalador = empaquetar_mac(a.version)
    else:
        raise RuntimeError("Solo se empaqueta en Windows o Mac")

    if not EN_CI:
        destino = RAIZ / "VFSMOD_GUI_Distributions" / instalador.name
        shutil.copy2(instalador, destino)
        print(f"Copiado a {destino}")

    titulo(f"ÉXITO: {instalador}")


if __name__ == "__main__":
    main()
