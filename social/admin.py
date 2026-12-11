from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Notification, Permission, Post, Settings, Subscriber, User

admin.site.register(User, UserAdmin)
admin.site.register(Post)
admin.site.register(Subscriber)
admin.site.register(Permission)
admin.site.register(Settings)
admin.site.register(Notification)