"""Herramienta del Radar NEXUS para las computadoras (HP y Asus).

  python radar.py clave            → escribir la contraseña en ESTA computadora (local/clave.txt). Se escribe a ciegas.
  python radar.py clave --github   → además la guarda en GitHub (secreto RADAR_CLAVE) y vuelve a cifrar todo con ella.
                                     Solo en UNA computadora y solo cuando se cambia la contraseña.
  python radar.py hecho "gta 6" "silksong" …   → añade palabras a la lista de videos hechos (cifrada) y la sube
  python radar.py hechos           → muestra la lista de videos hechos
  python radar.py subir-codigo     → cifra recolector.py (en claro solo aquí) y lo sube
  python radar.py probar           → comprueba que la contraseña de aquí abre los datos publicados

Necesita: pip install cryptography · git y gh conectados a la cuenta laz171717 (para subir).
"""
import getpass, json, os, subprocess, sys

from cifrado import AQUI, clave_local, cifrar, descifrar, cifrar_archivo

REPO = "laz171717/nx-panel"
GH = r"C:\Program Files\GitHub CLI\gh.exe" if os.path.exists(r"C:\Program Files\GitHub CLI\gh.exe") else "gh"


def r(*p):
    return os.path.join(AQUI, *p)


def git(*a, ok=False):
    p = subprocess.run(["git", *a], cwd=AQUI, capture_output=True, text=True)
    if p.returncode and not ok:
        raise SystemExit(f"git {' '.join(a)} falló:\n{p.stderr or p.stdout}")
    return p.stdout


def bajar():
    git("pull", "--rebase", "-X", "theirs", "-q", ok=True)


def subir(archivos, mensaje):
    git("add", *archivos)
    if not git("diff", "--cached", "--name-only").strip():
        print("No había cambios que subir.")
        return
    git("commit", "-q", "-m", mensaje)
    for _ in range(3):  # el robot sube datos a menudo: si choca, bajar y reintentar
        if subprocess.run(["git", "push", "-q", "-u", "origin", "HEAD"], cwd=AQUI).returncode == 0:
            print("Subido ✔")
            return
        bajar()
    raise SystemExit("No se pudo subir: revisa la conexión o que gh esté conectado a laz171717.")


def leer_hechos(k):
    p = r("docs", "hechos.enc")
    return json.loads(descifrar(open(p, encoding="utf-8").read(), k)) if os.path.exists(p) else []


def guardar_hechos(lista, k):
    with open(r("docs", "hechos.enc"), "w", encoding="utf-8") as f:
        f.write(cifrar(json.dumps(lista, ensure_ascii=False).encode("utf-8"), k))


def cmd_clave(con_github):
    print("Escribe la contraseña del radar (no se ve mientras escribes).")
    k1 = getpass.getpass("Contraseña: ").strip()
    k2 = getpass.getpass("Repítela:   ").strip()
    if not k1 or k1 != k2:
        raise SystemExit("No coinciden o está vacía. No se cambió nada.")
    if len(k1) < 10:
        raise SystemExit("Muy corta: usa al menos 10 caracteres (mejor una frase, p. ej. «balon azul de miami 77»).")
    viejos = None
    if con_github:
        bajar()
        try:
            viejos = leer_hechos(clave_local()) if os.path.exists(r("local", "clave.txt")) else None
        except Exception:
            viejos = None
    os.makedirs(r("local"), exist_ok=True)
    with open(r("local", "clave.txt"), "w", encoding="utf-8") as f:
        f.write(k1)
    print("Guardada en esta computadora ✔ (local/clave.txt, no se sube a internet)")
    if not con_github:
        return
    # secreto de GitHub (se manda por la entrada estándar: no queda en ningún archivo ni en la pantalla)
    p = subprocess.run([GH, "secret", "set", "RADAR_CLAVE", "-R", REPO], input=k1, text=True, capture_output=True)
    if p.returncode:
        raise SystemExit("No se pudo guardar en GitHub: " + (p.stderr or p.stdout))
    print("Guardada en GitHub ✔ (secreto RADAR_CLAVE)")
    # volver a cifrar todo con la contraseña nueva
    if viejos is None and os.path.exists(r("local", "hechos_inicial.json")):
        viejos = json.load(open(r("local", "hechos_inicial.json"), encoding="utf-8"))
    guardar_hechos(viejos or [], k1)
    cifrar_archivo(r("recolector.py"), r("recolector.enc"), k1)
    archivos = ["docs/hechos.enc", "recolector.enc"]
    if os.path.exists(r("cache_traducciones.json")):
        cifrar_archivo(r("cache_traducciones.json"), r("cache_traducciones.enc"), k1)
        archivos.append("cache_traducciones.enc")
    for viejo in ("docs/datos.enc",):  # datos con la contraseña vieja: el robot los rehace
        if os.path.exists(r(viejo)):
            git("rm", "-q", "--cached", viejo, ok=True)
            os.remove(r(viejo))
            archivos.append(viejo)
    subir(archivos, "Contraseña nueva: todo cifrado otra vez")
    subprocess.run([GH, "workflow", "run", "actualizar.yml", "-R", REPO])
    print("Actualización lanzada: en 2-3 minutos el panel tendrá datos nuevos.")


def cmd_hecho(palabras):
    k = clave_local()
    bajar()
    lista = leer_hechos(k)
    nuevas = [p.strip().lower() for p in palabras if p.strip() and p.strip().lower() not in lista]
    if not nuevas:
        print("Ya estaban todas en la lista.")
        return
    guardar_hechos(lista + nuevas, k)
    subir(["docs/hechos.enc"], "Hechos: " + ", ".join(nuevas)[:60])
    print("Añadidas:", ", ".join(nuevas))


def cmd_subir_codigo():
    k = clave_local()
    bajar()
    cifrar_archivo(r("recolector.py"), r("recolector.enc"), k)
    subir(["recolector.enc"], "Recolector actualizado")


def cmd_probar():
    import urllib.request
    k = clave_local()
    base = "https://" + REPO.split("/")[0] + ".github.io/" + REPO.split("/")[1] + "/"
    for nombre in ("datos.enc", "hechos.enc"):
        t = urllib.request.urlopen(base + nombre, timeout=30).read().decode()
        d = json.loads(descifrar(t, k))
        print(f"{nombre}: OK", f"({len(d.get('temas', []))} temas, actualizado {d.get('actualizado')})" if isinstance(d, dict) else f"({len(d)} palabras)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
    elif a[0] == "clave":
        cmd_clave("--github" in a)
    elif a[0] == "hecho":
        cmd_hecho(a[1:])
    elif a[0] == "hechos":
        print("\n".join(leer_hechos(clave_local())))
    elif a[0] == "subir-codigo":
        cmd_subir_codigo()
    elif a[0] == "probar":
        cmd_probar()
    else:
        print(__doc__)
