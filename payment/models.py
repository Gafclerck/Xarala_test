from django.db import models

class Order(models.Model):
    STATUS_CHOICES = [("pending", "pending"), ("paid", "paid")]
    amount = models.DecimalField(max_digits=12, decimal_places=4)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

class PaymentEvent(models.Model):
    transaction_id = models.CharField(max_length=100, unique=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    status = models.CharField(max_length=20)
    amount = models.DecimalField(max_digits=12, decimal_places=4)
    raw_payload = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)