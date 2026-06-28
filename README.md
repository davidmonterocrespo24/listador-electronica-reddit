# 🔧 Reddit Electronics Projects Lister

A web app (Python + Flask + HTML) that lists the most upvoted and most
commented **Arduino, ESP32, electronics and embedded systems** projects on
Reddit, using the official Data API.

It queries several subreddits at once (`r/arduino`, `r/esp32`, `r/electronics`,
`r/embedded`, `r/PrintedCircuitBoard`…), merges the results and ranks them by a
combined score that weighs upvotes + comments.

## ⚠️ Important: you need API credentials

Since 2024–2026, Reddit **blocks anonymous access** (`403 Blocked`) to the
public JSON and RSS endpoints, and now requires pre-approval for API access.
You must:

1. Submit an API access request at the
   [Reddit Data API request form](https://support.reddithelp.com/hc/en-us/requests/new)
   (select *"I'm a developer"* → *"register to use the Reddit API"*).
2. Once approved, create an app at <https://www.reddit.com/prefs/apps>:
   - **type**: `script`
   - **redirect uri**: `http://localhost:8080` (required but unused)
3. Copy the **CLIENT_ID** (string under the app name) and **CLIENT_SECRET**.

Until you have credentials, the app runs in **demo mode** with sample data so
you can preview the interface and ranking.

## 🚀 Installation & usage

```bash
pip install -r requirements.txt

# copy the example and fill in your credentials (optional: demo mode works without it)
cp .env.example .env       # Linux/Mac
# copy .env.example .env   # Windows

python app.py
```

Open <http://127.0.0.1:5000>

## 📁 Project structure

| File                   | Purpose                                                      |
|------------------------|-------------------------------------------------------------|
| `app.py`               | Flask server + filtering/ranking logic + demo fallback      |
| `reddit_client.py`     | Reddit API client (OAuth client_credentials)                |
| `templates/index.html` | Web interface (HTML + CSS + JS, no frameworks)              |
| `datos_demo.json`      | Sample data used in demo mode                                |
| `.env.example`         | Credentials template                                        |
| `requirements.txt`     | Dependencies                                                |

## ⚙️ How the ranking works

```
combined_score = upvotes + comments * 3
```

Comments are weighted x3 because they signal real technical discussion, which
is what sets an **advanced project** apart from a simple viral post. You can
change this in `puntuar_proyecto()` inside `app.py`.

The **"Projects only"** filter discards questions/help posts by looking for
keywords (`project`, `built`, `made`, `DIY`, `PCB`…) and *flairs* like
*Project/Show*. Tune the `PALABRAS_PROYECTO` and `SUBREDDITS` lists in
`app.py` to your taste.

## 🔧 Quick customization

- **More/fewer subreddits** → edit `SUBREDDITS` in `app.py`
- **Default time range** → `periodo` param (`week`/`month`/`year`/`all`)
- **Posts per subreddit** → `limite_por_sub` param (max 100 per the API)

## 📡 API endpoint

The frontend calls a small JSON API you can also use directly:

```
GET /api/proyectos?periodo=month&orden=combinado&solo_proyectos=true
```

Query params: `periodo` (week|month|year|all), `orden`
(combinado|votos|comentarios), `solo_proyectos` (true|false), `sub`
(repeatable), `limite_por_sub` (int).
