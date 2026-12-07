from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Post


User = get_user_model()


class ProfileAndPostViewTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner",
            password="test-password",
            display_name="Owner",
            email="owner@example.com",
        )
        self.other_user = User.objects.create_user(
            username="other",
            password="test-password",
            display_name="Other",
            email="other@example.com",
        )
        self.post = Post.objects.create(
            user=self.owner,
            title="A post",
            content="Post content",
        )

    def test_profile_new_route_is_not_captured_as_username(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("post_create"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "social/post_form.html")

    def test_user_cannot_edit_or_delete_another_users_post(self):
        self.client.force_login(self.other_user)

        edit_response = self.client.get(
            reverse("post_edit", args=[self.post.pk])
        )
        delete_response = self.client.post(
            reverse("post_delete", args=[self.post.pk])
        )

        self.assertEqual(edit_response.status_code, 404)
        self.assertEqual(delete_response.status_code, 404)
        self.assertTrue(Post.objects.filter(pk=self.post.pk).exists())

    def test_delete_requires_post(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse("post_delete", args=[self.post.pk]))

        self.assertEqual(response.status_code, 405)
        self.assertTrue(Post.objects.filter(pk=self.post.pk).exists())

    def test_create_assigns_current_user(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("post_create"),
            {"title": "New post", "content": "Created content"},
        )

        post = Post.objects.get(title="New post")
        self.assertEqual(post.user, self.owner)
        self.assertRedirects(
            response,
            reverse("profile_post_detail", args=[post.pk]),
        )

    def test_owner_can_edit_post(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("post_edit", args=[self.post.pk]),
            {"title": "Updated title", "content": "Updated content"},
        )

        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "Updated title")
        self.assertEqual(self.post.content, "Updated content")
        self.assertRedirects(
            response,
            reverse("profile_post_detail", args=[self.post.pk]),
        )

    def test_profile_and_discover_pages_render(self):
        profile_response = self.client.get(
            reverse("user_profile", args=[self.owner.username])
        )
        detail_response = self.client.get(
            reverse("profile_post_detail", args=[self.post.pk])
        )
        discover_response = self.client.get(reverse("discover"))

        self.assertEqual(profile_response.status_code, 200)
        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(discover_response.status_code, 200)
        self.assertTemplateUsed(profile_response, "social/profile.html")
        self.assertTemplateUsed(detail_response, "social/post_detail.html")
        self.assertTemplateUsed(discover_response, "social/discover.html")

    def test_discover_htmx_request_returns_only_post_list_partial(self):
        response = self.client.get(
            reverse("discover"),
            HTTP_HX_REQUEST="true",
        )

        self.assertTemplateUsed(response, "social/partials/_post_list.html")
        self.assertNotContains(response, "<html")
        self.assertContains(response, "A post")

    def test_mine_excluded_filter_omits_current_users_posts(self):
        self.client.force_login(self.owner)

        response = self.client.get(
            reverse("discover"),
            {"filter": "mine_excluded"},
        )

        self.assertEqual(response.context["active_filter"], "mine_excluded")
        self.assertNotContains(response, "A post")
