from django.urls import path

from . import views

app_name = "leads"

urlpatterns = [
    path("request-files/<int:pk>/", views.attachment_download, name="attachment-download"),
    path("quotes/", views.QuoteCreateView.as_view(), name="quote-create"),
    path("contact/", views.ContactCreateView.as_view(), name="contact-create"),
]
