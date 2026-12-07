from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import PostForm, RegisterForm
from .models import Post, User


def index(request):
    if request.user.is_authenticated:
        return redirect("my_profile")
    return render(request, "social/index.html")

def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("my_profile")
    else:
        form = RegisterForm()
    return render(request, "social/register.html", {"form": form})


@login_required
def my_profile(request: HttpRequest) -> HttpResponse:
    profile_user = request.user
    posts = Post.objects.filter(user=profile_user).order_by("-created_at")
    return render(
        request,
        "social/profile.html",
        {"profile_user": profile_user, "posts": posts},
    )


def user_profile(request: HttpRequest, username: str) -> HttpResponse:
    profile_user = get_object_or_404(User, username=username)
    posts = Post.objects.filter(user=profile_user).order_by("-created_at")
    return render(
        request,
        "social/profile.html",
        {"profile_user": profile_user, "posts": posts},
    )


@login_required
def post_create(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = PostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.user = request.user
            post.save()
            return redirect("profile_post_detail", pk=post.pk)
    else:
        form = PostForm()
    return render(request, "social/post_form.html", {"form": form})


def profile_post_detail(request: HttpRequest, pk: int) -> HttpResponse:
    post = get_object_or_404(Post.objects.select_related("user"), pk=pk)
    return render(
        request,
        "social/post_detail.html",
        {
            "post": post,
            "back_url": reverse("user_profile", args=[post.user.username]),
            "back_label": f"Back to @{post.user.username}",
        },
    )


@login_required
def post_edit(request: HttpRequest, pk: int) -> HttpResponse:
    post = get_object_or_404(Post, pk=pk, user=request.user)
    if request.method == "POST":
        form = PostForm(request.POST, instance=post)
        if form.is_valid():
            form.save()
            return redirect("profile_post_detail", pk=post.pk)
    else:
        form = PostForm(instance=post)
    return render(request, "social/post_form.html", {"form": form, "post": post})


@login_required
@require_POST
def post_delete(request: HttpRequest, pk: int) -> HttpResponse:
    post = get_object_or_404(Post, pk=pk, user=request.user)
    post.delete()
    return redirect("my_profile")


def discover(request: HttpRequest) -> HttpResponse:
    filter_by = request.GET.get("filter", "recent")
    posts = Post.objects.select_related("user")

    if filter_by == "oldest":
        posts = posts.order_by("created_at")
    elif filter_by == "random":
        posts = posts.order_by("?")
    elif filter_by == "mine_excluded" and request.user.is_authenticated:
        posts = posts.exclude(user=request.user).order_by("-created_at")
    else:
        filter_by = "recent"
        posts = posts.order_by("-created_at")

    context = {"posts": posts, "active_filter": filter_by}
    if request.headers.get("HX-Request"):
        return render(request, "social/partials/_post_list.html", context)
    return render(request, "social/discover.html", context)


def discover_post_detail(request: HttpRequest, pk: int) -> HttpResponse:
    post = get_object_or_404(Post.objects.select_related("user"), pk=pk)
    return render(
        request,
        "social/post_detail.html",
        {
            "post": post,
            "back_url": reverse("discover"),
            "back_label": "Back to Discover",
        },
    )