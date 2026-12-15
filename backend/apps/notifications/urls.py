from django.urls import path

from .views import NotificationListView, NotificationMarkReadView

urlpatterns = [
    path("me/notifications/", NotificationListView.as_view(), name="notifications-list"),
    path(
        "me/notifications/mark-read/",
        NotificationMarkReadView.as_view(),
        name="notifications-mark-read",
    ),
]
