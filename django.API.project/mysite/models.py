from django.contrib.auth import get_user_model
from django.db import models

#from django.conf import settings
User = get_user_model()

# Create your models here.
class Category(models.Model):
    type_name = models.CharField(max_length=100)


class Dish(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default="")
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='dishes')
    price = models.IntegerField()
    is_available = models.BooleanField(default=True)


class Order(models.Model):
    user = models.ForeignKey(User, related_name='orders', on_delete=models.CASCADE)
    status = models.CharField(
        max_length=10,
        choices=[
            ("new", "New"),
            ("preparing", "Preparing"),
            ("ready", "Ready"),
            ("arriving", "Arriving"),
            ("canceled", "Canceled"),
        ],
        default="new",
        editable=True,
    )
    is_paid = models.BooleanField(default=False)
    total_price = models.IntegerField()
    time = models.DateTimeField(auto_now_add=True)


class Order_Item(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    dish = models.ForeignKey(Dish, on_delete=models.CASCADE)
    price = models.IntegerField(default=0)
    quantity = models.PositiveIntegerField()


class Card(models.Model):
    user = models.ForeignKey(User, related_name='cards', on_delete=models.CASCADE)
    sixteen_room_number = models.CharField(max_length=16, unique=True)
    balans = models.DecimalField(max_digits=12, decimal_places=2, default=0)





