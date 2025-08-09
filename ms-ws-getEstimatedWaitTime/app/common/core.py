import uuid
import requests
from typing import Optional
from app.common.config import get_settings
from app.common.utils import logger, retrieve_or_generate_purecloud_token,generate_oauth_token
from urllib.parse import quote
from fastapi import HTTPException

settings = get_settings()
nom_du_service = "getEstimatedWaitTime"


def get_estimated_wait_time_logic(queueid: str, x_correlation_id: Optional[str], x_code_parcours: Optional[str]):
    id_correlation = x_correlation_id if x_correlation_id else str(uuid.uuid4())
    x_code_parcours = x_code_parcours if x_code_parcours else ""

    try:
        token = retrieve_or_generate_purecloud_token(x_code_parcours, id_correlation)
        mapping_request_headers = {
            "Authorization": "Bearer " + str(token),
            "Content-Type": "application/json"
        }
        base_url = f"{settings.url_api_waittime}/routing/queues/{quote(queueid)}/estimatedwaittime"
        print("celui" , base_url)
        response = requests.get(base_url, headers=mapping_request_headers)
        logger(id_correlation, nom_du_service, "FIN", "KO", f"la réponse 1:{response.text}", x_code_parcours)

        if response.status_code == 400:
                    error_data = response.json()
                    raise ValueError(error_data.get("message", "Invalid queue ID"))

        estimated_wait_time = response.json()
        
        logger(id_correlation, nom_du_service, "FIN", "OK", f"obtention de temps d'attente avec succès , le temps : {estimated_wait_time}", x_code_parcours)
        print(token)
        print(estimated_wait_time)
        return estimated_wait_time

    except Exception as e:
        logger(id_correlation, nom_du_service, "FIN", "KO", "2-Erreur lors de l'appel du service : " + str(e), x_code_parcours)
        print("Erreur lors de l'appel du service : ", e)
        raise HTTPException(status_code=500, detail="Internal error: " + str(e))
