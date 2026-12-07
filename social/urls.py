from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from . import views

path("", views.index, name="index"),
path("register/", views.register, name="register"),
path("login/", LoginView.as_view(template_name="social/login.html"), name="login"),
path("logout/", LogoutView.as_view(), name="logout"),