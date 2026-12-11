from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    at_name = models.CharField(max_length=25, unique=True)
    username = models.CharField(max_length=30, unique=True)
    email = models.EmailField(unique=True)
    bio = models.TextField(blank=True, null=True)
    role = models.ForeignKey(
        "Permission",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
        db_column="role",
    )
    liked_posts = models.ManyToManyField(
        "Post", blank=True, related_name="liked_by"
    )
    saved_posts = models.ManyToManyField(
        "Post", blank=True, related_name="saved_by"
    )
    joined_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.at_name}"


class Post(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    root_post = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="replies",
        db_column="root_post_id",
    )
    title = models.CharField(max_length=100, blank=True)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title or self.content[:50]


class Subscriber(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="subscribers"
    )
    subscriber = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="subscriptions"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("user", "subscriber"), name="unique_user_subscriber"
            )
        ]


class Permission(models.Model):
    role = models.CharField(max_length=30, primary_key=True)

    class Meta:
        db_table = "social_permissions"

    def __str__(self):
        return self.role


class Settings(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, primary_key=True, related_name="settings"
    )


class Notification(models.Model):
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    message = models.CharField(max_length=255)
    read_at = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(auto_now_add=True)
    source_link = models.URLField(max_length=500)

    def __str__(self):
        return f"{self.message}"