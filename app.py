"""
App web para listar los proyectos de Arduino / ESP32 / electrónica más
votados y comentados de Reddit.

Ejecutar:
    pip install -r requirements.txt
    python app.py
Abrir http://127.0.0.1:5000
"""

import os
import json
from flask import Flask, render_template, jsonify, request
from dotenv import load_dotenv

from reddit_client import RedditClient

load_dotenv()

app = Flask(__name__)
cliente = RedditClient()

RUTA_DEMO = os.path.join(os.path.dirname(__file__), "datos_demo.json")


def cargar_demo():
    """Datos de ejemplo para usar mientras Reddit aprueba el acceso a la API."""
    try:
        with open(RUTA_DEMO, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return []

# Subreddits de electrónica que consultamos por defecto
SUBREDDITS = [
    "arduino",
    "esp32",
    "esp8266",
    "electronics",
    "embedded",
    "PrintedCircuitBoard",
    "AskElectronics",
    "diyelectronics",
    "raspberry_pi",
    "microcontrollers",
]

# Palabras que sugieren que un post es un PROYECTO (no una pregunta/duda)
PALABRAS_PROYECTO = [
    "project", "built", "made", "i made", "i built", "diy", "finished",
    "my build", "showcase", "homemade", "prototype", "pcb", "designed",
]


def puntuar_proyecto(post):
    """Score combinado: pondera votos y comentarios.

    Los comentarios pesan más porque indican interés/discusión real, que es
    lo que distingue a un proyecto avanzado de un simple post viral.
    """
    return post["votos"] + post["comentarios"] * 3


def parece_proyecto(post):
    texto = (post["titulo"] or "").lower()
    flair = (post.get("flair") or "").lower()
    if any(p in flair for p in ["project", "show", "build", "diy"]):
        return True
    return any(p in texto for p in PALABRAS_PROYECTO)


@app.route("/")
def index():
    return render_template(
        "index.html",
        subreddits=SUBREDDITS,
        usa_oauth=cliente.usa_oauth,
    )


@app.route("/api/proyectos")
def api_proyectos():
    periodo = request.args.get("periodo", "month")
    orden = request.args.get("orden", "combinado")  # combinado | votos | comentarios
    solo_proyectos = request.args.get("solo_proyectos", "true") == "true"
    subs = request.args.getlist("sub") or SUBREDDITS
    limite_por_sub = int(request.args.get("limite_por_sub", 30))

    todos = []
    errores = []
    modo_demo = False

    if cliente.usa_oauth:
        for sub in subs:
            try:
                posts = cliente.top_posts(sub, periodo=periodo, limite=limite_por_sub)
                todos.extend(posts)
            except Exception as e:  # noqa: BLE001
                errores.append({"subreddit": sub, "error": str(e)})
    else:
        # Sin credenciales: Reddit bloquea el acceso anónimo (403).
        # Usamos datos de demostración hasta que tengas acceso aprobado.
        todos = cargar_demo()
        modo_demo = True

    if solo_proyectos:
        todos = [p for p in todos if parece_proyecto(p)]

    for p in todos:
        p["score_combinado"] = puntuar_proyecto(p)

    claves = {
        "combinado": lambda p: p["score_combinado"],
        "votos": lambda p: p["votos"],
        "comentarios": lambda p: p["comentarios"],
    }
    todos.sort(key=claves.get(orden, claves["combinado"]), reverse=True)

    return jsonify({
        "total": len(todos),
        "periodo": periodo,
        "orden": orden,
        "usa_oauth": cliente.usa_oauth,
        "modo_demo": modo_demo,
        "errores": errores,
        "proyectos": todos[:200],
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)
