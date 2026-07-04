# j'ai ecrits ces test en majeurs partie avec de l'ia
# mais je les ai verifie et tester et corriger tout incoherence qu'il pouvait y avoir

from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor

from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.test import TransactionTestCase

from .models import Inscrit

VALID_PAYLOAD = { "name": "Amadou Abdoul-Gafar",
    "email": "amadou@gmail.com",
    "phone_whatsapp": "+221771234567",
    "city": "Dakar",
}

class RegistrationTests(APITestCase):
    def setUp(self):
        self.url = "/api/registrations/"

    @patch("inscription.views.send_webhook_async")
    def test_doublon(self, mock_webhook):
        # première inscription
        self.client.post(self.url, VALID_PAYLOAD, format="json")

        # même email, téléphone différent -> doit être détecté comme doublon
        payload2 = {**VALID_PAYLOAD, "phone_whatsapp": "+221781112233"}
        response = self.client.post(self.url, payload2, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data.get("already_registered"))
        self.assertEqual(Inscrit.objects.count(), 1)  # une seule inscription en base

    @patch("inscription.views.send_webhook_async")
    def test_telephone_invalide(self, mock_webhook):
        payload = {**VALID_PAYLOAD, "phone_whatsapp": "0771234567"}  # pas de +221
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("phone_whatsapp", response.data)
        self.assertEqual(Inscrit.objects.count(), 0)


class RegistrationLoadTest(TransactionTestCase):
    def setUp(self):
        self.url = "/api/registrations/"

    @patch("inscription.views.send_webhook_async")
    def test_pic_de_requetes(self, mock_webhook):
        # 20 requêtes simultanées, mêmes infos -> une seule doit passer
        def envoyer():
            return APIClient().post(self.url, VALID_PAYLOAD, format="json")

        with ThreadPoolExecutor(max_workers=20) as executor:
            results = list(executor.map(lambda _: envoyer(), range(20)))

        statuses = [r.status_code for r in results]
        self.assertEqual(statuses.count(status.HTTP_201_CREATED), 1)
        self.assertEqual(statuses.count(status.HTTP_200_OK), 19)
        self.assertEqual(Inscrit.objects.count(), 1)