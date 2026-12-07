from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import RequestFactory, SimpleTestCase

from .models import Product


class ProductAdminFormTests(SimpleTestCase):
    def test_admin_binds_custom_form_to_its_explicit_fields(self):
        request = RequestFactory().get("/admin/catalog/product/add/")
        request.user = get_user_model()(is_active=True, is_staff=True, is_superuser=True)

        form = admin.site._registry[Product].get_form(request)

        self.assertIs(form._meta.model, Product)
        for field in ("name_ar", "name_en", "finishes", "default_finish", "price_egp"):
            self.assertIn(field, form.base_fields)
        for field in ("id", "created_at", "updated_at"):
            self.assertNotIn(field, form.base_fields)
