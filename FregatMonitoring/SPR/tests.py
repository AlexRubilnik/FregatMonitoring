from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from django.utils.datastructures import MultiValueDict

from .forms import ServiceRequestForm


class ServiceRequestFormTests(SimpleTestCase):
    class User:
        def get_username(self):
            return 'request_author'

    def test_description_and_process_status_are_required(self):
        form = ServiceRequestForm(data={}, user=self.User())

        self.assertFalse(form.is_valid())
        self.assertIn('problem_description', form.errors)
        self.assertIn('process_stopped', form.errors)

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
