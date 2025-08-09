from datetime import datetime, timedelta, timezone
from cachetools import TTLCache
import requests
import pytz
import base64
from app.common.config import get_settings


nom_du_service = "getEstimatedWaitTime"

settings = get_settings()

cached_tokens = TTLCache(maxsize=10, ttl=settings.expiration_duration)

# Fonction qui permet de remonter les logs
def logger(id_correlation: str, service: str, etape: str, statut: str, message: str, parcours: str):
    timezone = pytz.timezone("Europe/Paris")  # Définir le timezone à Paris
    current_date = datetime.now(timezone)  # Récupérer la date courante
    # Le format code %f retourne les millisecondes en 6 digits d'où le substr pour récupérer que 3
    parsed_date = current_date.strftime("%d/%m/%Y %H:%M:%S:%f")[:-3]
    print(f"{id_correlation};{parsed_date};{service};{etape};{statut};{message};{parcours}")


def retrieve_or_generate_purecloud_token(x_code_parcours: str, id_correlation: str):
    token = cached_tokens.get("token_purecloud")
    logger(id_correlation, nom_du_service, "DEBUT", "OK", f"Le token est : {token}", x_code_parcours)
    if token and 'expires_at' in token:
        if datetime.now(timezone.utc) < token['expires_at']:
            logger(id_correlation, nom_du_service, "DEBUT", "OK", "Jeton déjà présent dans notre cache", x_code_parcours)
            return token['access_token']
    else:
        logger(id_correlation, nom_du_service, "DEBUT", "OK", "Jeton non présent dans notre cache ou expiré",
               x_code_parcours)

        # Le jeton n'est pas dans le cache ou est expiré, donc générez un nouveau jeton
        new_token = generate_oauth_token(x_code_parcours, id_correlation)
        # Stocker le nouveau jeton dans le cache avec une clé appropriée
        cached_tokens['token_purecloud'] = new_token

        logger(id_correlation, nom_du_service, "TRAITEMENT", "OK", "Jeton rajouté dans notre cache", x_code_parcours)
        return new_token['access_token']


def generate_oauth_token(x_code_parcours: str, id_correlation: str) -> dict:
    oauth_request_headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Authorization": f"Basic {base64.b64encode(f'{settings.client_id}:{settings.client_secret}'.encode('utf-8')).decode('utf-8')}"
    }

    payload = {
        "grant_type": "client_credentials"
    }

    try:
        logger(id_correlation, nom_du_service, "DEBUT", "OK", "Appel à l'API pour générer le jeton", x_code_parcours)
        purecloud_response = requests.post(settings.url_generation_token_waittime, headers=oauth_request_headers,
                                           data=payload)
    except Exception as e:
        logger(id_correlation, nom_du_service, "FIN", "KO", f"Erreur lors de la génération du jeton OAuth2 : {str(e)}",x_code_parcours)
        raise RuntimeError("Jeton PURECLOUD non récupéré lors de l'appel")

    if purecloud_response.status_code == 200:
        logger(id_correlation, nom_du_service, "TRAITEMENT", "OK", "Fin de génération du jeton par l'API PURECLOUD",x_code_parcours)
        expiration_time = datetime.now(timezone.utc) + timedelta(seconds=settings.expiration_duration)
        cached_tokens['token_purecloud'] = {
            'access_token': purecloud_response.json()["access_token"],
            'expires_at': expiration_time
        }
        return cached_tokens['token_purecloud']
    else:
        logger(id_correlation, nom_du_service, "FIN", "KO",f"La demande a échoué avec le statut code : {str(purecloud_response.status_code)}", x_code_parcours)
        raise RuntimeError("Jeton non récupéré")
    