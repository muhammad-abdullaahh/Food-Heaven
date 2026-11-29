import io
import json
import os
import unittest

# Ensure local test runs use isolated test sqlite db
os.environ['DATABASE_URL'] = ''
os.environ['FOODHEAVEN_DB_PATH'] = os.path.join(os.path.dirname(__file__), 'test_foodheaven.db')

from core.http_app import app
import core.api_views  # Register routes


class FoodHeavenSystemTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_db = os.environ['FOODHEAVEN_DB_PATH']
        if os.path.exists(test_db):
            try:
                os.remove(test_db)
            except OSError:
                pass

    def _request(self, method, path, body=None, token=None):
        environ = {
            'REQUEST_METHOD': method.upper(),
            'PATH_INFO': path.split('?')[0],
            'QUERY_STRING': path.split('?')[1] if '?' in path else '',
            'wsgi.input': io.BytesIO(b''),
            'CONTENT_LENGTH': '0',
            'HTTP_AUTHORIZATION': f'Bearer {token}' if token else '',
        }
        if body is not None:
            raw = json.dumps(body).encode('utf-8')
            environ['wsgi.input'] = io.BytesIO(raw)
            environ['CONTENT_LENGTH'] = str(len(raw))
            environ['CONTENT_TYPE'] = 'application/json'

        status_box = []
        headers_box = []

        def start_response(status, headers):
            status_box.append(status)
            headers_box.extend(headers)

        response_chunks = app(environ, start_response)
        raw_body = b''.join(response_chunks).decode('utf-8')
        status_code = int(status_box[0].split()[0])
        try:
            data = json.loads(raw_body)
        except Exception:
            data = raw_body

        return status_code, data

    def test_01_health_check(self):
        status, root_data = self._request('GET', '/')
        self.assertEqual(status, 200)
        self.assertEqual(root_data.get('status'), 'ok')

        status, data = self._request('GET', '/api/health')
        self.assertEqual(status, 200)
        self.assertEqual(data.get('status'), 'ok')
        self.assertTrue(data.get('db_ok'))

    def test_02_menu_listing_and_filtering(self):
        status, data = self._request('GET', '/api/menu')
        self.assertEqual(status, 200)
        items = data.get('items', [])
        self.assertGreater(len(items), 0)

        # Filter by category
        status, data_mains = self._request('GET', '/api/menu?category=Mains')
        self.assertEqual(status, 200)
        for it in data_mains.get('items', []):
            self.assertEqual(it['category'], 'Mains')

    def test_03_auth_flow(self):
        # Register new user
        reg_payload = {
            'username': 'testchef',
            'email': 'chef@foodheaven.com',
            'password': 'ChefSecretPass123!',
            'full_name': 'Test Gourmet Chef'
        }
        status, reg_res = self._request('POST', '/api/auth/register', body=reg_payload)
        self.assertEqual(status, 201)
        self.assertIn('token', reg_res)
        user_token = reg_res['token']

        # Get current user profile
        status, me_res = self._request('GET', '/api/auth/me', token=user_token)
        self.assertEqual(status, 200)
        self.assertEqual(me_res['user']['username'], 'testchef')

        # Login with email
        status, login_res = self._request('POST', '/api/auth/login', body={
            'username': 'chef@foodheaven.com',
            'password': 'ChefSecretPass123!'
        })
        self.assertEqual(status, 200)
        self.assertIn('token', login_res)

    def test_04_create_order_with_promo(self):
        order_payload = {
            'customer_name': 'Alice Wonder',
            'customer_email': 'alice@example.com',
            'customer_phone': '+1 555-0199',
            'delivery_address': '42 Baker Street, London',
            'promo_code': 'SAVE10',
            'items': [
                {'menu_item_id': 1, 'name': 'Garlic Bread Supreme', 'price': 5.99, 'quantity': 2},
                {'menu_item_id': 4, 'name': 'Zinger Burger', 'price': 11.99, 'quantity': 1}
            ]
        }
        status, res = self._request('POST', '/api/orders', body=order_payload)
        self.assertEqual(status, 201)
        order = res['order']
        self.assertTrue(order['order_number'].startswith('FH-'))
        self.assertEqual(order['discount'], 2.40)  # 10% of 23.97 -> 2.40
        self.assertGreater(order['total'], 0)

    def test_05_create_reservation(self):
        res_payload = {
            'customer_name': 'David Ross',
            'phone_number': '+1 555-7788',
            'email': 'david@example.com',
            'reservation_date': '2026-12-25',
            'reservation_time': '19:30',
            'party_size': 4,
            'is_premium': True,
            'special_requests': 'Anniversary window table'
        }
        status, res = self._request('POST', '/api/reservations', body=res_payload)
        self.assertEqual(status, 201)
        self.assertEqual(res['reservation']['customer_name'], 'David Ross')
        self.assertTrue(res['reservation']['is_premium_table'])

    def test_06_contact_message(self):
        msg_payload = {
            'full_name': 'Elena Rostova',
            'email': 'elena@example.com',
            'phone_number': '+1 555-3344',
            'message': 'We would like to book the restaurant for a corporate banquet.'
        }
        status, res = self._request('POST', '/api/contact', body=msg_payload)
        self.assertEqual(status, 201)

    def test_07_admin_privileges_and_dashboard(self):
        # Regular user denied
        reg_status, reg_user = self._request('POST', '/api/auth/register', body={
            'username': 'standardguest',
            'email': 'guest@test.com',
            'password': 'Password123!'
        })
        guest_token = reg_user['token']
        status, _ = self._request('GET', '/api/admin/dashboard', token=guest_token)
        self.assertEqual(status, 403)

        # Admin login
        status, admin_auth = self._request('POST', '/api/auth/login', body={
            'username': 'admin',
            'password': 'AdminPass123!'
        })
        self.assertEqual(status, 200)
        admin_token = admin_auth['token']

        # Admin dashboard access
        status, dash_data = self._request('GET', '/api/admin/dashboard', token=admin_token)
        self.assertEqual(status, 200)
        self.assertIn('stats', dash_data)
        self.assertGreaterEqual(dash_data['stats']['total_orders'], 1)

        # Admin add new dish
        new_dish = {
            'name': 'Gourmet Saffron Lamb Shank',
            'description': 'Slow-braised lamb shank infused with Spanish saffron.',
            'price': 32.50,
            'category': 'Mains',
            'image_url': '/images/bbq/bbq_lamb_chops.jpg'
        }
        status, dish_res = self._request('POST', '/api/admin/menu', body=new_dish, token=admin_token)
        self.assertEqual(status, 201)
        dish_id = dish_res['item']['id']

        # Admin delete dish
        status, del_res = self._request('DELETE', f'/api/admin/menu/{dish_id}', token=admin_token)
        self.assertEqual(status, 200)

        # Non-admin denied creating admin user
        status, _ = self._request('POST', '/api/admin/users', body={
            'username': 'unauthorized_admin',
            'email': 'unauth@test.com',
            'password': 'Password123!'
        }, token=guest_token)
        self.assertEqual(status, 403)

        # Admin creates another admin user
        status, new_admin = self._request('POST', '/api/admin/users', body={
            'username': 'manager2',
            'email': 'manager2@foodheaven.com',
            'password': 'ManagerPass123!',
            'full_name': 'Floor Manager',
            'is_staff': True
        }, token=admin_token)
        self.assertEqual(status, 201)
        self.assertTrue(new_admin['user']['is_staff'])


if __name__ == '__main__':
    unittest.main()
