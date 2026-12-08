import os

from django.core.files.base import ContentFile
from django.core.files.storage import InMemoryStorage
from django.db.models import FilePathField
from django.test import SimpleTestCase


class FilePathFieldTests(SimpleTestCase):
    def test_storage(self):
        storage = InMemoryStorage()
        storage.save("docs/intro.txt", ContentFile("intro"))
        field = FilePathField(path="docs", storage=storage)
        self.assertIs(field.deconstruct()[3]["storage"], storage)
        formfield = field.formfield()
        self.assertEqual(formfield.choices, [("docs/intro.txt", "intro.txt")])
        self.assertEqual(formfield.clean("docs/intro.txt"), "docs/intro.txt")

    def test_path(self):
        path = os.path.dirname(__file__)
        field = FilePathField(path=path)
        self.assertEqual(field.path, path)
        self.assertEqual(field.formfield().path, path)

    def test_callable_path(self):
        path = os.path.dirname(__file__)

        def generate_path():
            return path

        field = FilePathField(path=generate_path)
        self.assertEqual(field.path(), path)
        self.assertEqual(field.formfield().path, path)
