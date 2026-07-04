from rest_framework import serializers
from .models import Inscrit, phone_validator

class InscritSerializer(serializers.ModelSerializer):
    email = serializers.EmailField()
    phone_whatsapp = serializers.CharField(validators=[phone_validator])
    website = serializers.CharField(required=False, allow_blank=True, write_only=True)

    class Meta:
        model = Inscrit
        fields = ['id', 'name', 'email', 'phone_whatsapp', 'city', 'website', 'created_at']

    def validate_name(self, value):
        if not value.strip():
            raise serializers.ValidationError("Le nom est requis.")
        return value.strip()

    def validate_website(self, value):
        if value:
            raise serializers.ValidationError("Requête rejetée.")
        return value