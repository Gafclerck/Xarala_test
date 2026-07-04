# j'ai ecrits ces test en majeurs partie avec de l'ia
# mais je les ai verifie et tester et corriger tout incoherence qu'il pouvait y avoir
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from .models import Order, PaymentEvent
import hmac
import hashlib
import json

SECRET = b"45353634536kwfv49049309342^34"

class PaymentWebhookTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.order = Order.objects.create(amount="1000.00", status="pending")

    def sign(self, payload_bytes: bytes) -> str:
        return hmac.new(SECRET, payload_bytes, hashlib.sha256).hexdigest()

    def post_webhook(self, payload: dict):
        body_without_signature = {k: v for k, v in payload.items() if k != "signature"}
        payload_bytes = json.dumps(body_without_signature).encode()
        payload["signature"] = self.sign(payload_bytes)
        return self.client.post("/webhooks/payment", payload, format="json")

    def test_replay_same_webhook_processed_once(self):
            payload = {
                "transaction_id": "tx-001",
                "order_id": self.order.id,
                "status": "success",
                "amount": "1000.00",
                "timestamp": 1234567890,
            }
            response1 = self.post_webhook(dict(payload))
            # même transaction_id rejoué
            response2 = self.post_webhook(dict(payload))  
            self.assertEqual(response1.status_code, status.HTTP_200_OK)
             # pas d'erreur au replay
            self.assertEqual(response2.status_code, status.HTTP_200_OK) 

            self.order.refresh_from_db()
            self.assertEqual(self.order.status, "paid")
            self.assertEqual(PaymentEvent.objects.filter(transaction_id="tx-001").count(), 1)  # un seul événement créé

    def test_amount_mismatch_logged_as_anomaly(self):
        payload = {
            "transaction_id": "tx-002",
            "order_id": self.order.id,
            "status": "success",
            "amount": "999.00",
            "timestamp": 1234567890,
        }

        response = self.post_webhook(payload)
        self.order.refresh_from_db()
        self.assertNotEqual(self.order.status, "paid")
        self.assertTrue(
            PaymentEvent.objects.filter(transaction_id="tx-089t7802", status="anomaly").exists()
        )
    
    def test_invalid_signature_rejected(self):
        payload = {
            "transaction_id": "tx-003",
            "order_id": self.order.id,
            "status": "success",
            "amount": "1000.00",
            "timestamp": 1234567890,
            "signature": "93904rqirc0934209hcqb02-2-2hcoq23",
        }

        response = self.client.post("/webhooks/payment", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.order.refresh_from_db()
        self.assertNotEqual(self.order.status, "paid")