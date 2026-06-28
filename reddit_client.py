"""
Cliente ligero para la API de Reddit.

Dos modos de funcionamiento:

1. OAuth (recomendado): si defines REDDIT_CLIENT_ID y REDDIT_CLIENT_SECRET
   (creando una "app" tipo *script* en https://www.reddit.com/prefs/apps)
   se usa el grant `client_credentials`, que da acceso de solo lectura con
   un límite de ~100 peticiones/minuto.

2. Fallback público: si no hay credenciales, se consultan los endpoints
   `https://www.reddit.com/r/<sub>/top.json`. Funciona sin registro pero
   Reddit limita mucho por IP/User-Agent, así que para uso real conviene OAuth.
"""

import os
import time
import requests

USER_AGENT = "python:listador-proyectos-electronica:v1.0 (by /u/tu_usuario)"

# Endpoints según el modo
OAUTH_BASE = "https://oauth.reddit.com"
PUBLIC_BASE = "https://www.reddit.com"
TOKEN_URL = "https://www.reddit.com/api/v1/access_token"


class RedditClient:
    def __init__(self, client_id=None, client_secret=None):
        self.client_id = client_id or os.getenv("REDDIT_CLIENT_ID")
        self.client_secret = client_secret or os.getenv("REDDIT_CLIENT_SECRET")
        self._token = None
        self._token_expira = 0
        self.usa_oauth = bool(self.client_id and self.client_secret)

    # ---- Autenticación OAuth ----
    def _get_token(self):
        if self._token and time.time() < self._token_expira - 30:
            return self._token

        resp = requests.post(
            TOKEN_URL,
            auth=(self.client_id, self.client_secret),
            data={"grant_type": "client_credentials"},
            headers={"User-Agent": USER_AGENT},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        self._token = data["access_token"]
        self._token_expira = time.time() + data.get("expires_in", 3600)
        return self._token

    # ---- Petición genérica ----
    def _get(self, path, params=None):
        params = params or {}
        if self.usa_oauth:
            headers = {
                "User-Agent": USER_AGENT,
                "Authorization": f"bearer {self._get_token()}",
            }
            url = f"{OAUTH_BASE}{path}"
        else:
            headers = {"User-Agent": USER_AGENT}
            url = f"{PUBLIC_BASE}{path}"
            if path.endswith(".json") is False and ".json" not in path:
                url += ".json"

        resp = requests.get(url, headers=headers, params=params, timeout=20)
        resp.raise_for_status()
        return resp.json()

    # ---- API pública del cliente ----
    def top_posts(self, subreddit, periodo="month", limite=50):
        """Devuelve los posts top de un subreddit en un periodo dado.

        periodo: hour | day | week | month | year | all
        """
        path = f"/r/{subreddit}/top"
        if not self.usa_oauth:
            path += ".json"
        data = self._get(path, params={"t": periodo, "limit": limite})
        posts = []
        for hijo in data.get("data", {}).get("children", []):
            d = hijo.get("data", {})
            posts.append(_normalizar_post(d, subreddit))
        return posts


def _normalizar_post(d, subreddit):
    """Extrae solo los campos que nos interesan de un post de Reddit."""
    return {
        "id": d.get("id"),
        "titulo": d.get("title"),
        "subreddit": d.get("subreddit", subreddit),
        "autor": d.get("author"),
        "votos": d.get("score", 0),
        "ratio": d.get("upvote_ratio"),
        "comentarios": d.get("num_comments", 0),
        "url": d.get("url"),
        "permalink": "https://www.reddit.com" + d.get("permalink", ""),
        "creado": d.get("created_utc"),
        "miniatura": _miniatura(d),
        "flair": d.get("link_flair_text"),
        "texto": (d.get("selftext") or "")[:300],
    }


def _miniatura(d):
    """Intenta sacar una imagen de previsualización válida."""
    prev = d.get("preview", {})
    imgs = prev.get("images")
    if imgs:
        src = imgs[0].get("source", {}).get("url")
        if src:
            return src.replace("&amp;", "&")
    thumb = d.get("thumbnail", "")
    if thumb and thumb.startswith("http"):
        return thumb
    return None
