import json
import urllib.error
import urllib.parse
import urllib.request

TITLE = "Arabic Legal Sources"
VERSION = "1.0.0"
DESCRIPTION = "Arabic movies and series - legal providers"

USER_AGENT = "Mozilla/5.0"

TMDB_API_KEY = "6641abaf0b32b7b3ab963dbfa9a87d94"


def _request(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT}
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, r.read().decode("utf-8", errors="replace")
    except Exception:
        return 0, ""


def _tmdb(path, params):
    params["api_key"] = TMDB_API_KEY

    url = (
        "https://api.themoviedb.org/3"
        + path
        + "?"
        + urllib.parse.urlencode(params)
    )

    status, body = _request(url)

    if status != 200:
        return {}

    try:
        return json.loads(body)
    except Exception:
        return {}


def imdb_to_tmdb(imdb_id):

    data = _tmdb(
        "/find/" + urllib.parse.quote(imdb_id),
        {
            "external_source": "imdb_id"
        }
    )

    if data.get("movie_results"):
        x = data["movie_results"][0]

        return {
            "type": "movie",
            "id": x["id"],
            "title": x.get("title", "")
        }

    if data.get("tv_results"):
        x = data["tv_results"][0]

        return {
            "type": "tv",
            "id": x["id"],
            "title": x.get("name", "")
        }

    return None


def _providers(media_type, tmdb_id):

    endpoint = (
        f"/movie/{tmdb_id}/watch/providers"
        if media_type == "movie"
        else f"/tv/{tmdb_id}/watch/providers"
    )

    data = _tmdb(endpoint, {})
    saudi = data.get("results", {}).get("SA", {})

    providers = []

    for group in ("flatrate", "free", "ads", "rent", "buy"):

        for provider in saudi.get(group, []):

            name = provider.get("provider_name")
            logo = provider.get("logo_path")

            if name and name not in [x["name"] for x in providers]:

                providers.append({
                    "name": name,
                    "logo": (
                        "https://image.tmdb.org/t/p/w92"
                        + logo
                        if logo else ""
                    )
                })

    link = saudi.get("link")

    return providers, link


def movie(imdb_id):

    info = imdb_to_tmdb(imdb_id)

    if not info:
        return {}

    providers, link = _providers(
        "movie",
        info["id"]
    )

    if not link:
        return {}

    return {
        "url": link,
        "title": info["title"],
        "providers": providers
    }


def series(imdb_id, season, episode):

    info = imdb_to_tmdb(imdb_id)

    if not info:
        return {}

    providers, link = _providers(
        "tv",
        info["id"]
    )

    if not link:
        return {}

    return {
        "url": link,
        "title": info["title"],
        "season": season,
        "episode": episode,
        "providers": providers
    }


def get_streams(media_type, media_id, config=None):

    global TMDB_API_KEY

    if config and config.get("tmdb_api_key"):
        TMDB_API_KEY = config["tmdb_api_key"]

    if not TMDB_API_KEY:
        return []

    imdb_id = media_id
    season = episode = None

    if ":" in media_id:

        parts = media_id.split(":", 2)

        if len(parts) == 3:
            imdb_id = parts[0]
            season = parts[1]
            episode = parts[2]

    if media_type == "movie":

        info = movie(imdb_id)

    elif media_type == "series" and season and episode:

        info = series(
            imdb_id,
            int(season),
            int(episode)
        )

    else:
        return []

    if not info or not info.get("url"):
        return []

    provider_names = ", ".join(
        x["name"]
        for x in info.get("providers", [])
    )

    title = (
        "مشاهدة قانونية"
        + (f" — {provider_names}" if provider_names else "")
    )

    return [
        {
            "name": TITLE,
            "title": title,
            "url": info["url"],
            "behaviorHints": {
                "notMyMetadata": True,
                "proxyHeaders": {
                    "request": {
                        "User-Agent": USER_AGENT
                    }
                }
            }
        }
  ]
