from django.urls import path

from .views import (
    Admin_Order_LIST_APIView,
    Card_DeleteAPIView,
    Card_ListAPIView,
    Card_TopupAPIView,
    Category_DeleteAPIView,
    Category_ListAPIView,
    Dish_DetailAPIView,
    Dish_ListAPIView,
    Order_CancelAPIView,
    Order_CraeteAPIView,
    Order_DeleteAPIView,
    Order_DetailAPIView,
    Order_ListAPIView,
    Order_PayAPIView,
    Register_APIView,
)

urlpatterns = [
    path('register/', Register_APIView.as_view()),
    path('categories/', Category_ListAPIView.as_view()),
    path('dishes/', Dish_ListAPIView.as_view()),
    path('dishes/<int:pk>/', Dish_DetailAPIView.as_view()),
    path('orders/', Order_ListAPIView.as_view()),
    path('orders/<int:pk>/', Order_DetailAPIView.as_view()),
    path('orders/<int:pk>/cancel/', Order_CancelAPIView.as_view()),
    path('categories/ListAPIView', Category_ListAPIView.as_view()),
    path('card/ListAPIView', Card_ListAPIView.as_view()),
    path('orders/<int:order_id>/pay/<int:card_id>/', Order_PayAPIView.as_view()),
    path('order/CraeteAPIView,', Order_CraeteAPIView.as_view()),
    path('order/DeleteAPIView', Order_DeleteAPIView.as_view()),
    path('card/DeleteAPIView', Card_DeleteAPIView.as_view()),
    path('category/DeleteAPIView', Category_DeleteAPIView.as_view()),
    path('admin/Order/<int:id>/status', Admin_Order_LIST_APIView.as_view()),
    path('cards/<int:pk>/topup/', Card_TopupAPIView.as_view()),
]