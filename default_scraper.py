"""
MegaSource - Arabic Legal Sources
TMDB -> Official "Where to Watch" page
"""

import json
import urllib.error
import urllib.parse
import urllib.request


TITLE = "Arabic Legal Sources"
VERSION = "1.1.0"
DESCRIPTION = "Arabic movies and series - legal external sources"

USER_AGENT = "Mozilla/5.0"

# ضع مفتاح TMDB هنا إذا لم يكن MegaSource يمرره عبر config
TMDB_API_KEY = "6641abaf0b32b7b3ab963dbfa9a87d94"


def _request(url):

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json"
        }
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return (
                response.status,
                response.read().decode(
                    "utf-8",
                    errors="replace"
                )
            )

    except Exception:
        return 0, ""


def _tmdb(path, params=None):

    params = params or {}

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

    movies = data.get("movie_results", [])

    if movies:

        item = movies[0]

        return {
            "type": "movie",
            "id": item.get("id"),
            "title": item.get("title", "")
        }

    shows = data.get("tv_results", [])

    if shows:

        item = shows[0]

        return {
            "type": "series",
            "id": item.get("id"),
            "title": item.get("name", "")
        }

    return None


def get_watch_page(media_type, tmdb_id):

    if media_type == "movie":

        path = f"/movie/{tmdb_id}/watch/providers"

    else:

        path = f"/tv/{tmdb_id}/watch/providers"

    data = _tmdb(path)

    results = data.get("results", {})

    # السعودية أولاً
    saudi = results.get("SA")

    if saudi:

        link = saudi.get("link")

        if link:
            return link

    # في حال لم يوجد مزود سعودي
    for country in results.values():

        if not isinstance(country, dict):
            continue

        link = country.get("link")

        if link:
            return link

    return None


def movie(imdb_id):

    info = imdb_to_tmdb(imdb_id)

    if not info:
        return {}

    link = get_watch_page(
        "movie",
        info["id"]
    )

    if not link:
        return {}

    return {
        "url": link,
        "title": info["title"]
    }


def series(imdb_id, season, episode):

    info = imdb_to_tmdb(imdb_id)

    if not info:
        return {}

    link = get_watch_page(
        "series",
        info["id"]
    )

    if not link:
        return {}

    return {
        "url": link,
        "title": info["title"],
        "season": season,
        "episode": episode
    }


def get_streams(
    media_type,
    media_id,
    config=None
):

    global TMDB_API_KEY

    # دعم إعداد MegaSource
    if isinstance(config, dict):

        key = config.get("tmdb_api_key")

        if key:
            TMDB_API_KEY = str(key).strip()

    if not TMDB_API_KEY:
        return []

    imdb_id = media_id
    season = None
    episode = None

    if ":" in media_id:

        parts = media_id.split(":", 2)

        if len(parts) == 3:

            imdb_id = parts[0]
            season = parts[1]
            episode = parts[2]

    if media_type == "movie":

        info = movie(imdb_id)

        if not info:
            return []

        return [
            {
                "name": TITLE,
                "title": "▶ مشاهدة قانونية",
                "externalUrl": info["url"]
            }
        ]

    if media_type == "series":

        if not season or not episode:
            return []

        info = series(
            imdb_id,
            int(season),
            int(episode)
        )

        if not info:
            return []

        return [
            {
                "name": TITLE,
                "title": (
                    "▶ مشاهدة قانونية "
                    f"S{int(season):02d}E{int(episode):02d}"
                ),
                "externalUrl": info["url"]
            }
        ]

    return []
