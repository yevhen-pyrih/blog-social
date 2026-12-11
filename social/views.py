from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import CommentForm, PostForm, RegisterForm, EditProfileForm
from .models import Post, User


# index

def index(request):
    if request.user.is_authenticated:
        return redirect("my_profile")
    return render(request, "social/index.html")

# auth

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


# profile

@login_required
def my_profile(request: HttpRequest) -> HttpResponse:
    return _render_profile(request, request.user)


def user_profile(request: HttpRequest, username: str) -> HttpResponse:
    profile_user = get_object_or_404(User, username=username)
    return _render_profile(request, profile_user)

@login_required
def profile_edit(request: HttpRequest, username: str) -> HttpResponse:
    profile_user = get_object_or_404(User, username=username)
    if request.user != profile_user:
        messages.error(request, "You are not authorized to edit this profile.")
        return redirect("user_profile", username=username)

    if request.method == "POST":
        form = EditProfileForm(request.POST, instance=profile_user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect("user_profile", username=username)
    else:
        form = EditProfileForm(instance=profile_user)

    return render(
        request,
        "social/profile_edit.html",
        {"form": form, "profile_user": profile_user},
    )


def _render_profile(request: HttpRequest, profile_user: User) -> HttpResponse:
    active_section = request.GET.get("section", "posts")
    if active_section not in {"posts", "comments", "likes", "saves"}:
        active_section = "posts"

    posts = Post.objects.filter(
        user=profile_user, root_post__isnull=True
    ).prefetch_related("liked_by", "saved_by").order_by("-created_at")
    comments = (
        Post.objects.filter(user=profile_user, root_post__isnull=False)
        .select_related("root_post", "root_post__user")
        .prefetch_related("liked_by", "saved_by")
        .order_by("-created_at")
    )
    liked_posts = (
        profile_user.liked_posts.select_related("user")
        .prefetch_related("liked_by", "saved_by")
        .order_by("-created_at")
    )
    saved_posts = (
        profile_user.saved_posts.select_related("user")
        .prefetch_related("liked_by", "saved_by")
        .order_by("-created_at")
    )
    return render(
        request,
        "social/profile.html",
        {
            "profile_user": profile_user,
            "posts": posts,
            "comments": comments,
            "liked_posts": liked_posts,
            "saved_posts": saved_posts,
            "active_section": active_section,
        },
    )

# posts and comments 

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
    post = get_object_or_404(
        Post.objects.select_related("user").prefetch_related("liked_by"), pk=pk
    )
    return render(
        request,
        "social/post_detail.html",
        {
            "post": post,
            "replies": post.replies.select_related("user")
            .prefetch_related("liked_by")
            .prefetch_related("saved_by")
            .order_by("created_at"),
            "comment_form": CommentForm(),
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


@login_required
@require_POST
def comment_create(request: HttpRequest, pk: int) -> HttpResponse:
    post = get_object_or_404(Post, pk=pk)
    form = CommentForm(request.POST)
    if form.is_valid():
        reply = form.save(commit=False)
        reply.root_post = post
        reply.user = request.user
        reply.title = f"re:> {post.title}" if post.title else f"Re: {post.content[:50]}"
        reply.save()
    else:
        messages.error(request, "Your comment must contain text.")

    next_url = request.POST.get("next")
    if not next_url or not url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = reverse("discover_post_detail", args=[post.pk])
    return redirect(next_url)


# discover

def discover(request: HttpRequest) -> HttpResponse:
    filter_by = request.GET.get("filter", "recent")
    posts = (
        Post.objects.filter(root_post__isnull=True)
        .select_related("user")
        .prefetch_related("liked_by")
    )

    if filter_by == "oldest":
        posts = posts.order_by("created_at")
    elif filter_by == "random":
        posts = posts.order_by("?")
    elif filter_by == "mine_excluded" and request.user.is_authenticated:
        posts = posts.exclude(user=request.user).order_by("-created_at")
    else:
        filter_by = "recent"
        posts = posts.order_by("-created_at")

    context = {
        "posts": posts,
        "active_filter": filter_by,
        "comment_form": CommentForm(),
    }
    if request.headers.get("HX-Request"):
        return render(request, "social/partials/_post_list.html", context)
    return render(request, "social/discover.html", context)

# post
def discover_post_detail(request: HttpRequest, pk: int) -> HttpResponse:
    post = get_object_or_404(
        Post.objects.select_related("user").prefetch_related("liked_by"), pk=pk
    )
    return render(
        request,
        "social/post_detail.html",
        {
            "post": post,
            "replies": post.replies.select_related("user")
            .prefetch_related("liked_by")
            .prefetch_related("saved_by")
            .order_by("created_at"),
            "comment_form": CommentForm(),
            "back_url": reverse("discover"),
            "back_label": "Back to Discover",
        },
    )

# likes

@login_required
@require_POST
def post_like(request: HttpRequest, pk: int) -> HttpResponse:
    post = get_object_or_404(Post, pk=pk)
    if post.liked_by.filter(pk=request.user.pk).exists():
        post.liked_by.remove(request.user)
    else:
        post.liked_by.add(request.user)


    next_url = request.POST.get("next")
    if not next_url or not url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = reverse("discover_post_detail", args=[post.pk])

    return redirect(next_url)


# saves


@login_required
@require_POST
def post_save(request: HttpRequest, pk: int) -> HttpResponse:
    post = get_object_or_404(Post, pk=pk)
    if post.saved_by.filter(pk=request.user.pk).exists():
        post.saved_by.remove(request.user)
    else:
        post.saved_by.add(request.user)


    next_url = request.POST.get("next")
    if not next_url or not url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = reverse("discover_post_detail", args=[post.pk])

    return redirect(next_url)
