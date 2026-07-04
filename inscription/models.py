# la logique de blocage des bots par un champs caheé a ete une suggestion ia que j'ai trouvé interressante
from django.db import models
from django.core.validators import RegexValidator

phone_validator = RegexValidator(
    regex=r'^\+[1-9]\d{7,14}$',
    message="Le numéro doit être au format internationnal"
)

class Inscrit(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    phone_whatsapp = models.CharField(max_length=20, unique=True, validators=[phone_validator])
    city = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)