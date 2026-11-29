"""Buzón de pedidos del Radar NEXUS (28-nov-2026).

En el panel, «🎬 Video → HP» o «🎬 Video → Asus» manda el tema (cifrado con la contraseña) al buzón de ntfy.sh.
Este programa corre escondido en cada computadora (tarea programada «Radar NEXUS pedidos», al iniciar sesión),
mira el buzón cada 15 s y SOLO coge los pedidos con el nombre de esta computadora. Con cada uno abre una ventana
que ejecuta el bot de guiones (GUIONES_BOT/generar_guion.py) con el tema. Luego se le dice a Claude
«haz el video del guion FECHA_ID».

  pythonw escuchar_pedidos.py                 (lo lanza la tarea; el nombre sale de local/equipo.json)
  python  escuchar_pedidos.py --probar        (dice si ve el buzón y cuántos pedidos hay, sin hacer nada)
  python  escuchar_pedidos.py --hacer ARCHIVO (uso interno: la ventana del bot)

local/equipo.json: {"equipo": "HP"}  o  {"equipo": "ASUS"}   (opcional: "bot": ruta de generar_guion.py)
Si un pedido llega con la computadora apagada, se recoge al encenderla (ntfy lo guarda 12 h).
"""
import datetime, json, os, socket, subprocess, sys, time, urllib.request

from cifrado import AQUI, buzon, clave_local, descifrar

for _s in (sys.stdout, sys.stderr):  # que las tildes y los ✔ no rompan la consola de Windows
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

LOCAL = os.path.join(AQUI, "local")
VISTOS = os.path.join(LOCAL, "pedidos_vistos.json")
LOG = os.path.join(LOCAL, "pedidos.log")
BOT_DEFECTO = os.path.join(os.path.expanduser("~"), "Desktop", "bot de football", "GUIONES_BOT", "generar_guion.py")


def config():
    p = os.path.join(LOCAL, "equipo.json")
    c = json.load(open(p, encoding="utf-8-sig")) if os.path.exists(p) else {}
    if not c.get("equipo"):
        raise SystemExit("Falta local/equipo.json con {\"equipo\": \"HP\"} o {\"equipo\": \"ASUS\"}")
    c["equipo"] = c["equipo"].upper()
    c.setdefault("bot", BOT_DEFECTO)
    return c


def log(m):
    os.makedirs(LOCAL, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S  ") + m + "\n")


def leer_buzon(k, desde="12h"):
    url = f"https://ntfy.sh/{buzon(k)}/json?poll=1&since={desde}"
    t = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "radar-nexus"}), timeout=30).read().decode("utf-8")
    out = []
    for linea in t.splitlines():
        if linea.strip():
            e = json.loads(linea)
            if e.get("event") == "message":
                out.append(e)
    return out


def abrir_pedido(e, k):
    try:
        return json.loads(descifrar(e["message"], k))
    except Exception:
        return None  # no es nuestro o es de otra contraseña


def cargar_vistos():
    try:
        return set(json.load(open(VISTOS, encoding="utf-8")))
    except Exception:
        return set()


def guardar_vistos(v):
    json.dump(sorted(v)[-300:], open(VISTOS, "w", encoding="utf-8"))


def lanzar(pedido, c):
    os.makedirs(LOCAL, exist_ok=True)
    arch = os.path.join(LOCAL, "ultimo_pedido.txt")
    with open(arch, "w", encoding="utf-8") as f:
        f.write(pedido["texto"])
    py = sys.executable.replace("pythonw.exe", "python.exe")
    subprocess.Popen([py, os.path.abspath(__file__), "--hacer", arch], cwd=AQUI, creationflags=subprocess.CREATE_NEW_CONSOLE)


def hacer(arch):
    """La ventana que ve Lázaro: ejecuta el bot de guiones con el tema recibido."""
    os.system("chcp 65001 >nul & title Pedido del radar - bot de guiones")
    c = config()
    texto = open(arch, encoding="utf-8").read()
    print("\n  PEDIDO DEL RADAR PARA ESTA COMPUTADORA (" + c["equipo"] + ")\n")
    print("  " + texto.splitlines()[1] if len(texto.splitlines()) > 1 else texto[:120])
    print()
    if not os.path.exists(c["bot"]):
        print("  No encuentro el bot de guiones en:", c["bot"])
        print("  El tema quedó guardado en", arch, "— pégaselo a Claude.")
    else:
        subprocess.run([sys.executable, c["bot"], texto])
    print()
    input("  Pulsa Enter para cerrar esta ventana…")


def probar():
    c = config()
    k = clave_local()
    es = leer_buzon(k)
    mios = [p for p in (abrir_pedido(e, k) for e in es) if p]
    print(f"Equipo: {c['equipo']} · buzón OK · pedidos en las últimas 12 h: {len(mios)} "
          f"(para esta computadora: {sum(1 for p in mios if p.get('para', '').upper() == c['equipo'])})")
    print("Bot de guiones:", c["bot"], "✔" if os.path.exists(c["bot"]) else "✘ NO EXISTE")


def escuchar():
    try:  # una sola copia a la vez
        candado = socket.socket(); candado.bind(("127.0.0.1", 47817))
    except OSError:
        return
    c = config()
    k = clave_local()
    vistos = cargar_vistos()
    primera = not os.path.exists(VISTOS)
    log(f"Escuchando como {c['equipo']}")
    while True:
        try:
            for e in leer_buzon(k):
                if e["id"] in vistos:
                    continue
                vistos.add(e["id"])
                p = abrir_pedido(e, k)
                if not p or p.get("para", "").upper() != c["equipo"]:
                    continue
                if primera:  # al instalar: no rehacer pedidos viejos
                    continue
                titulo = (p["texto"].splitlines()[1] if len(p["texto"].splitlines()) > 1 else "")[:80]
                log(f"Pedido recibido: {titulo}")
                lanzar(p, c)
            guardar_vistos(vistos)
            primera = False
        except Exception as ex:
            log(f"Aviso: {ex}")
            time.sleep(45)
        time.sleep(15)


if __name__ == "__main__":
    if "--hacer" in sys.argv:
        hacer(sys.argv[sys.argv.index("--hacer") + 1])
    elif "--probar" in sys.argv:
        probar()
    else:
        escuchar()
