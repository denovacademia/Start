from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers

from .models import Card, Category, Dish, Order, Order_Item


User = get_user_model()

class API_Serializer(serializers.Serializer):
    name = serializers.CharField()
    phone_number = serializers.CharField()
    email = serializers.CharField()

    def validate_name(self, value):
        if len(value) < 3:
            raise serializers.ValidationError("name must be at least 3 characters long.")
        return value


class Card_Serializer(serializers.ModelSerializer):
    card_number = serializers.CharField(source="sixteen_room_number")
    balans = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=0,
    )

    class Meta:
        model = Card
        fields = ["id", "card_number", "balans"]

    def validate_card_number(self, value):
        if len(value) != 16 or not value.isascii() or not value.isdigit():
            raise serializers.ValidationError(
                "Card number must contain exactly 16 digits."
            )
        if Card.objects.filter(sixteen_room_number=value).exists():
            raise serializers.ValidationError("This card number already exists.")
        return value

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["card_number"] = f"XXXX XXXX XXXX {instance.sixteen_room_number[-4:]}"
        return data


class Category_Serializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id","type_name"]


class Dish_Serializer(serializers.ModelSerializer):
    class Meta:
        model = Dish        
        fields = ["id", "name", "category", "price", "is_available", "description"]


class Order_Item_Read_Serializer(serializers.ModelSerializer):
    dish = Dish_Serializer(read_only=True)

    class Meta:
        model = Order_Item
        fields = ["id","dish", "quantity", "price"]


class Order_Detail_Serializer(serializers.ModelSerializer):
    items = Order_Item_Read_Serializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ["id", "user", "status", "is_paid", "total_price", "time", "items"]


class Order_Serializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ["user", "status", "is_paid", "total_price", "time"]


class Register_Serializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ("username", "email", "password")

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data["username"],
            email=validated_data.get("email", ""),
            password=validated_data["password"],
        )


    def validate_email(self, value):
        check = User.objects.filter(email=value).first()
        if check:
            raise serializers.ValidationError(
                detail='Email is arleady in use'
            )
        return value


class Register_Response_Serializer(serializers.Serializer):
    id = serializers.IntegerField()
    username = serializers.CharField()


class Order_Item_Create_Serializer(serializers.Serializer):
    dish = serializers.PrimaryKeyRelatedField(
        queryset=Dish.objects.filter(is_available=True,)
    )
    quantity = serializers.IntegerField(
        min_value=1,
        error_messages={'min_value': 'The order must contain at least 1 item.'},
    )


class Order_Create_Serializer(serializers.Serializer):
    items = Order_Item_Create_Serializer(many=True)
    total_price = serializers.IntegerField(read_only=True)

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError('An order must contain at least one item.')
        return items

    @transaction.atomic
    def create(self, validated_data):
        items_data = validated_data['items']
        user = self.context['request'].user

        order = Order.objects.create(user=user, total_price=0)
        total = 0
        
        for item_data in items_data:
            dish = item_data['dish']
            quantity = item_data['quantity']
            Order_Item.objects.create(
                order=order,
                dish=dish,
                quantity=quantity,
                price=dish.price,
            )
            total += dish.price * quantity  
        order.total_price = total
        order.save(update_fields=['total_price'])
        return order  


class Card_Topup_Serializer(serializers.Serializer):
    amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )