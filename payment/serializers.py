from rest_framework import serializers

class PaymentRequest(serializers.Serializer):
    transaction_id = serializers.CharField(max_length=100)    
    order_id = serializers.CharField()
    status = serializers.ChoiceField(choices=["success", "failed"])
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    signature = serializers.CharField()
    timestamp = serializers.IntegerField()