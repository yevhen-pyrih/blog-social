from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("register/", views.register, name="register"),
    path("login/", LoginView.as_view(template_name="social/login.html"), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("profile/", views.my_profile, name="my_profile"),
    path("profile/new/", views.post_create, name="post_create"),
    path("profile/post/<int:pk>/", views.profile_post_detail, name="profile_post_detail"),
    path("profile/post/<int:pk>/edit/", views.post_edit, name="post_edit"),
    path("profile/post/<int:pk>/delete/", views.post_delete, name="post_delete"),
    path("post/<int:pk>/like/", views.post_like, name="post_like"),
    path("post/<int:pk>/save/", views.post_save, name="post_save"),
    path("post/<int:pk>/comments/", views.comment_create, name="comment_create"),
    path("discover/", views.discover, name="discover"),
    path("discover/post/<int:pk>/", views.discover_post_detail, name="discover_post_detail"),
    path("profile/<str:username>/", views.user_profile, name="user_profile"),
    path("profile/<str:username>/edit/", views.profile_edit, name="profile_edit")
]