import re
from datetime import timedelta
from unittest import skipUnless
from unittest.mock import patch

from django.core import mail
from django.core.cache import cache
from django.db import connection
from django.utils import timezone
from knox.models import AuthToken
from rest_framework.test import APITestCase

from .email_codes import _send
from .models import EmailCode, User

PASSWORD = 'correct-horse-battery'
NEW_PASSWORD = 'another-long-phrase'


class ApiTestCase(APITestCase):
    def setUp(self):
        cache.clear()  # reset rate limits
        patcher = patch('core.email_codes.send_in_background', _send)  # no threads in tests
        patcher.start()
        self.addCleanup(patcher.stop)

    def auth(self, endpoint, **data):
        return self.client.post(f'/api/auth/{endpoint}/', data)

    def last_code(self):
        return re.search(r'\b\d{6}\b', mail.outbox[-1].body).group()

    def sign_up(self, email, password=PASSWORD):
        """Creates and verifies an account, then uses its token."""
        self.client.credentials()
        self.assertEqual(self.auth('signup', email=email, password=password).status_code, 202)
        response = self.auth('verify', email=email, password=password, code=self.last_code())
        self.assertEqual(response.status_code, 200, response.content)
        self.use(response.json()['token'])
        return response.json()['token']

    def use(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')


class AccountTests(ApiTestCase):
    def test_sign_up_login_logout(self):
        self.sign_up('Me@Example.com')
        self.assertEqual(self.client.post('/api/auth/logout/').status_code, 204)
        self.assertEqual(self.client.get('/api/goals/').status_code, 401)
        self.client.credentials()
        self.assertEqual(self.auth('login', email='ME@example.com', password=PASSWORD).status_code, 200)
        self.assertEqual(self.auth('login', email='me@example.com', password='nope').status_code, 400)

    def test_nothing_secret_is_stored_readable(self):
        token = self.sign_up('me@example.com')
        code = self.last_code()
        user = User.objects.get()
        self.assertTrue(user.password.startswith('argon2'))
        self.assertNotIn(PASSWORD, user.password)
        self.assertNotIn(token, str(AuthToken.objects.values().get()))
        self.assertNotIn(code, EmailCode.objects.get().code_hash)

    def test_weak_passwords_are_rejected(self):
        for password in ('12345', 'password123', 'short-one'):
            self.assertEqual(self.auth('signup', email='a@example.com', password=password).status_code, 400)
        self.assertFalse(User.objects.exists())

    def test_login_needs_a_verified_email(self):
        self.auth('signup', email='me@example.com', password=PASSWORD)
        response = self.auth('login', email='me@example.com', password=PASSWORD)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()['reason'], 'email_unverified')
        self.assertNotIn('token', response.json())
        self.assertEqual(len(mail.outbox), 2)  # a fresh code was sent

    def test_signing_up_first_with_someone_elses_email_gains_nothing(self):
        self.auth('signup', email='victim@example.com', password='attacker-password')
        self.auth('signup', email='victim@example.com', password=PASSWORD)
        code = self.last_code()
        stolen = self.auth('verify', email='victim@example.com', password='attacker-password', code=code)
        self.assertEqual(stolen.status_code, 400)
        mine = self.auth('verify', email='victim@example.com', password=PASSWORD, code=code)
        self.assertEqual(mine.status_code, 200)
        self.assertEqual(
            self.auth('login', email='victim@example.com', password='attacker-password').status_code, 400)

    def test_responses_do_not_reveal_who_has_an_account(self):
        self.sign_up('me@example.com')
        self.client.credentials()
        for endpoint, extra in (('signup', {'password': NEW_PASSWORD}), ('forgot', {}),
                                ('reset', {'password': NEW_PASSWORD, 'code': '000000'})):
            known = self.auth(endpoint, email='me@example.com', **extra)
            unknown = self.auth(endpoint, email=f'{endpoint}@example.com', **extra)
            self.assertEqual((known.status_code, known.content), (unknown.status_code, unknown.content))
        # Signing up again must not change the real owner's password.
        self.assertEqual(self.auth('login', email='me@example.com', password=PASSWORD).status_code, 200)

    def test_reset_password_signs_out_every_device(self):
        old_token = self.sign_up('me@example.com')
        self.client.credentials()
        self.auth('forgot', email='me@example.com')
        code = self.last_code()
        weak = self.auth('reset', email='me@example.com', password='12345', code=code)
        self.assertEqual(weak.status_code, 400)  # and the code still works afterwards
        done = self.auth('reset', email='me@example.com', password=NEW_PASSWORD, code=code)
        self.assertEqual(done.status_code, 200)
        again = self.auth('reset', email='me@example.com', password=PASSWORD, code=code)
        self.assertEqual(again.status_code, 400)
        self.assertEqual(self.auth('login', email='me@example.com', password=PASSWORD).status_code, 400)
        self.use(old_token)
        self.assertEqual(self.client.get('/api/goals/').status_code, 401)
        self.use(done.json()['token'])
        self.assertEqual(self.client.get('/api/goals/').status_code, 200)

    def test_codes_expire_and_cannot_be_guessed(self):
        self.sign_up('me@example.com')
        self.client.credentials()

        def reset(code):
            return self.auth('reset', email='me@example.com', password=NEW_PASSWORD, code=code).status_code

        self.auth('forgot', email='me@example.com')
        EmailCode.objects.update(created_at=timezone.now() - timedelta(minutes=16))
        self.assertEqual(reset(self.last_code()), 400)

        self.auth('forgot', email='me@example.com')
        right = self.last_code()
        wrong = '000000' if right != '000000' else '111111'
        for _ in range(5):
            self.assertEqual(reset(wrong), 400)
        self.assertEqual(reset(right), 400)

    def test_a_verification_code_cannot_reset_a_password(self):
        self.auth('signup', email='me@example.com', password=PASSWORD)
        response = self.auth('reset', email='me@example.com', password=NEW_PASSWORD, code=self.last_code())
        self.assertEqual(response.status_code, 400)

    def test_code_emails_are_limited(self):
        self.sign_up('me@example.com')
        self.client.credentials()
        mail.outbox.clear()
        for _ in range(8):
            self.assertEqual(self.auth('forgot', email='me@example.com').status_code, 202)
        self.assertEqual(len(mail.outbox), 5)

    def test_password_guessing_is_limited(self):
        statuses = [self.auth('login', email='me@example.com', password='x').status_code for _ in range(21)]
        self.assertEqual((statuses[0], statuses[-1]), (400, 429))

    def test_account_limit_holds_across_addresses(self):
        statuses = [
            self.client.post('/api/auth/login/', {'email': 'me@example.com', 'password': 'x'},
                             REMOTE_ADDR=f'10.0.0.{n}').status_code
            for n in range(31)
        ]
        self.assertEqual((statuses[29], statuses[30]), (400, 429))

    @skipUnless(connection.vendor == 'postgresql', 'Supabase protection applies to Postgres')
    def test_every_table_is_locked_to_the_public_api(self):
        with connection.cursor() as cursor:
            cursor.execute("""SELECT count(*), count(*) FILTER (WHERE NOT relrowsecurity)
                FROM pg_class WHERE relnamespace = 'public'::regnamespace AND relkind = 'r'""")
            total, unprotected = cursor.fetchone()
        self.assertGreater(total, 5)
        self.assertEqual(unprotected, 0)


class ApiTests(ApiTestCase):
    def make_goal(self, **fields):
        data = {'title': 'Weight', 'unit': 'kg', 'start_value': 90, 'target_value': 80, **fields}
        response = self.client.post('/api/goals/', data, format='json')
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()

    def log(self, goal, day, value):
        return self.client.post(f"/api/goals/{goal['id']}/log/", {'date': day, 'value': value})

    def test_health_is_public(self):
        response = self.client.get('/api/health/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'ok')

    def test_data_needs_an_account(self):
        self.assertEqual(self.client.get('/api/goals/').status_code, 401)
        self.assertEqual(self.client.get('/api/affirmations/2027-01-01/').status_code, 401)

    def test_falling_goal_uses_latest_day(self):
        self.sign_up('me@example.com')
        goal = self.make_goal()
        self.assertEqual(goal['progress'], 0)
        self.log(goal, '2027-01-02', 85)
        latest = self.log(goal, '2027-01-01', 88).json()  # backfilled earlier day
        self.assertEqual((latest['current_value'], latest['progress']), (85, 50))

    def test_logging_a_day_twice_replaces_it(self):
        self.sign_up('me@example.com')
        goal = self.make_goal()
        self.log(goal, '2027-01-01', 89)
        result = self.log(goal, '2027-01-01', 88).json()
        self.assertEqual([e['value'] for e in result['entries']], [88])

    def test_total_goal_adds_up(self):
        self.sign_up('me@example.com')
        goal = self.make_goal(kind='total', start_value=0, target_value=100)
        self.log(goal, '2027-01-01', 10)
        self.assertEqual(self.log(goal, '2027-01-02', 15).json()['progress'], 25)

    def test_target_must_differ_from_start(self):
        self.sign_up('me@example.com')
        for data in ({'title': 'x', 'start_value': 5, 'target_value': 5},
                     {'title': 'x', 'target_value': 0}):
            self.assertEqual(self.client.post('/api/goals/', data).status_code, 400)

    def test_people_cannot_reach_each_others_data(self):
        self.sign_up('a@example.com')
        goal = self.make_goal()
        self.client.put('/api/affirmations/2027-01-01/', {'text': 'Private'})
        self.sign_up('b@example.com')
        self.assertEqual(self.client.get('/api/goals/').json(), [])
        self.assertEqual(self.client.get(f"/api/goals/{goal['id']}/").status_code, 404)
        self.assertEqual(self.log(goal, '2027-01-01', 1).status_code, 404)
        self.assertEqual(self.client.delete(f"/api/goals/{goal['id']}/").status_code, 404)
        self.assertEqual(self.client.get('/api/affirmations/2027-01-01/').json()['text'], '')

    def test_affirmation_is_per_day_and_editable(self):
        self.sign_up('me@example.com')
        url = '/api/affirmations/2027-01-01/'
        for text in ('Steady', 'Steady wins'):
            self.assertEqual(self.client.put(url, {'text': text}).status_code, 200)
        self.assertEqual(self.client.get(url).json()['text'], 'Steady wins')
        self.assertEqual(self.client.get('/api/affirmations/2027-01-02/').json()['text'], '')
        self.assertEqual(self.client.put(url, {'text': ''}).status_code, 400)
        self.assertEqual(self.client.get('/api/affirmations/2027-13-99/').status_code, 404)
