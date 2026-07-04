from django.db import IntegrityError, transaction
from django.db.models import Q
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework import status

from .serializers import InscritSerializer
from .models import Inscrit
from .webhooks import send_webhook_async

class RegisterThrottle(AnonRateThrottle):
    scope = 'register'

@api_view(['POST'])
@throttle_classes([RegisterThrottle]) # je connaissais pas le throttle pour le blocage d'ip ca ete une suggestion ia
def register(request):
    serializer = InscritSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    data.pop('website', None)

    existing = Inscrit.objects.filter(Q(email__iexact=data['email']) | 
                                      Q(phone_whatsapp=data['phone_whatsapp'])).first()
    res = Response({"detail": "Vous êtes déjà inscrit", "already_registered": True},status=status.HTTP_200_OK)
    if existing: return res
    try:
        with transaction.atomic():
            inscrit = Inscrit.objects.create(**data)
    except IntegrityError:
        return res
    send_webhook_async(inscrit)
    return Response(InscritSerializer(inscrit).data, status=status.HTTP_201_CREATED)