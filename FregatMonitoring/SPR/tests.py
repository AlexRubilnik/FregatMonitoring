from unittest import TestCase

from django.core.files.uploadedfile import SimpleUploadedFile
from django.forms import CheckboxSelectMultiple
from django.utils.datastructures import MultiValueDict

from .forms import ServiceRequestForm
from .views import format_author_name


class ServiceRequestFormTests(TestCase):
    class User:
        def get_username(self):
            return 'request_author'

        def get_full_name(self):
            return 'Request Author'

    def test_description_and_process_status_are_required(self):
        form = ServiceRequestForm(data={}, user=self.User())

        self.assertFalse(form.is_valid())
        self.assertIn('problem_description', form.errors)
        self.assertIn('process_stopped', form.errors)

    def test_author_display_and_service_checkbox_choices(self):
        form = ServiceRequestForm(user=self.User(), author_display='Имя Фамилия')
        excluded_services = form.fields['services'].queryset.query.where.children[0]

        self.assertEqual(form['author'].value(), 'Имя Фамилия')
        self.assertIsInstance(form.fields['services'].widget, CheckboxSelectMultiple)
        self.assertTrue(excluded_services.negated)
        self.assertEqual(excluded_services.children[0].rhs, 'Дирекция')

    def test_author_name_normalizes_whitespace(self):
        self.assertEqual(format_author_name(' Имя  ', '  Фамилия '), 'Имя Фамилия')

    def test_accepts_multiple_photo_uploads(self):
        png_signature = b'\x89PNG\r\n\x1a\n'
        photos = MultiValueDict({
            'photos': [
                SimpleUploadedFile('first.png', png_signature, content_type='image/png'),
                SimpleUploadedFile('second.png', png_signature, content_type='image/png'),
            ],
        })
        form = ServiceRequestForm(
            data={'problem_description': 'Неисправность', 'process_stopped': 'yes'},
            files=photos,
            user=self.User(),
        )

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(len(form.cleaned_data['photos']), 2)
