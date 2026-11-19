# -*- coding: utf-8 -*-
"""
Created on Tue Dec 16 16:02:25 2025

@author: inigo.barberena
"""

#Importar librerías
import shutil
import os
from pathlib import Path
import subprocess
import sys
#Script para compilar el script para windows

def compilacion():
    #Comprobar el error handling
    print("--------------------------------")
    print("Comprobando el error handling")
    direccion_script = r"/Volumes/NO NAME/Source_code/vfsmod-gui.py"
    
    with open(direccion_script, "r", encoding="utf-8") as f:
        codigo = f.read()
    
    if "#sys.excepthook = global_exception_handler" in codigo:
        codigo = codigo.replace("#sys.excepthook = global_exception_handler", "sys.excepthook = global_exception_handler")
        with open(direccion_script, "w", encoding="utf-8") as f:
            f.write(codigo)
        print("Error handling corregido")
    
    print("Error handling comprobado")
    print("--------------------------------")
    
    
    #Meter las carpetas necesarias en el ejecutable
    print("Actualizando ciertos archivos (.py, ejecutables etc.)")
    #Archivo .py
    src =  r"/Volumes/NO NAME/Source_code/vfsmod-gui.py"
    dst = r"/Users/inigo/Documents/vfsmod-gui/vfsmod-gui.py"
    shutil.copy2(src, dst)


    #Ejecutables
    src_2 = r"/Volumes/NO NAME/Source_code/executables"
    dst_2 = r"/Users/inigo/Documents/vfsmod-gui/executables"

        
    if os.path.exists(dst_2):
        shutil.rmtree(dst_2)
    
    shutil.copytree(src_2, dst_2)


    #Carpeta ui
    src = r"/Volumes/NO NAME/Source_code/ui/"
    dst = r"/Users/inigo/Documents/vfsmod-gui/ui/"

    src_2 = r"/Volumes/NO NAME/Source_code/executables/"
    dst_2 = r"/Users/inigo/Documents/vfsmod-gui/executables/"

    shutil.copytree(src, dst, dirs_exist_ok=True)
    shutil.copytree(src_2, dst_2, dirs_exist_ok=True)
    
    print("Archivos actualizados")
    print("--------------------------------")
    
        
    #Hacer la compilación en pyinstaller
    #Ejecutar pyinstaller
    print("Ejecutando pyinstaller")
    #subprocess.run("conda activate vfsmod", shell=True, check=True)
    python_exe = "python3"

    # 2. Definimos las rutas base para que el script sea más legible
    base_path = "/Users/inigo/Documents/vfsmod-gui"
    dist_path = "/Users/inigo/Documents/vfsmod_distributions"
    command = [
        python_exe, "-m", "PyInstaller",
        "--noconfirm",
        "--onedir",
        "--windowed",
        "--noupx",
        "--clean",
        "--log-level=WARN",
        "--icon", os.path.join(base_path, "icon.ico"),
        "--distpath", dist_path,
        
        # Añadir datos (--add-data)
        # Nota: En Windows el separador es ';', en macOS/Linux es ':'
        "--add-data", f"{os.path.join(base_path, 'ui')}:ui/",
        "--add-data", f"{os.path.join(base_path, 'resources.py')}:.",
        "--add-data", f"{os.path.join(base_path, 'libraries')}:libraries/",
        "--add-data", f"{os.path.join(base_path, 'images')}:images/",
        "--add-data", f"{os.path.join(base_path, 'executables')}:executables/",
        "--add-data", f"{os.path.join(base_path, 'license.txt')}:.",
        "--add-data", f"{os.path.join(base_path, 'images/about.png')}:.",
        "--add-data", f"{os.path.join(base_path, 'images/cc.svg')}:.",
        "--add-data", f"{os.path.join(base_path, 'images/by.svg')}:.",
        "--add-data", f"{os.path.join(base_path, 'images/nd.svg')}:.",
        "--collect-all", "scipy",
            
        # 2. IMPORTS CRÍTICOS QUE SUELEN FALLAR
        "--hidden-import", "scipy._lib.messagestream",
        "--hidden-import", "scipy.special.cython_special",
        "--hidden-import", "scipy.optimize._highs.pyhighs",
        "--hidden-import", "scipy.linalg._matfuncs_sqrtm_triu",

        # Hidden imports
        "--hidden-import", "pandas",
        "--hidden-import", "numpy",
        "--hidden-import", "PyQt5.uic",
        "--hidden-import", "PyQt5.QtWidgets",
        "--hidden-import", "multiprocessing",
        "--hidden-import", "multiprocessing.Pool",
        "--hidden-import", "pathlib",
        "--hidden-import", "matplotlib.backends.backend_pdf",
        "--hidden-import", "matplotlib.backends.backend_agg",
        "--hidden-import", "matplotlib.backends.backend_tkagg",
        "--hidden-import", "matplotlib.backends.backend_ps",
        "--hidden-import", "matplotlib.backends.backend_svg",
        "--hidden-import", "matplotlib.pyplot",

        # Script principal
        os.path.join(base_path, "vfsmod-gui.py")
    ]

    print(f"--- Iniciando compilación de vfsmod-gui ---")

    try:
        # Ejecutamos el proceso
        subprocess.run(command, check=True)
        print(f"\n✅ Compilación finalizada con éxito. Revisa: {dist_path}")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Error durante la compilación: {e}")
        return
        
    print("Pyinstaller ejecutado")
    print("--------------------------------")
    
    
    
    #Meter el archivo de sobol en la carpeta
    print("Metiendo el archivo sobol")
    src = r"/Users/inigo/Library/Python/3.9/lib/python/site-packages/scipy/stats/_sobol_direction_numbers.npz"
    dst = r"/Users/inigo/Documents/vfsmod_distributions/vfsmod-gui.app/Contents/Frameworks/scipy/stats/_sobol_direction_numbers.npz"
    shutil.copy2(src, dst)
    print("Archivo de sobol metido")
    print("--------------------------------")
    
    #Correr el archivo packages
    print("Corriendo packages")
    pkgproj = Path(r"/Users/inigo/vfsmod-w/vfsmod-w.pkgproj")
    result = subprocess.run([r"/usr/local/bin/packagesbuild",str(pkgproj)],capture_output=True,text = True)
    
    if result.returncode == 0:
        print("Build completado correctamente")
    else:
        print("Error al construir el paquete")
        return
    
    print("--------------------------------")
    
    #Meterlo en la carpeta de git
    print("Copiarlo al USB")
    src = r"/Users/inigo/vfsmod-w/build/vfsmod-gui.pkg"
    dst = r"/Volumes/NO NAME/vfsmod_gui.pkg"
    shutil.copy2(src, dst)
    print("Distribución copiada y pegada en el USB")
    
    print("--------------------------------")
    print("ÉXITO EN LA COMPILACIÓN, AHORA ENVIARLO A LA CARPETA GIT Y LUEGO A GITHUB")
    

compilacion()






