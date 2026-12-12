from django.urls import path

from . import views

app_name = "reviews"

urlpatterns = [
    path("reviews/", views.ReviewCreateView.as_view(), name="review-create"),
    path("reviews/published/", views.PublishedReviewsView.as_view(), name="reviews-published"),
]
