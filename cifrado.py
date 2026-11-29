"""Caja fuerte del Radar NEXUS (28-nov-2026).

Todo lo que se publica (datos, lista de videos hechos, código del recolector, caché de traducciones) va CIFRADO
con la contraseña de Lázaro (AES-256-GCM, clave sacada con PBKDF2-SHA256). Sin la contraseña solo se ve basura.
El panel (docs/index.html) descifra lo mismo en el navegador con WebCrypto.

La contraseña NUNCA va en el repositorio:
  - en GitHub está como secreto RADAR_CLAVE (para el robot que actualiza),
  - en cada computadora en local/clave.txt (carpeta local/ excluida de git),
  - en cada teléfono/navegador se escribe una vez en el panel.
"""
import base64, gzip, hashlib, json, os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

AQUI = os.path.dirname(os.path.abspath(__file__))
VUELTAS = 250_000  # debe ser igual que en docs/index.html


def _b64(b):
    return base64.b64encode(b).decode()


def clave_local():
    k = os.environ.get("RADAR_CLAVE")
    p = os.path.join(AQUI, "local", "clave.txt")
    if not k and os.path.exists(p):
        k = open(p, encoding="utf-8").read().strip()
    if not k:
        raise SystemExit("Falta la contraseña del radar: ejecuta «python configurar_clave.py» (o variable RADAR_CLAVE).")
    return k


def _llave(clave, sal):
    return hashlib.pbkdf2_hmac("sha256", clave.encode("utf-8"), sal, VUELTAS, 32)


def cifrar(datos: bytes, clave: str, comprimir=False) -> str:
    """comprimir=True: gzip antes de cifrar (los datos grandes pesan 5 veces menos y el panel carga rápido)."""
    if comprimir:
        datos = gzip.compress(datos, 9)
    sal, iv = os.urandom(16), os.urandom(12)
    c = AESGCM(_llave(clave, sal)).encrypt(iv, datos, None)
    env = {"v": 1, "s": _b64(sal), "i": _b64(iv), "c": _b64(c)}
    if comprimir:
        env["z"] = 1
    return json.dumps(env, separators=(",", ":"))


def descifrar(texto: str, clave: str) -> bytes:
    d = json.loads(texto)
    sal, iv, c = (base64.b64decode(d[k]) for k in ("s", "i", "c"))
    b = AESGCM(_llave(clave, sal)).decrypt(iv, c, None)
    return gzip.decompress(b) if d.get("z") else b


def cifrar_archivo(origen, destino, clave, comprimir=False):
    with open(origen, "rb") as f:
        t = cifrar(f.read(), clave, comprimir)
    with open(destino, "w", encoding="utf-8") as f:
        f.write(t)


def descifrar_archivo(origen, destino, clave):
    with open(origen, encoding="utf-8") as f:
        b = descifrar(f.read(), clave)
    with open(destino, "wb") as f:
        f.write(b)


def buzon(clave):
    """Nombre del buzón de pedidos en ntfy.sh: sale de la contraseña, así nadie más puede adivinarlo."""
    return "rn" + hashlib.sha256(("radar-nexus-pedidos:" + clave).encode("utf-8")).hexdigest()[:30]
