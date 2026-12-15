# -*- coding: utf-8 -*-
"""
Descarga del repositorio del profesor (https://github.com/carpena1/VFSMOD):
  - Las carpetas inputs/ y output/ (solo eso: ningún otro archivo de ejemplo).
  - Los ejecutables de la última release (Windows, Mac Apple Silicon y Mac Intel).

Se puede usar en local o desde GitHub Actions:

  python packaging/sync_upstream.py --info
      Solo imprime la última release y el último commit (no descarga nada).

  python packaging/sync_upstream.py --dest Source_code
      Sustituye Source_code/inputs y Source_code/output por las del profesor
      y actualiza Source_code/executables con su última release.

Opciones: --tag v4.6.3.1 (una release concreta) y --ref <sha> (un commit concreto).
"""

import argparse
import hashlib
import io
import json
import os
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

REPO = "carpena1/VFSMOD"
CARPETAS = ["inputs", "output"]

# Archivo de la release -> {nombre dentro del archivo: nombre final en executables/}
ASSETS = {
    "windows-x86_64": {"uh.exe": "uh.exe", "vfsm.exe": "vfsm.exe"},
    "macos-arm64": {"uh": "uh_mac", "vfsm": "vfsm_mac"},
    "macos-x86_64": {"uh": "uh_intel", "vfsm": "vfsm_intel"},
}


def _get(url, accept=None):
    req = urllib.request.Request(url, headers={"User-Agent": "vfsmod-gui-build"})
    if accept:
        req.add_header("Accept", accept)
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com" in url:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=300) as resp:
        return resp.read()


def _api(path):
    return json.loads(_get(f"https://api.github.com/repos/{REPO}/{path}", "application/vnd.github+json"))


def ultima_release(tag=None):
    return _api(f"releases/tags/{tag}" if tag else "releases/latest")


def ultimo_commit(ref="main"):
    return _api(f"commits/{ref}")["sha"]


def huella_ejemplos(sha):
    """Resumen de inputs/ y output/ en ese commit.
    Solo cambia si cambian esos archivos (no si el profesor toca el código Fortran)."""
    arbol = _api(f"git/trees/{sha}")["tree"]
    partes = sorted(f"{e['path']}:{e['sha']}" for e in arbol
                    if e["path"] in CARPETAS)
    return hashlib.sha256("\n".join(partes).encode()).hexdigest()[:16]


def _extraer_seguro(destino, relativo, datos):
    destino = destino.resolve()
    final = (destino / relativo).resolve()
    if destino != final and destino not in final.parents:
        raise RuntimeError(f"Ruta sospechosa en el archivo descargado: {relativo}")
    final.parent.mkdir(parents=True, exist_ok=True)
    final.write_bytes(datos)
    return final


def actualizar_ejemplos(dest, ref):
    """Sustituye inputs/ y output/ por las del repositorio del profesor (borrando lo que hubiera)."""
    url = f"https://github.com/{REPO}/archive/{ref}.zip"
    print(f"Descargando ejemplos: {url}")
    zf = zipfile.ZipFile(io.BytesIO(_get(url)))
    raiz = zf.namelist()[0].split("/")[0]

    for carpeta in CARPETAS:
        prefijo = f"{raiz}/{carpeta}/"
        miembros = [m for m in zf.infolist() if m.filename.startswith(prefijo) and not m.is_dir()]
        if not miembros:
            raise RuntimeError(f"No está la carpeta '{carpeta}' en {REPO}")
        destino = dest / carpeta
        if destino.exists():
            shutil.rmtree(destino)
        destino.mkdir(parents=True)
        for m in miembros:
            _extraer_seguro(destino, m.filename[len(prefijo):], zf.read(m))
        print(f"  {carpeta}/: {len(miembros)} archivos")


def actualizar_ejecutables(dest, release):
    """Descarga los ejecutables de la release, comprueba el SHA256 y los deja en executables/."""
    tag = release["tag_name"]
    assets = {a["name"]: a["browser_download_url"] for a in release["assets"]}
    sumas = {}
    if "SHA256SUMS.txt" in assets:
        for linea in _get(assets["SHA256SUMS.txt"]).decode().splitlines():
            if linea.strip():
                h, nombre = linea.split(maxsplit=1)
                sumas[nombre.strip().lstrip("*")] = h.lower()

    carpeta_exe = dest / "executables"
    carpeta_exe.mkdir(parents=True, exist_ok=True)
    print(f"Descargando ejecutables de la release {tag}")

    for plataforma, mapa in ASSETS.items():
        nombre = next((n for n in assets if plataforma in n and n.endswith((".zip", ".tar.gz"))), None)
        if nombre is None:
            print(f"  AVISO: la release {tag} no tiene archivo para {plataforma}; se mantiene el que hubiera")
            continue
        datos = _get(assets[nombre])
        if nombre in sumas and hashlib.sha256(datos).hexdigest() != sumas[nombre]:
            raise RuntimeError(f"El SHA256 de {nombre} no coincide")

        contenido = {}
        if nombre.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(datos)) as z:
                for m in z.infolist():
                    if not m.is_dir():
                        contenido[Path(m.filename).name] = z.read(m)
        else:
            with tarfile.open(fileobj=io.BytesIO(datos), mode="r:gz") as t:
                for m in t.getmembers():
                    if m.isfile():
                        contenido[Path(m.name).name] = t.extractfile(m).read()

        for origen, final in mapa.items():
            if origen not in contenido:
                raise RuntimeError(f"{nombre} no contiene {origen}")
            ruta = carpeta_exe / final
            ruta.write_bytes(contenido[origen])
            os.chmod(ruta, 0o755)
            print(f"  {nombre} -> executables/{final}")

    (carpeta_exe / "VFSMOD_VERSION.txt").write_text(f"{tag}\n", encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dest", help="Carpeta Source_code (o la carpeta de staging) a actualizar")
    p.add_argument("--tag", help="Release concreta (por defecto la última)")
    p.add_argument("--ref", default="main", help="Commit o rama para inputs/output (por defecto main)")
    p.add_argument("--info", action="store_true", help="Solo mostrar release y commit actuales")
    p.add_argument("--sin-ejemplos", action="store_true", help="No tocar inputs/output")
    p.add_argument("--sin-ejecutables", action="store_true", help="No tocar los ejecutables")
    a = p.parse_args()

    release = ultima_release(a.tag)
    sha = ultimo_commit(a.ref)
    if a.info or not a.dest:
        print(json.dumps({"tag": release["tag_name"], "sha": sha, "ejemplos": huella_ejemplos(sha)}))
        return

    dest = Path(a.dest)
    if not a.sin_ejemplos:
        actualizar_ejemplos(dest, sha)
    if not a.sin_ejecutables:
        actualizar_ejecutables(dest, release)
    print("Sincronización terminada")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # mensaje claro en el log de Actions
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
