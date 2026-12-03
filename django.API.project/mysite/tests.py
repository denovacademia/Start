from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase
from rest_framework.test import APIClient

from .models import Card, Category, Dish, Order, Order_Item
from .serializer import Order_Create_Serializer, Register_Serializer

{"card_number": "1234567812345678", "balans": "1000.00"}
class OrderCreateSerializerTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='customer')
        category = Category.objects.create(type_name='Main')
        self.dish = Dish.objects.create(
            name='Soup',
            category=category,
            price=12,
            is_available=True,
        )
        self.request = RequestFactory().post('/api/Order/ListAPIView')
        self.request.user = self.user

    def test_creates_order_and_calculates_total(self):
        serializer = Order_Create_Serializer(
            data={'items': [{'dish': self.dish.pk, 'quantity': 2}]},
            context={'request': self.request},
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)

        order = serializer.save()

        self.assertEqual(order.user, self.user)
        self.assertEqual(order.total_price, 24)
        self.assertEqual(
            list(Order_Item.objects.filter(order=order).values_list('quantity', flat=True)),
            [2],
        )

    def test_rejects_empty_items_and_nonpositive_quantity(self):
        empty_serializer = Order_Create_Serializer(
            data={'items': []},
            context={'request': self.request},
        )
        self.assertFalse(empty_serializer.is_valid())

        quantity_serializer = Order_Create_Serializer(
            data={'items': [{'dish': self.dish.pk, 'quantity': 0}]},
            context={'request': self.request},
        )
        self.assertFalse(quantity_serializer.is_valid())

    def test_rejects_unavailable_dish(self):
        self.dish.is_available = False
        self.dish.save()
        serializer = Order_Create_Serializer(
            data={'items': [{'dish': self.dish.pk, 'quantity': 1}]},
            context={'request': self.request},
        )

        self.assertFalse(serializer.is_valid())

    def test_order_endpoint_uses_create_serializer(self):
        client = APIClient()
        client.force_authenticate(user=self.user)

        response = client.post(
            '/api/orders/',
            {'items': [{'dish': self.dish.pk, 'quantity': 1}]},
            format='json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['total_price'], 12)


class RegisterAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_registers_user_and_returns_tokens(self):
        response = self.client.post(
            '/api/register/',
            {
                'username': 'customer',
                'email': 'customer@example.com',
                'password': 'StrongPass123!',
                'confirm_password': 'StrongPass123!',
            },
            format='json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(get_user_model().objects.filter(username='customer').exists())
        self.assertEqual(response.data['user']['username'], 'customer')
        self.assertIn('access_token', response.data)
        self.assertIn('refresh_token', response.data)

    def test_rejects_password_mismatch(self):
        response = self.client.post(
            '/api/register/',
            {
                'username': 'customer',
                'email': 'customer@example.com',
                'password': 'StrongPass123!',
                'confirm_password': 'DifferentPass123!',
            },
            format='json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('confirm_password', response.data)
        self.assertFalse(get_user_model().objects.filter(username='customer').exists())

    def test_rejects_duplicate_username(self):
        get_user_model().objects.create_user(
            username='customer',
            email='existing@example.com',
            password='StrongPass123!',
        )

        response = self.client.post(
            '/api/register/',
            {
                'username': 'customer',
                'email': 'customer2@example.com',
                'password': 'StrongPass123!',
                'confirm_password': 'StrongPass123!',
            },
            format='json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('username', response.data)


class OrderPaymentTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='customer')
        self.order = Order.objects.create(
            user=self.user,
            total_price=24,
        )
        self.card = Card.objects.create(
            user=self.user,
            sixteen_room_number='1234567812345678',
            balans=25,
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.url = f'/api/orders/{self.order.pk}/pay/{self.card.pk}/'

    def test_payment_debits_card_and_marks_order_ready(self):
        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.card.refresh_from_db()
        self.assertTrue(self.order.is_paid)
        self.assertEqual(self.order.status, 'ready')
        self.assertEqual(self.card.balans, 1)

    def test_insufficient_balance_leaves_order_and_card_unchanged(self):
        self.card.balans = 23
        self.card.save(update_fields=['balans'])

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 400)
        self.order.refresh_from_db()
        self.card.refresh_from_db()
        self.assertFalse(self.order.is_paid)
        self.assertEqual(self.order.status, 'new')
        self.assertEqual(self.card.balans, 23)

    def test_cannot_charge_the_order_twice(self):
        self.order.is_paid = True
        self.order.save(update_fields=['is_paid'])

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 400)
        self.card.refresh_from_db()
        self.assertEqual(self.card.balans, 25)

    def test_requires_authentication(self):
        self.client.force_authenticate(user=None)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 401)
