from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, Post

class RegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("username", "display_name", "email")

class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ("title", "content")