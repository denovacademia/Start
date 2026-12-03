from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.generics import (
    CreateAPIView,
    DestroyAPIView,
    ListAPIView,
    ListCreateAPIView,
    RetrieveAPIView,
    RetrieveDestroyAPIView,
    RetrieveUpdateAPIView,
    RetrieveUpdateDestroyAPIView,
    UpdateAPIView,

)
from rest_framework.generics import GenericAPIView, mixins
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Card, Category, Dish, Order
from .permissions import IsOwner, IsRestaurantOwner
from .serializer import (
    API_Serializer,
    Card_Serializer,
    Card_Topup_Serializer,
    Category_Serializer,
    Dish_Serializer,
    Order_Create_Serializer,
    Order_Detail_Serializer,
    Order_Item,
    Order_Item_Create_Serializer,
    Order_Serializer,
    Register_Response_Serializer,
    Register_Serializer
)

# Create your views here.


class Dish_Pagination(PageNumberPagination):
    page_size = 5
    max_page_size = 50


class Order_Pagination(PageNumberPagination):
    page_size = 5
    max_page_size = 50


class Card_Pagination(PageNumberPagination):
    page_size = 5
    max_page_size = 50


class Category_Pagination(PageNumberPagination):
    page_size = 5
    max_page_size = 50


class Register_APIView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=Register_Serializer,
        responses={201: Register_Response_Serializer},
    )
    def post(self, request):
        serializer = Register_Serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {"id": user.id, "username": user.username},
            status=status.HTTP_201_CREATED,
        )


class Category_ListAPIView(ListCreateAPIView):
    queryset = Category.objects.all()
    serializer_class = Category_Serializer
    pagination_class = Category_Pagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["type_name"]
    ordering_fields = ["page"]

    def get_queryset(self):
        category = super().get_queryset()

        type_name = self.request.query_params.get("type_name")
        if type_name:
            category = Category.objects.filter(type_name=type_name)

        return category

    def get(self, request, *args, **kwargs):
        return super().list(self, request, *args, **kwargs)
    
    def post(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)


class Card_ListAPIView(ListCreateAPIView):
    queryset = Card.objects.all()
    serializer_class = Card_Serializer
    pagination_class = Card_Pagination
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Card.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class Dish_ListAPIView(ListAPIView):
    queryset = Dish.objects.filter(is_available=True)
    serializer_class = Dish_Serializer
    pagination_class = Dish_Pagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name", "description"]
    ordering_fields = ["name", "price"]
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]


    def get_queryset(self):
        dishes = super().get_queryset()

        category = self.request.query_params.get("category")
        min_price = self.request.query_params.get("min_price")
        max_price = self.request.query_params.get("max_price")

        if category:
            dishes = dishes.filter(category_id=category)
        if min_price:
            dishes = dishes.filter(price__gte=min_price)
        if max_price:
            dishes = dishes.filter(price__lte=max_price)

        return dishes


class Dish_DetailAPIView(RetrieveAPIView):
    queryset = Dish.objects.filter(is_available=True)
    serializer_class = Dish_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]


class Order_ListAPIView(ListCreateAPIView):
    queryset = Order.objects.all()
    serializer_class = Order_Serializer
    pagination_class = Order_Pagination
    filter_backends = [SearchFilter, OrderingFilter]

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    search_fields = ["status", "user__username"]
    ordering_fields = ["id", "status", "time", "total_price"]

    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)

    def get_serializer_class(self):
        if self.request.method == "POST":
            return Order_Create_Serializer
        return Order_Serializer

    def get(self, request, *args, **kwargs):
        return super().list(self, request, *args, **kwargs)
    
    def post(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)
    
    def get_queryset(self):
        orders = super().get_queryset().filter(user=self.request.user)
        order_status = self.request.query_params.get("status")
        if order_status:
            orders = orders.filter(status=order_status)
        return orders

class Card_DeleteAPIView(DestroyAPIView):
    queryset = Order.objects.all()
    serializer_class = Card_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsRestaurantOwner]


class Category_DeleteAPIView(DestroyAPIView):
    queryset = Order.objects.all()
    serializer_class = Category_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsRestaurantOwner]

class Dish_DeleteAPIView(DestroyAPIView):
    queryset = Order.objects.all()
    serializer_class = Dish_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsRestaurantOwner]


class Order_DeleteAPIView(DestroyAPIView):
    queryset = Order.objects.all()
    serializer_class = Order_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsRestaurantOwner]


class Order_PayAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsOwner]
    @extend_schema(
    request=Order_Serializer,
    responses={200: Order_Serializer}
    )

    @transaction.atomic
    def post(self, request, order_id, card_id):
        try:
            order = Order.objects.select_for_update().get(
                id=order_id,
                user=request.user,
            )
        except Order.DoesNotExist:
            return Response(
                {'detail': 'Order not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            card = Card.objects.select_for_update().get(
                id=card_id,
                user=request.user,
            )
        except Card.DoesNotExist:
            return Response(
                {'detail': 'Card not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if order.is_paid:
            return Response(
                {'detail': 'Order has already been paid.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if card.balans < order.total_price:
            return Response(
                {'detail': 'Insufficient card balance.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        card.balans -= order.total_price
        card.save(update_fields=['balans'])

        order.is_paid = True
        order.status = 'ready'
        order.save(update_fields=['is_paid', 'status'])

        return Response(Order_Serializer(order).data, status=status.HTTP_200_OK)


class Order_CancelAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=Order_Serializer,
        responses={200: Order_Serializer}
    )
    def post(self, request, id):
        order = get_object_or_404(Order, id=id, user=request.user)

        if order.status != "new" or order.is_paid:
            return Response(
                {"detail": "Only new, unpaid orders can be canceled."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        order.status = "canceled"
        order.save(update_fields=["status"])
        return Response(Order_Serializer(order).data)


class Order_CraeteAPIView(CreateAPIView):
    queryset = Order_Item
    serializer_class = Order_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsRestaurantOwner]

class Admin_Order_UPDATE_APIView(UpdateAPIView):
    queryset = Order
    serializer_class = Order_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsRestaurantOwner]

class Admin_Order_LIST_APIView(ListAPIView):
    queryset = Order
    serializer_class = Order_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsRestaurantOwner]

class Admin_Order_DELETE_APIView(DestroyAPIView):
    queryset = Order
    serializer_class = Order_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsRestaurantOwner]

class Admin_Dish_UPDATE_APIView(UpdateAPIView):
    queryset = Dish
    serializer_class = Dish_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsRestaurantOwner]

class Admin_Dish_LIST_APIView(ListAPIView):
    queryset = Dish
    serializer_class = Dish_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsRestaurantOwner]

class Admin_Dish_CREATE_APIView(CreateAPIView):
    queryset = Dish
    serializer_class = Dish_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsRestaurantOwner]

class Admin_Dish_DELETE_APIView(DestroyAPIView):
    queryset = Dish
    serializer_class = Dish_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsRestaurantOwner]

class Admin_Category_UPDATE_APIView(UpdateAPIView):
    queryset = Category
    serializer_class = Category_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsRestaurantOwner]

class Admin_Category_LIST_APIView(ListAPIView):
    queryset = Category
    serializer_class = Category_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsRestaurantOwner]

class Admin_Category_CREATE_APIView(CreateAPIView):
    queryset = Category
    serializer_class = Category_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsRestaurantOwner]

class Admin_Category_DELETE_APIView(DestroyAPIView):
    queryset = Category
    serializer_class = Category_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsRestaurantOwner]

class Order_DetailAPIView(RetrieveAPIView):
    queryset = Order.objects.all()
    serializer_class = Order_Detail_Serializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsOwner]


class Card_TopupAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=Card_Topup_Serializer,
        responses={200: Card_Topup_Serializer}
    )

    @transaction.atomic
    def post(self, request, id):
        card = get_object_or_404(
            Card.objects.select_for_update(),
            id=id,
            user=request.user,
        )
        serializer = Card_Topup_Serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        card.balans += serializer.validated_data["amount"]
        card.save(update_fields=["balans"])
        return Response(Card_Serializer(card).data)