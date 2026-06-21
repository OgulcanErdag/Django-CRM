from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from .models import Record


RECORD_DATA = {
    'first_name': 'Jane',
    'last_name': 'Doe',
    'email': 'jane@example.com',
    'phone': '5551234567',
    'address': '123 Main St',
    'city': 'Springfield',
    'state': 'IL',
    'zipcode': '62701',
}


def make_record(**kwargs):
    data = {**RECORD_DATA, **kwargs}
    return Record.objects.create(**data)


class RecordModelTest(TestCase):
    def test_str(self):
        r = make_record()
        self.assertEqual(str(r), 'Jane Doe')

    def test_created_at_set_on_save(self):
        r = make_record()
        self.assertIsNotNone(r.created_at)


class HomeViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='tester', password='pass1234!')
        self.url = reverse('home')

    def test_get_renders(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_login_success_redirects(self):
        response = self.client.post(self.url, {'username': 'tester', 'password': 'pass1234!'})
        self.assertRedirects(response, self.url)

    def test_login_failure_redirects(self):
        response = self.client.post(self.url, {'username': 'tester', 'password': 'wrongpass'})
        self.assertRedirects(response, self.url)

    def test_records_visible_to_authenticated_user(self):
        make_record()
        self.client.login(username='tester', password='pass1234!')
        response = self.client.get(self.url)
        self.assertIn('records', response.context)
        self.assertEqual(len(response.context['records']), 1)


class RegisterViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = reverse('register')

    def test_get_renders_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertIn('form', response.context)

    def test_valid_registration_logs_in_and_redirects(self):
        data = {
            'username': 'newuser',
            'first_name': 'New',
            'last_name': 'User',
            'email': 'new@example.com',
            'password1': 'Str0ng!Pass#',
            'password2': 'Str0ng!Pass#',
        }
        response = self.client.post(self.url, data)
        self.assertRedirects(response, reverse('home'))
        self.assertTrue(User.objects.filter(username='newuser').exists())

    def test_invalid_registration_rerenders_form(self):
        response = self.client.post(self.url, {'username': '', 'password1': 'a', 'password2': 'b'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('form', response.context)


class CustomerRecordViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='tester', password='pass1234!')
        self.record = make_record()
        self.url = reverse('record', args=[self.record.pk])

    def test_authenticated_user_can_view(self):
        self.client.login(username='tester', password='pass1234!')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['customer_record'], self.record)

    def test_unauthenticated_user_redirected(self):
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse('home'))


class DeleteRecordViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='tester', password='pass1234!')

    def test_authenticated_user_can_delete(self):
        record = make_record()
        self.client.login(username='tester', password='pass1234!')
        response = self.client.get(reverse('delete_record', args=[record.pk]))
        self.assertRedirects(response, reverse('home'))
        self.assertFalse(Record.objects.filter(pk=record.pk).exists())

    def test_unauthenticated_user_redirected(self):
        record = make_record()
        response = self.client.get(reverse('delete_record', args=[record.pk]))
        self.assertRedirects(response, reverse('home'))
        self.assertTrue(Record.objects.filter(pk=record.pk).exists())


class AddRecordViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='tester', password='pass1234!')
        self.url = reverse('add_record')

    def test_authenticated_get_renders_form(self):
        self.client.login(username='tester', password='pass1234!')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertIn('form', response.context)

    def test_authenticated_post_creates_record(self):
        self.client.login(username='tester', password='pass1234!')
        response = self.client.post(self.url, RECORD_DATA)
        self.assertRedirects(response, reverse('home'))
        self.assertEqual(Record.objects.count(), 1)

    def test_unauthenticated_user_redirected(self):
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse('home'))


class UpdateRecordViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='tester', password='pass1234!')
        self.record = make_record()
        self.url = reverse('update_record', args=[self.record.pk])

    def test_authenticated_get_renders_form(self):
        self.client.login(username='tester', password='pass1234!')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertIn('form', response.context)

    def test_authenticated_post_updates_record(self):
        self.client.login(username='tester', password='pass1234!')
        updated = {**RECORD_DATA, 'first_name': 'Updated'}
        response = self.client.post(self.url, updated)
        self.assertRedirects(response, reverse('home'))
        self.record.refresh_from_db()
        self.assertEqual(self.record.first_name, 'Updated')

    def test_unauthenticated_user_redirected(self):
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse('home'))
