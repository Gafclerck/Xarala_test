import threading
import time
import logging
import requests

logger = logging.getLogger(__name__)

# je devait les mettre dans les varaibles d'evironnement mais je les ai mi ici pour aller vite
WEBHOOK_URL = "http://localhost/reponse_hook"
MAX_RETRIES = 3
TIMEOUT = 3


def send(payload):
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            r = requests.post(WEBHOOK_URL, json=payload, timeout=TIMEOUT)
            r.raise_for_status()
            return
        except requests.RequestException as e:
            logger.warning("Webhook échec (tentative %s/%s): %s", attempt, MAX_RETRIES, e)
            if attempt < MAX_RETRIES:
                time.sleep(2 ** (attempt - 1))
    logger.error("Webhook définitivement échoué après %s tentatives", MAX_RETRIES)

def send_webhook_async(inscrit):
    payload = {
        "event": "registration.created",
        "id": inscrit.id,
        "name": inscrit.name,
        "email": inscrit.email,
        "phone_whatsapp": inscrit.phone_whatsapp,
        "city": inscrit.city,
    }
    threading.Thread(target=send, args=(payload,), daemon=True).start()