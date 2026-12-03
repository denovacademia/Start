from django.contrib import admin

from .models import Card, Category, Dish, Order

# Register your models here.
admin.site.register(Order)
admin.site.register(Dish)
admin.site.register(Category)
admin.site.register(Card)