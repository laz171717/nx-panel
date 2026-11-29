"""Pasos del robot de GitHub (lo usa .github/workflows/actualizar.yml). La contraseña llega en la variable RADAR_CLAVE.

  python ci.py antes    → abre la caja: recolector.enc → recolector.py, cache_traducciones.enc → cache_traducciones.json
  python ci.py despues  → cierra la caja: docs/data.json → docs/datos.enc y la caché → cache_traducciones.enc
                          (y borra los archivos en claro para que no se publiquen)
"""
import os, sys

from cifrado import AQUI, clave_local, cifrar_archivo, descifrar_archivo


def r(*p):
    return os.path.join(AQUI, *p)


def antes(k):
    descifrar_archivo(r("recolector.enc"), r("recolector.py"), k)
    if os.path.exists(r("cache_traducciones.enc")):
        descifrar_archivo(r("cache_traducciones.enc"), r("cache_traducciones.json"), k)
    print("Caja abierta: recolector y caché listos")


def despues(k):
    cifrar_archivo(r("docs", "data.json"), r("docs", "datos.enc"), k, comprimir=True)
    cifrar_archivo(r("cache_traducciones.json"), r("cache_traducciones.enc"), k)
    borrar = [r("docs", "data.json"), r("cache_traducciones.json")]
    if os.environ.get("GITHUB_ACTIONS"):  # en las computadoras se queda el recolector en claro (está fuera de git)
        borrar.append(r("recolector.py"))
    for p in borrar:
        if os.path.exists(p):
            os.remove(p)
    print("Caja cerrada: docs/datos.enc y cache_traducciones.enc")


if __name__ == "__main__":
    k = clave_local()
    {"antes": antes, "despues": despues}[sys.argv[1]](k)
