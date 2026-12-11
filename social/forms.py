from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Post, User

class RegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("username", "at_name", "email")

class EditProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("username", "email", "bio")

class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ("title", "content")


class CommentForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ("content",)
        widgets = {
            "content": forms.Textarea(
                attrs={
                    "rows": 2,
                    "placeholder": "Write a comment...",
                }
            )
        }