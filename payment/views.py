from rest_framework.decorators import api_view
from django.db import transaction, IntegrityError
from .serializers import PaymentRequest
from .models import Order, PaymentEvent
from rest_framework import status
from rest_framework.response import Response
import hmac
import hashlib

#je l'ai mis icic pour aller vite sion je devait le deplacer dans les variables d'environnement  
SECRET = b"8YfWMuhM8SDupXKwytG6COONZKFv++060r6OghPmXz/WnMVIhSvTvq3UMY/4S+SfL88dzrT6CxnqLqwEd92hQg"

import json


def verify_signature(data: dict, received_signature: str) -> bool:
    payload_without_signature = {k: v for k, v in data.items() if k != "signature"}
    payload_bytes = json.dumps(payload_without_signature, sort_keys=True).encode()
    expected_signature = hmac.new(SECRET, payload_bytes, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected_signature, received_signature)

@api_view(["POST"])
def payment_webhook(request):
    serializer = PaymentRequest(data=request.data)
    serializer.is_valid(raise_exception=True)
    validated = serializer.validated_data

    if not verify_signature(request.data, request.data.get("signature", "")):
        return Response({"error": "signature invalide"}, status=status.HTTP_400_BAD_REQUEST)
    try:
        order = Order.objects.get(id=validated["order_id"])
        if order.amount != validated["amount"]:
            PaymentEvent.objects.create(
                transaction_id=validated["transaction_id"],
                order=order,
                status="anomaly",
                amount=validated["amount"],
                raw_payload=request.data,
            )
            return Response({"status": "anomaly documenté"}, status=status.HTTP_200_OK)

        PaymentEvent.objects.create(
            transaction_id=validated["transaction_id"],
            order=order,
            status=validated["status"],
            amount=validated["amount"],
            raw_payload=request.data,
        )
        if validated["status"] == "success":
            order.status = "paid"
            order.save()
            print(f"[DELIVERY] Access granted for order {order.id}")
    except Order.DoesNotExist:
        return Response({"error": "commande no trouvé"}, status=status.HTTP_400_BAD_REQUEST)
    except IntegrityError:
        return Response({"status": "already processed"}, status=status.HTTP_200_OK)
    return Response({"status": "ok"}, status=status.HTTP_200_OK)