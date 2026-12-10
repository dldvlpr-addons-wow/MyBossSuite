#!/usr/bin/env python3
"""Transport WarcraftLogs v2 partage par les ingesteurs.

Extrait de `wcl_ingest.py` quand un deuxieme consommateur est apparu
(`wcl_alerts.py`) : OAuth, GraphQL, decouverte de logs et pagination d'events
sont identiques quelle que soit la data qu'on en tire. Le reste — quels events
on demande et comment on les agrege — reste propre a chaque script.
"""

from __future__ import annotations

import base64
import hashlib
import http.client
import http.server
import json
import os
import pathlib
import re
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

# Chaque version du jeu a son propre site WarcraftLogs (retail sur www, les
# versions Classic sur un sous-domaine) : rapports, codes et classements n'y
# sont pas partages. Un rapport se lit sur le site qui l'heberge — le domaine
# de son URL —, d'ou `--site`. Les URLs ci-dessous sont reecrites par
# `use_site()`.
DEFAULT_SITE = "www.warcraftlogs.com"
# Seuls des sous-domaines de warcraftlogs.com : la cle API et le jeton partent
# vers cet hote, ils ne doivent jamais pouvoir partir ailleurs.
_SITE_PATTERN = re.compile(r"^[a-z0-9-]+\.warcraftlogs\.com$")

TOKEN_URL = "https://www.warcraftlogs.com/oauth/token"
AUTHORIZE_URL = "https://www.warcraftlogs.com/oauth/authorize"

# Deux endpoints, deux authentifications. `/client` suffit pour tout ce qui est
# public et se contente du couple ID/secret. `/user` est le seul a servir les
# rapports ARCHIVES (plus de 2 ans), et il exige un jeton d'UTILISATEUR : c'est
# l'abonnement du compte qui ouvre les archives, pas la cle applicative.
API_URL = "https://www.warcraftlogs.com/api/v2/client"
USER_API_URL = "https://www.warcraftlogs.com/api/v2/user"

# L'endpoint reellement utilise pour la session en cours. Fixe une fois par
# `authenticate()` : les appelants de `graphql` n'ont pas a savoir sous quelle
# identite ils tournent.
ACTIVE_API_URL = API_URL
ACTIVE_SITE = DEFAULT_SITE


def normalize_site(value: str) -> str:
    """Hote WarcraftLogs valide, depuis un hote nu ou une URL de rapport collee."""
    host = str(value or "").strip().lower()
    host = re.sub(r"^https?://", "", host).split("/", 1)[0]
    if not _SITE_PATTERN.match(host):
        raise WCLError(
            "site WarcraftLogs invalide : %r (attendu un hote *.warcraftlogs.com, "
            "celui de l'URL du rapport, ex. classic.warcraftlogs.com)" % clean_text(value))
    return host


def use_site(site: str) -> None:
    """Fait pointer OAuth et l'API sur le site qui heberge les rapports."""
    global TOKEN_URL, AUTHORIZE_URL, API_URL, USER_API_URL, ACTIVE_API_URL, ACTIVE_SITE
    host = normalize_site(site)
    ACTIVE_SITE = host
    TOKEN_URL = "https://%s/oauth/token" % host
    AUTHORIZE_URL = "https://%s/oauth/authorize" % host
    # forever.warcraftlogs.com rend le jeton mais refuse l'API (HTTP 401) : son
    # API passe par www, et c'est le jeton qui la fait servir les donnees Forever.
    api_host = "www.warcraftlogs.com" if host == "forever.warcraftlogs.com" else host
    API_URL = "https://%s/api/v2/client" % api_host
    USER_API_URL = "https://%s/api/v2/user" % api_host
    ACTIVE_API_URL = API_URL


def site_hint(flavor, site: str):
    """Avertissement quand une flavor Classic interroge le site retail, ou None."""
    try:
        host = normalize_site(site)
    except WCLError:
        return None  # authenticate() le refusera avec le bon message
    if flavor and flavor != "retail" and host == DEFAULT_SITE:
        return ("attention : flavor %s sur %s, le site des rapports RETAIL. Un rapport "
                "Classic se lit sur le site de son URL : ajoute --site <hote du rapport>."
                % (flavor, DEFAULT_SITE))
    return None

# Doit correspondre A L'IDENTIQUE a une redirect URL enregistree sur le client
# API (https://www.warcraftlogs.com/api/clients/). OAuth compare la chaine
# entiere, port et chemin compris.
DEFAULT_REDIRECT_PORT = 4480
# Port de redirection OAuth de la session, pour que le conseil d'archive cite
# celui de --auth-port et non le defaut.
ACTIVE_REDIRECT_PORT = DEFAULT_REDIRECT_PORT
REDIRECT_PATH = "/callback"

# Sans scope demande, l'autorisation aboutit quand meme et rend un jeton
# parfaitement valide — qui se fait ensuite refuser le CONTENU des rapports,
# sans 401 ni rien qui pointe vers la cause. `view-private-reports` est celui
# qui compte ici ; `view-user-profile` l'accompagne pour pouvoir interroger le
# compte (cf. --whoami, seul moyen de distinguer un scope manquant d'un
# abonnement non pris en compte).
SCOPES = ("view-user-profile", "view-private-reports")

FLAVORS = ["vanilla", "tbc", "wrath", "cata", "mists", "retail"]

_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def clean_text(value) -> str:
    """Retire les caracteres de controle d'une valeur venue de WCL (ou du boss mod).

    Deux usages : une sequence d'echappement n'atteint pas le terminal, et un
    saut de ligne ne termine pas un commentaire Lua `--` pour injecter du code
    dans un fichier de data genere."""
    return _CONTROL_CHARS.sub("", str(value))


class WCLError(RuntimeError):
    pass


# URLError et HTTPError sont des OSError : on les attrape avant, pour garder leur
# message. Le reste (TimeoutError, ConnectionResetError, HTTPException, corps non
# JSON) doit lui aussi sortir en WCLError.
TRANSPORT_ERRORS = (OSError, http.client.HTTPException, ValueError)


# ----------------------------------------------------------------------------
# Identifiants
# ----------------------------------------------------------------------------

# Un secret n'a rien a faire dans le depot : il se lit dans l'environnement, ou
# dans un `.env` non versionne. Le fichier est un CONFORT, pas une deuxieme
# source de verite — l'environnement garde la priorite, pour qu'un `.env` oublie
# ne prenne jamais le pas sur ce qu'un CI ou un shell a explicitement pose.
CREDENTIAL_VARS = ("WCL_CLIENT_ID", "WCL_CLIENT_SECRET")

# Cherche a cote du depot d'abord, puis dans le repertoire courant : lancer les
# scripts depuis la racine est le cas nominal, mais on ne l'impose pas.
DOTENV_DIRS = (
    pathlib.Path(__file__).resolve().parents[2],
    pathlib.Path.cwd(),
)


def parse_dotenv(text: str) -> dict:
    """Lit un `.env` minimal : KEY=VALUE, un par ligne.

    Volontairement pauvre — pas d'interpolation, pas de multi-ligne. Un `.env`
    qui aurait besoin de plus serait un fichier de config, et un fichier de
    config n'a pas sa place ici. `export ` en tete est tolere pour qu'un meme
    fichier serve aussi a `source .env` sous bash.
    """
    values = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        key, sep, value = line.partition("=")
        if not sep:
            continue
        key = key.strip()
        value = value.strip()
        # Les guillemets sont retires seulement s'ils encadrent la valeur : un
        # secret peut legitimement contenir une quote au milieu.
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key:
            values[key] = value
    return values


def load_dotenv() -> dict:
    """Fusionne les `.env` trouves. Un fichier illisible est ignore en silence.

    Silencieux parce qu'un `.env` absent est le cas normal (l'environnement
    suffit) : c'est `load_credentials` qui parle quand il manque vraiment
    quelque chose, avec un message qui couvre les deux sources a la fois.
    """
    values = {}
    seen = set()
    for directory in DOTENV_DIRS:
        path = (directory / ".env").resolve()
        if path in seen:
            continue
        seen.add(path)
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        values.update(parse_dotenv(text))
    return values


def load_credentials() -> tuple:
    """Rend (client_id, client_secret), ou leve WCLError en expliquant ou les mettre."""
    found = {name: os.environ.get(name) or "" for name in CREDENTIAL_VARS}
    if not all(found.values()):
        from_file = load_dotenv()
        for name in CREDENTIAL_VARS:
            if not found[name]:
                found[name] = (from_file.get(name) or "").strip()

    missing = [name for name in CREDENTIAL_VARS if not found[name]]
    if missing:
        raise WCLError(
            "%s manquant(s).\n"
            "Cree un client API sur https://www.warcraftlogs.com/api/clients/, puis\n"
            "soit un fichier `.env` a la racine du depot (non versionne) :\n"
            "    WCL_CLIENT_ID=...\n"
            "    WCL_CLIENT_SECRET=...\n"
            "soit des variables d'environnement (bash : `export WCL_CLIENT_ID=...`,\n"
            "PowerShell : `$env:WCL_CLIENT_ID = '...'`)."
            % " / ".join(missing)
        )
    return found[CREDENTIAL_VARS[0]], found[CREDENTIAL_VARS[1]]


# ----------------------------------------------------------------------------
# Transport
# ----------------------------------------------------------------------------

def get_token(client_id: str, client_secret: str) -> str:
    data = urllib.parse.urlencode({"grant_type": "client_credentials"}).encode()
    request = urllib.request.Request(TOKEN_URL, data=data)
    credentials = f"{client_id}:{client_secret}".encode()
    request.add_header("Authorization", "Basic " + base64.b64encode(credentials).decode())
    request.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        raise WCLError(
            f"OAuth refuse ({exc.code}) : verifie WCL_CLIENT_ID / WCL_CLIENT_SECRET"
        ) from exc
    except TRANSPORT_ERRORS as exc:
        raise WCLError("OAuth injoignable ou reponse illisible : %s" % exc) from exc
    return _require_token(payload)


def _require_token(payload) -> str:
    """Le jeton d'une reponse OAuth 200, ou WCLError : jamais de KeyError."""
    token = payload.get("access_token") if isinstance(payload, dict) else None
    if not token:
        raise WCLError("reponse OAuth sans access_token : le site a-t-il bien un "
                       "client API pour ces identifiants ?")
    return token


# ----------------------------------------------------------------------------
# Jeton utilisateur (rapports archives)
# ----------------------------------------------------------------------------

# Le jeton utilisateur et surtout son refresh_token sont des secrets : meme
# emplacement de confiance que le `.env`, meme exclusion du depot.
TOKEN_CACHE_NAME = ".wcl-token.json"

# Marge avant expiration : un jeton valide 30 s ne survivra pas a une ingestion
# de dix logs. Mieux vaut le rafraichir une requete trop tot que planter au
# milieu d'un passage.
TOKEN_EXPIRY_MARGIN = 120


def token_cache_path() -> pathlib.Path:
    return DOTENV_DIRS[0] / TOKEN_CACHE_NAME


def load_cached_token(now=None) -> str:
    """Rend un access_token encore valide, ou "" — jamais une exception.

    Un cache illisible, tronque ou d'une version anterieure ne doit pas bloquer
    l'ingestion : on le traite comme absent et on refait le flux complet.
    """
    now = time.time() if now is None else now
    try:
        data = json.loads(token_cache_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    if not isinstance(data, dict):
        return ""
    token = data.get("access_token") or ""
    expires_at = data.get("expires_at") or 0
    if not isinstance(expires_at, (int, float)):
        return ""
    # Un jeton obtenu avec moins de scopes que ceux demandes aujourd'hui est
    # inutilisable : il vaut mieux redemander une autorisation que rejouer en
    # boucle un jeton qui se fera refuser le contenu.
    if sorted(data.get("scopes") or []) != sorted(SCOPES):
        return ""
    # Un jeton se demande au site qui va le recevoir : celui d'un autre site
    # n'est pas reutilise.
    if (data.get("site") or DEFAULT_SITE) != ACTIVE_SITE:
        return ""
    if token and expires_at - TOKEN_EXPIRY_MARGIN > now:
        return token
    return ""


def load_refresh_token() -> str:
    try:
        data = json.loads(token_cache_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    if not isinstance(data, dict):
        return ""
    if sorted(data.get("scopes") or []) != sorted(SCOPES):
        return ""  # rafraichir ne rendrait qu'un jeton aux memes scopes insuffisants
    if (data.get("site") or DEFAULT_SITE) != ACTIVE_SITE:
        return ""
    return data.get("refresh_token") or ""


def save_cached_token(payload: dict, now=None) -> None:
    """Ecrit le cache en 0600. Un echec d'ecriture n'est pas fatal.

    Ne pas pouvoir cacher le jeton coute une re-autorisation au prochain
    passage ; ca ne justifie pas de faire echouer une ingestion qui, elle, a
    tout ce qu'il lui faut.
    """
    now = time.time() if now is None else now
    data = {
        "access_token": payload.get("access_token", ""),
        "refresh_token": payload.get("refresh_token", ""),
        "expires_at": now + float(payload.get("expires_in") or 0),
        # WCL ne renvoie pas les scopes accordes (`scope` est null) : on note
        # ceux qu'on a DEMANDES, ce qui suffit a detecter un cache perime par
        # un changement de cette liste.
        "scopes": list(SCOPES),
        "site": ACTIVE_SITE,
    }
    path = token_cache_path()
    try:
        # 0600 a la creation : write_text puis chmod laissait une fenetre ou le
        # jeton etait lisible avec l'umask par defaut.
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(data, indent=2))
        os.chmod(path, 0o600)  # fichier deja existant : le mode d'origine reste
    except OSError:
        pass


def _post_token(fields: dict) -> dict:
    data = urllib.parse.urlencode(fields).encode()
    request = urllib.request.Request(TOKEN_URL, data=data)
    request.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = " : " + exc.read().decode("utf-8", "replace")[:300]
        except Exception:  # noqa: BLE001 - le detail est un bonus, jamais un bloqueur
            pass
        raise WCLError("echange OAuth refuse (%s)%s" % (exc.code, detail)) from exc
    except urllib.error.URLError as exc:
        raise WCLError("echange OAuth injoignable : %s" % exc.reason) from exc
    except TRANSPORT_ERRORS as exc:
        raise WCLError("echange OAuth injoignable ou reponse illisible : %s" % exc) from exc


def redirect_uri(port: int) -> str:
    return "http://localhost:%d%s" % (port, REDIRECT_PATH)


def build_authorize_url(client_id: str, port: int, state: str) -> str:
    query = urllib.parse.urlencode({
        "client_id": client_id,
        "redirect_uri": redirect_uri(port),
        "response_type": "code",
        "state": state,
        "scope": " ".join(SCOPES),
    })
    return "%s?%s" % (AUTHORIZE_URL, query)


def extract_code(raw_path: str, expected_state: str) -> str:
    """Valide la redirection et rend le code d'autorisation.

    Le `state` n'est pas une formalite : sans lui, n'importe quelle page ouverte
    dans le navigateur pourrait appeler le port local et injecter son propre
    code d'autorisation.
    """
    parsed = urllib.parse.urlparse(raw_path)
    params = urllib.parse.parse_qs(parsed.query)
    error = (params.get("error") or [""])[0]
    if error:
        description = (params.get("error_description") or [""])[0]
        raise WCLError(("autorisation refusee : %s %s" % (error, description)).strip())
    if (params.get("state") or [""])[0] != expected_state:
        raise WCLError("state OAuth invalide : la redirection ne vient pas de cette session.")
    code = (params.get("code") or [""])[0]
    if not code:
        raise WCLError("aucun code d'autorisation dans la redirection.")
    return code


def _await_authorization(client_id: str, port: int) -> str:
    """Ouvre le navigateur et attend la redirection sur le port local."""
    state = secrets.token_urlsafe(24)
    url = build_authorize_url(client_id, port, state)
    captured = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 - impose par BaseHTTPRequestHandler
            try:
                captured["code"] = extract_code(self.path, state)
                body = "Autorisation accordee. Tu peux fermer cet onglet."
            except WCLError as exc:
                captured["error"] = exc
                body = "Echec : %s" % exc
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(body.encode("utf-8"))

        def log_message(self, *args):
            pass  # le serveur est un detail d'implementation, pas une sortie utile

    try:
        server = http.server.HTTPServer(("localhost", port), Handler)
    except OSError as exc:
        raise WCLError(
            "port %d indisponible (%s) : ferme ce qui l'occupe, ou choisis un autre "
            "port avec --auth-port — en pensant a l'enregistrer aussi comme redirect "
            "URL sur https://www.warcraftlogs.com/api/clients/." % (port, exc)
        ) from exc

    print("Autorisation WarcraftLogs necessaire (rapports archives).")
    print("Si le navigateur ne s'ouvre pas, va sur :")
    print("    %s" % url)
    try:
        webbrowser.open(url)
    except Exception:  # noqa: BLE001 - l'URL est affichee, l'ouverture est un confort
        pass

    with server:
        server.timeout = 300
        server.handle_request()

    if "error" in captured:
        raise captured["error"]
    if "code" not in captured:
        raise WCLError("aucune redirection recue en 5 minutes : autorisation abandonnee.")
    return captured["code"]


def get_user_token(client_id: str, client_secret: str, port: int = DEFAULT_REDIRECT_PORT) -> str:
    """Jeton utilisateur, du moins cher au plus cher : cache, refresh, navigateur."""
    cached = load_cached_token()
    if cached:
        return cached

    refresh = load_refresh_token()
    if refresh:
        try:
            payload = _post_token({
                "grant_type": "refresh_token",
                "refresh_token": refresh,
                "client_id": client_id,
                "client_secret": client_secret,
            })
            token = _require_token(payload)
            save_cached_token(payload)
            return token
        except WCLError:
            pass  # refresh perime ou revoque : on retombe sur le flux complet

    code = _await_authorization(client_id, port)
    payload = _post_token({
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri(port),
        "client_id": client_id,
        "client_secret": client_secret,
    })
    token = _require_token(payload)
    save_cached_token(payload)
    return token


def authenticate(client_id: str, client_secret: str, user_auth: bool = False,
                 port: int = DEFAULT_REDIRECT_PORT, site: str = DEFAULT_SITE) -> str:
    """Point d'entree unique : choisit le flux ET l'endpoint qui va avec.

    Les deux vont ensemble — un jeton utilisateur sur `/client` est refuse, et
    l'inverse aussi. Les lier ici evite d'avoir a y penser ailleurs.
    """
    global ACTIVE_API_URL, ACTIVE_REDIRECT_PORT
    use_site(site)
    ACTIVE_REDIRECT_PORT = port
    if user_auth:
        ACTIVE_API_URL = USER_API_URL
        return get_user_token(client_id, client_secret, port)
    ACTIVE_API_URL = API_URL
    return get_token(client_id, client_secret)


ARCHIVED_HINT = (
    "Ce rapport est archive (plus de 2 ans). Les archives ne sont servies que par "
    "l'endpoint /user, avec un compte abonne : relance la commande avec --user-auth "
    "(un navigateur s'ouvrira une fois pour autoriser l'acces).\n"
    "La redirect URL de ton client API doit valoir exactement %s — "
    "https://www.warcraftlogs.com/api/clients/"
)


def is_archived_error(errors) -> bool:
    """Reconnait l'erreur "rapport archive" parmi les erreurs GraphQL.

    Compare sur le texte parce que l'API ne donne pas de code machine pour ce
    cas. Le test reste large (un mot, insensible a la casse) : rater la
    detection ne coute qu'un message d'erreur moins clair, jamais un faux
    positif dommageable.
    """
    return "archived" in json.dumps(errors).lower()


# ----------------------------------------------------------------------------
# Cache disque des reponses
# ----------------------------------------------------------------------------
# Un rapport termine ne change plus : sa reponse se garde, et l'analyse se
# rejoue sans reseau ni points d'API. Desactive par defaut (bibliotheque,
# tests) : ce sont les commandes qui l'activent, via `connect()`.
CACHE_DIR = None          # pathlib.Path, ou None : pas de cache
# Rapports peut-etre encore en cours d'envoi (live logging) : rien de ce qui
# les concerne ne s'ecrit dans le cache, une relance doit relire l'API.
LIVE_WINDOW_MS = 30 * 60 * 1000
_live_reports = set()
_phase_warnings = set()   # causes d'echec de phaseTransitions deja dites
OFFLINE = False           # cache seul, aucune requete
REFRESH = False           # ignore le cache en lecture, le reecrit
DEFAULT_CACHE_NAME = ".wcl-cache"


def use_cache(directory, offline: bool = False, refresh: bool = False) -> None:
    """Configure le cache pour la session ; remet a zero les avertissements."""
    global CACHE_DIR, OFFLINE, REFRESH
    CACHE_DIR = pathlib.Path(directory) if directory else None
    OFFLINE, REFRESH = offline, refresh
    _phase_warnings.clear()
    _live_reports.clear()


def cache_key(query: str, variables: dict) -> str:
    """Cle d'une reponse : site, requete (espaces normalises) et variables."""
    raw = json.dumps({"site": ACTIVE_SITE, "query": " ".join(query.split()),
                      "variables": variables}, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()


def cache_path(query: str, variables: dict):
    if CACHE_DIR is None:
        return None
    return CACHE_DIR / ACTIVE_SITE / ("%s.json" % cache_key(query, variables))


def _read_cache(path):
    """La reponse en cache, ou None : une entree illisible vaut une absence."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _write_cache(path, data: dict) -> None:
    # Rapports prives (--user-auth) : meme protection que le jeton, 0700/0600.
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(data, handle)
    tmp.replace(path)   # jamais d'entree a moitie ecrite


# ----------------------------------------------------------------------------
# Limite de debit
# ----------------------------------------------------------------------------
# WCL facture des points par heure et repond 429 quand ils sont epuises ; un
# 5xx passager se retente aussi. Au-dela de MAX_ATTEMPTS, l'erreur remonte.
RETRY_STATUS = (429, 500, 502, 503, 504)
MAX_ATTEMPTS = 4
MAX_RETRY_DELAY = 120.0
_sleep = time.sleep       # remplace par les tests


def retry_delay(exc, attempt: int) -> float:
    """`Retry-After` s'il est lisible, sinon 5, 10, 20 s ; plafonne."""
    header = exc.headers.get("Retry-After") if exc.headers else None
    try:
        delay = float(header)
    except (TypeError, ValueError):
        delay = 5.0 * 2 ** (attempt - 1)
    return max(0.0, min(delay, MAX_RETRY_DELAY))


def _post(token: str, query: str, variables: dict) -> dict:
    payload = json.dumps({"query": query, "variables": variables}).encode()
    for attempt in range(1, MAX_ATTEMPTS + 1):
        request = urllib.request.Request(ACTIVE_API_URL, data=payload)
        request.add_header("Authorization", "Bearer " + token)
        request.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            if exc.code in RETRY_STATUS and attempt < MAX_ATTEMPTS:
                delay = retry_delay(exc, attempt)
                print("  API WarcraftLogs : HTTP %s, nouvel essai %d/%d dans %.0f s"
                      % (exc.code, attempt + 1, MAX_ATTEMPTS, delay), file=sys.stderr)
                _sleep(delay)
                continue
            if exc.code == 429:
                raise WCLError("API WarcraftLogs : HTTP 429, points d'API de l'heure "
                               "epuises : attends leur remise a zero, ou relance "
                               "plus tard (le cache garde ce qui est deja lu)") from exc
            raise WCLError("API WarcraftLogs : HTTP %s" % exc.code) from exc
        except urllib.error.URLError as exc:
            raise WCLError("API WarcraftLogs injoignable : %s" % exc.reason) from exc
        except TRANSPORT_ERRORS as exc:
            # TimeoutError a la lecture, connexion coupee, corps non JSON : ni
            # HTTPError ni URLError, et sans ca ils traversent tous les appelants.
            raise WCLError("API WarcraftLogs : %s" % exc) from exc
    raise AssertionError("inatteignable")


def graphql(token: str, query: str, variables: dict,
            cached: bool = True, store: bool = True) -> dict:
    """Execute une requete. `cached=False` : jamais lue depuis le cache en
    ligne (classement, qui bouge) ; hors ligne, le cache est la seule source.
    `store=False` : jamais ecrite (compteur de points)."""
    path = cache_path(query, variables)
    if path is not None and (OFFLINE or (cached and not REFRESH)):
        data = _read_cache(path)
        if data is not None:
            return data
    if OFFLINE:
        raise WCLError("hors ligne : reponse absente du cache (%s) — relance une "
                       "fois sans --offline pour la recuperer" % (path.name if path else "cache desactive"))

    body = _post(token, query, variables)
    if isinstance(body, dict) and "errors" in body:
        errors = body["errors"]
        # Le message brut de l'API ne dit pas quoi FAIRE : il mentionne
        # l'endpoint /user sans dire qu'il demande une autre authentification.
        if is_archived_error(errors) and ACTIVE_API_URL != USER_API_URL:
            raise WCLError(ARCHIVED_HINT % redirect_uri(ACTIVE_REDIRECT_PORT))
        raise WCLError(json.dumps(errors, indent=2))
    data = body.get("data") if isinstance(body, dict) else None
    if not isinstance(data, dict):
        raise WCLError("API WarcraftLogs : reponse sans donnees")
    if path is not None and store and variables.get("code") not in _live_reports:
        try:
            _write_cache(path, data)
        except OSError as exc:
            print("  cache non ecrit (%s) : %s" % (path, exc), file=sys.stderr)
    return data


RATE_LIMIT_QUERY = """
query {
  rateLimitData { limitPerHour pointsSpentThisHour pointsResetIn }
}
"""


def rate_limit_info(token: str):
    """{limitPerHour, pointsSpentThisHour, pointsResetIn}, ou None (hors ligne,
    API muette) : un diagnostic, jamais une raison d'echouer."""
    if OFFLINE:
        return None
    try:
        data = graphql(token, RATE_LIMIT_QUERY, {}, cached=False, store=False)
    except WCLError:
        return None
    info = data.get("rateLimitData") or {}
    if not isinstance(info, dict) or info.get("limitPerHour") is None:
        return None
    return info


def rate_limit_line(token: str):
    """« points API : X / Y cette heure » apres un passage, ou None."""
    info = rate_limit_info(token)
    if info is None:
        return None
    return ("points API : %s / %s cette heure (remise a zero dans %s s)"
            % (info.get("pointsSpentThisHour"), info.get("limitPerHour"),
               info.get("pointsResetIn")))


def default_cache_dir() -> pathlib.Path:
    return DOTENV_DIRS[0] / DEFAULT_CACHE_NAME


def connect(args) -> str:
    """Jeton de la session, cache configure. Hors ligne : aucun identifiant lu,
    le site reste celui de --site (il fait partie de la cle de cache)."""
    use_cache(getattr(args, "cache_dir", None) or default_cache_dir(),
              getattr(args, "offline", False), getattr(args, "refresh", False))
    if OFFLINE:
        use_site(args.site)
        return ""
    client_id, client_secret = load_credentials()
    return authenticate(client_id, client_secret, args.user_auth, args.auth_port, args.site)


def add_source_arguments(parser) -> None:
    """Options communes aux commandes : cache et choix des logs."""
    parser.add_argument("--offline", action="store_true",
                        help="aucune requete : tout vient du cache disque (.wcl-cache/). "
                             "Une reponse absente du cache fait echouer le log concerne.")
    parser.add_argument("--refresh", action="store_true",
                        help="ignore le cache en lecture et le reecrit (log encore en cours "
                             "lors du premier passage, par exemple)")
    parser.add_argument("--cache-dir",
                        help="dossier du cache (defaut : %s a la racine du depot)"
                             % DEFAULT_CACHE_NAME)
    parser.add_argument("--difficulty", type=int,
                        help="[--encounter] difficulte du classement (id WCL)")
    parser.add_argument("--size", type=int,
                        help="[--encounter] taille de raid du classement")
    parser.add_argument("--kills-only", action="store_true",
                        help="[--report CODE] seulement les kills, pas les wipes")
    parser.add_argument("--exclude", action="append", default=[], metavar="CODE:FIGHT",
                        help="[--encounter] combat a ne pas reprendre (deja analyse), repetable")
    parser.add_argument("--pick", choices=["top", "spread"], default="spread",
                        help="[--encounter] top : les --limit kills les plus rapides ; "
                             "spread (defaut) : --limit kills repartis sur tout le "
                             "classement, moins biaises par les kills records")


def _report(data: dict, code: str) -> dict:
    """Le rapport d'une reponse, ou WCLError : un code inconnu sur ce site rend
    `report: null` sans erreur GraphQL."""
    report = (data.get("reportData") or {}).get("report")
    if not report:
        raise WCLError("rapport %s introuvable sur %s (bon --site ?)"
                       % (clean_text(code), ACTIVE_SITE))
    return report


# ----------------------------------------------------------------------------
# Requetes communes
# ----------------------------------------------------------------------------

RANKINGS_QUERY = """
query($encounterId: Int!, $partition: Int, $difficulty: Int, $size: Int) {
  worldData {
    encounter(id: $encounterId) {
      name
      fightRankings(metric: speed, partition: $partition, difficulty: $difficulty, size: $size)
    }
  }
}
"""

FIGHT_QUERY = """
query($code: String!, $fight: Int!) {
  reportData {
    report(code: $code) {
      fights(fightIDs: [$fight]) {
        id
        startTime
        endTime
        encounterID
        name
        kill
        friendlyPlayers
      }
      endTime
      masterData {
        actors { id gameID name type subType }
        abilities { gameID name }
      }
    }
  }
}
"""

# `dataType` et `hostilityType` sont injectes en dur plutot que passes en
# variables : ce sont des enums GraphQL, pas des String, et les parametrer
# demanderait une query par combinaison.
EVENTS_QUERY = """
query($code: String!, $fight: Int!, $start: Float, $end: Float, $filter: String) {
  reportData {
    report(code: $code) {
      events(
        dataType: %(data_type)s
        hostilityType: %(hostility)s
        fightIDs: [$fight]
        startTime: $start
        endTime: $end
        filterExpression: $filter
        includeResources: %(resources)s
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

# Bornes de phase telles que WarcraftLogs les a segmentees. Requete separee de
# FIGHT_QUERY expres : la couverture de `phaseTransitions` hors retail n'est pas
# garantie, et une ingestion classic ne doit pas tomber parce qu'un champ
# facultatif manque. Ici l'echec se degrade en "phases non situees".
PHASES_QUERY = """
query($code: String!, $fight: Int!) {
  reportData {
    report(code: $code) {
      fights(fightIDs: [$fight]) {
        id
        phaseTransitions { id startTime }
      }
      phases {
        encounterID
        phases { id name isIntermission }
      }
    }
  }
}
"""


def token_scopes(token: str) -> list:
    """Lit les scopes ACCORDES dans le corps du JWT. Diagnostic uniquement.

    WCL ne renvoie pas les scopes dans la reponse OAuth (`scope` est null) : le
    seul endroit ou l'accorde est lisible, c'est la charge utile du jeton. On la
    decode sans verifier la signature — on ne fait confiance a rien ici, on
    AFFICHE, pour distinguer "scope refuse" de "droit refuse".
    """
    parts = token.split(".")
    if len(parts) < 2:
        return []
    payload = parts[1]
    payload += "=" * (-len(payload) % 4)  # base64url sans padding
    try:
        body = json.loads(base64.urlsafe_b64decode(payload.encode()))
    except Exception:  # noqa: BLE001 - un jeton illisible n'est pas une panne
        return []
    scopes = body.get("scopes") or body.get("scope") or []
    if isinstance(scopes, str):
        scopes = scopes.split()
    return list(scopes)


REPORT_FIGHTS_QUERY = """
query($code: String!) {
  reportData {
    report(code: $code) {
      title
      endTime
      fights { id name encounterID startTime endTime kill }
    }
  }
}
"""


def fetch_fights(token: str, code: str):
    """Rend (titre, [combats]) — de quoi choisir un fightID sans quitter le terminal.

    Le numero de combat ne se devine pas : il ne se lit ni dans le code du
    rapport, ni dans l'URL quand elle dit `fight=last`. Le demander a
    l'utilisateur sans lui donner le moyen de le trouver, c'est le renvoyer
    fouiller l'interface web pour une valeur que l'API sait donner.
    """
    # La liste des combats grossit tant que le raid est logue, pause comprise :
    # jamais relue depuis le cache en ligne (ecrite quand meme, pour --offline).
    data = graphql(token, REPORT_FIGHTS_QUERY, {"code": code}, cached=False)
    report = _report(data, code)
    return report.get("title") or "", report.get("fights") or []


CURRENT_USER_QUERY = """
query {
  userData {
    currentUser { id name }
  }
}
"""


def fetch_current_user(token: str) -> dict:
    """Rend le compte associe au jeton. Diagnostic, pas ingestion.

    Utile parce que deux causes tres differentes donnent la meme erreur sur les
    archives : un scope manquant (le jeton ne represente personne) et un
    abonnement non pris en compte (il represente bien le compte, mais le compte
    n'a pas le droit). Cette requete les separe.
    """
    data = graphql(token, CURRENT_USER_QUERY, {})
    return (data.get("userData") or {}).get("currentUser") or {}


def spread_pick(items: list, limit: int) -> list:
    """`limit` elements repartis regulierement sur `items`, premier et dernier compris."""
    if limit <= 0:
        return []
    if limit >= len(items):
        return list(items)
    if limit == 1:
        return [items[len(items) // 2]]   # le milieu, pas le kill record
    step = (len(items) - 1) / (limit - 1)
    return [items[round(index * step)] for index in range(limit)]


def discover_reports(token: str, encounter_id: int, limit: int, partition: int | None,
                     difficulty: int | None = None, size: int | None = None,
                     pick: str = "top", exclude=()):
    """Retourne (nom de la rencontre, [(code, fightID), ...]) depuis le classement.

    `exclude` : combats (code, fightID) deja analyses, retires avant le choix,
    pour qu'un second lot ne reprenne aucun log du premier.

    Le classement est celui de la vitesse : ses premiers rangs sont des kills
    records (skips, burst, phases ecourtees) qui raccourcissent les timers.
    `pick="spread"` prend les logs repartis sur toute la page du classement.
    """
    variables = {"encounterId": encounter_id, "partition": partition,
                 "difficulty": difficulty, "size": size}
    # Le classement bouge : jamais relu depuis le cache en ligne.
    data = graphql(token, RANKINGS_QUERY, variables, cached=False)
    encounter = (data.get("worldData") or {}).get("encounter")
    if not encounter:
        raise WCLError(f"rencontre {encounter_id} inconnue")
    rankings = encounter.get("fightRankings") or {}
    found, seen = [], set()
    for ranking in rankings.get("rankings") or []:
        report = (ranking or {}).get("report") or {}
        code, fight = report.get("code"), report.get("fightID")
        if code and fight and (code, int(fight)) not in seen and (code, int(fight)) not in exclude:
            seen.add((code, int(fight)))
            found.append((code, int(fight)))
    chosen = spread_pick(found, limit) if pick == "spread" else found[:limit]
    return encounter.get("name") or "", chosen


def fetch_fight(token: str, code: str, fight_id: int):
    """Retourne (fight, actors indexes par id du rapport, noms de sorts par gameID).

    Les noms de sorts ne servent qu'aux commentaires des fichiers generes : la
    data reste indexee par spellId, jamais par nom (un nom est localise)."""
    variables = {"code": code, "fight": fight_id}
    data = graphql(token, FIGHT_QUERY, variables, store=False)
    report = _report(data, code)
    _store_unless_live(code, report, FIGHT_QUERY, variables, data)
    fights = report.get("fights")
    if not fights:
        raise WCLError(f"combat {fight_id} absent du rapport {code}")
    master = report.get("masterData") or {}
    actors = {a["id"]: a for a in (master.get("actors") or [])}
    abilities = {a["gameID"]: a.get("name") for a in (master.get("abilities") or [])}
    return fights[0], actors, abilities


def fetch_events(token: str, code: str, fight_id: int, start: float, end: float,
                 data_type: str, hostility: str = "Enemies",
                 filter_expression: str | None = None, include_resources: bool = False):
    """Pagine `events` jusqu'au bout — un pull long depasse la limite d'une page.

    Les DEUX bornes sont obligatoires : `fightIDs` seul ne suffit pas a delimiter
    la fenetre, et une requete sans `endTime` rend zero evenement — sans erreur,
    ce qui la rend indiscernable d'un combat vide.

    `filter_expression` est evalue par WCL, donc il economise le transfert et
    pas seulement le traitement : sur les degats d'un raid entier, la difference
    entre tout rapatrier et ne demander que la cible utile se compte en dizaines
    de pages.
    """
    # `includeResources` : sans lui, les events ne portent pas `hitPoints` /
    # `maxHitPoints`, et la courbe de vie du boss reste vide.
    query = EVENTS_QUERY % {"data_type": data_type, "hostility": hostility,
                            "resources": "true" if include_resources else "false"}
    events, cursor, pages = [], start, 0
    while cursor is not None:
        pages += 1
        if pages > MAX_PAGES:
            raise WCLError("%s:%s : plus de %d pages d'evenements, pagination arretee"
                           % (clean_text(code), fight_id, MAX_PAGES))
        variables = {"code": code, "fight": fight_id, "start": cursor, "end": end,
                     "filter": filter_expression}
        data = graphql(token, query, variables)
        block = _report(data, code).get("events") or {}
        events.extend(block.get("data") or [])
        previous, cursor = cursor, block.get("nextPageTimestamp")
        if cursor is not None and cursor <= previous:
            # Un curseur qui n'avance pas bouclerait sans fin.
            raise WCLError("%s:%s : pagination bloquee (nextPageTimestamp %s apres %s)"
                           % (clean_text(code), fight_id, cursor, previous))
    return events


# 10 000 evenements par page : 500 pages, c'est 5 millions d'evenements pour un
# seul combat, bien au-dela d'un vrai pull. Au-dela, c'est une boucle.
MAX_PAGES = 500


def _store_unless_live(code: str, report: dict, query: str, variables: dict, data: dict) -> None:
    """Ecrit une reponse lue avec store=False, sauf rapport peut-etre en cours.

    `endTime` du rapport : la fin du dernier envoi, en ms epoch. Recent, le
    rapport peut encore grossir (live logging) : ni lui ni ses combats ni ses
    evenements ne se gardent. Illisible : meme prudence, dite une fois."""
    if OFFLINE or CACHE_DIR is None:
        return
    end = report.get("endTime")
    if not isinstance(end, (int, float)) or isinstance(end, bool):
        _live_reports.add(code)
        cause = "endTime illisible"
        if cause not in _phase_warnings:
            _phase_warnings.add(cause)
            print("  ! %s : endTime du rapport illisible, rapport traite comme en cours "
                  "(pas de cache)" % clean_text(code), file=sys.stderr)
    elif time.time() * 1000 - end < LIVE_WINDOW_MS:
        _live_reports.add(code)
    path = cache_path(query, variables)
    if code in _live_reports or (path.exists() and not REFRESH):
        return
    try:
        _write_cache(path, data)
    except OSError as exc:
        print("  cache non ecrit (%s) : %s" % (path, exc), file=sys.stderr)


def matches_npc(actor, npc_id) -> bool:
    """L'acteur est-il le PNJ vise ? Sans npcId, tout acteur convient.

    `actor` est une entree de masterData, ou None si l'id est inconnu."""
    return npc_id is None or (actor or {}).get("gameID") == npc_id


def iter_fights(token: str, reports, fetch):
    """Pour chaque CODE:FIGHT lisible : (code, fight_id, fight, actors, abilities,
    payload), ou `payload = fetch(code, fight_id, start, end)` (les evenements).

    Un log en echec est signale puis saute : un rapport supprime ou archive ne
    doit pas faire tomber le passage entier."""
    for code, fight_id in reports:
        try:
            fight, actors, abilities = fetch_fight(token, code, fight_id)
            payload = fetch(code, fight_id, float(fight["startTime"]), float(fight["endTime"]))
        except (WCLError, urllib.error.URLError) as exc:
            print(f"  ! {clean_text(code)}:{fight_id} ignore ({clean_text(exc)})", file=sys.stderr)
            continue
        yield code, fight_id, fight, actors, abilities, payload


def fetch_phase_transitions(token: str, code: str, fight_id: int):
    """Retourne ([(id de phase, startTime ms), ...], {id: nom}).

    Ne leve jamais : `phaseTransitions` est renseigne par WarcraftLogs sur les
    rencontres qu'il sait decouper, ce qui n'est pas le cas partout hors retail.
    Une absence n'est pas une erreur, c'est juste une source en moins — la
    detection par la data du boss (seuils de vie, casts) prend alors le relais.
    """
    try:
        data = graphql(token, PHASES_QUERY, {"code": code, "fight": fight_id})
    except (WCLError, urllib.error.URLError) as exc:
        # Une fois par cause : sur un site qui ne sert pas ce champ, chaque log
        # echoue pareil ; une cause propre a un log (cache absent) se dit par log.
        cause = clean_text((str(exc).splitlines() or [repr(exc)])[0])
        if cause not in _phase_warnings:
            _phase_warnings.add(cause)
            print("  ! %s:%s : phaseTransitions indisponible (%s) : bornes de phase "
                  "depuis la data du boss seulement" % (clean_text(code), fight_id, cause),
                  file=sys.stderr)
        return [], {}
    report = (data.get("reportData") or {}).get("report") or {}
    fights = report.get("fights") or []
    if not fights:
        return [], {}
    transitions = [
        (int(t["id"]), float(t["startTime"]))
        for t in (fights[0].get("phaseTransitions") or [])
    ]
    transitions.sort(key=lambda item: item[1])

    names = {}
    for entry in (report.get("phases") or []):
        for phase in (entry.get("phases") or []):
            names.setdefault(int(phase["id"]), phase.get("name"))
    return transitions, names


def parse_report_arg(item: str):
    """`CODE:FIGHT` -> (code, fight) ; `CODE` seul -> (code, None), soit tous les
    combats de boss du rapport. Leve WCLError sur un format invalide."""
    code, sep, fight = item.partition(":")
    if not code or (sep and not fight.isdigit()):
        raise WCLError(f"format attendu CODE:FIGHT ou CODE, recu {item!r}")
    return code, int(fight) if fight else None


def boss_fights(token: str, code: str, encounter_id=None, kills_only: bool = False):
    """([(code, fightID)], {noms}) des combats de boss du rapport, filtres par
    rencontre et par issue. Un encounterID a 0 est du trash."""
    _, fights = fetch_fights(token, code)
    kept = [fight for fight in fights
            if fight.get("encounterID")
            and (encounter_id is None or fight.get("encounterID") == encounter_id)
            and (not kills_only or fight.get("kill"))]
    if not kept:
        raise WCLError("rapport %s : aucun combat de boss%s%s (voir wcl_ingest.py "
                       "--list-fights %s)"
                       % (clean_text(code),
                          " de la rencontre %s" % encounter_id if encounter_id else "",
                          " tue" if kills_only else "", clean_text(code)))
    return ([(code, int(fight["id"])) for fight in kept],
            {clean_text(fight.get("name") or "") for fight in kept})


def resolve_reports(token: str, args, need_encounter: bool = False):
    """(nom de rencontre, [(code, fightID)]) depuis --report ou --encounter.

    `--report CODE` sans numero prend tous les combats de boss du rapport ;
    avec --encounter, seulement ceux de cette rencontre. `need_encounter` : un
    outil qui ne traite qu'un boss (wcl_ingest) exige alors --encounter, sinon
    il melangerait les boss du raid."""
    items = [parse_report_arg(item) for item in args.report]
    if need_encounter and not args.encounter:
        for code, fight in items:
            if fight is None:
                raise WCLError("--report %s sans numero de combat : precise --encounter <id> "
                               "pour choisir le boss du rapport (voir --list-fights %s)"
                               % (clean_text(code), clean_text(code)))
    reports, names, failed = [], set(), 0
    for code, fight in items:
        if fight is not None:
            reports.append((code, fight))
            continue
        try:
            found, found_names = boss_fights(token, code, args.encounter,
                                             getattr(args, "kills_only", False))
        except (WCLError, urllib.error.URLError) as exc:
            # Comme un CODE:FIGHT en echec : signale, saute, le reste continue.
            print("  ! %s ignore (%s)" % (clean_text(code), clean_text(exc)), file=sys.stderr)
            failed += 1
            continue
        reports.extend(found)
        names |= found_names
    # Un meme combat passe deux fois (raid entier + combat precis) compterait
    # double dans chaque mediane.
    reports = list(dict.fromkeys(reports))
    if reports:
        return (names.pop() if len(names) == 1 else ""), reports
    if failed:
        raise WCLError("aucun combat retenu dans les rapports donnes (causes ci-dessus)")
    if args.encounter:
        return discover_reports(token, args.encounter, args.limit, args.partition,
                                args.difficulty, args.size, args.pick,
                                {parse_report_arg(item) for item in getattr(args, "exclude", None) or []})
    return "", []
