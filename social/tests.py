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
            at_name="Owner",
            email="owner@example.com",
        )
        self.other_user = User.objects.create_user(
            username="other",
            password="test-password",
            at_name="Other",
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

    def test_profile_comments_section_shows_comments_authored_by_profile_user(self):
        comment = Post.objects.create(
            root_post=self.post,
            user=self.owner,
            content="A profile comment",
        )

        response = self.client.get(
            reverse("user_profile", args=[self.owner.username]),
            {"section": "comments"},
        )

        self.assertEqual(response.context["active_section"], "comments")
        self.assertContains(response, comment.content)
        self.assertContains(response, self.post.title)
        self.assertNotContains(response, "Post content")

    def test_profile_likes_section_shows_posts_liked_by_profile_user(self):
        self.owner.liked_posts.add(self.post)

        response = self.client.get(
            reverse("user_profile", args=[self.owner.username]),
            {"section": "likes"},
        )

        self.assertEqual(response.context["active_section"], "likes")
        self.assertContains(response, "Liked posts")
        self.assertContains(response, self.post.title)

    def test_profile_saves_section_shows_posts_saved_by_profile_user(self):
        self.owner.saved_posts.add(self.post)

        response = self.client.get(
            reverse("user_profile", args=[self.owner.username]),
            {"section": "saves"},
        )

        self.assertEqual(response.context["active_section"], "saves")
        self.assertContains(response, "Saved posts")
        self.assertContains(response, self.post.title)

    def test_post_detail_lists_all_comments_and_comment_form(self):
        Post.objects.create(root_post=self.post, user=self.owner, content="First")
        Post.objects.create(root_post=self.post, user=self.other_user, content="Second")

        response = self.client.get(
            reverse("profile_post_detail", args=[self.post.pk])
        )

        self.assertContains(response, "First")
        self.assertContains(response, "Second")
        self.assertContains(response, "Comment")
        self.assertEqual(len(response.context["replies"]), 2)

    def test_authenticated_user_can_comment_and_returns_to_source_page(self):
        self.client.force_login(self.other_user)

        response = self.client.post(
            reverse("comment_create", args=[self.post.pk]),
            {"content": "Nice post", "next": reverse("discover")},
        )

        comment = Post.objects.get(root_post=self.post)
        self.assertEqual(comment.user, self.other_user)
        self.assertRedirects(response, reverse("discover"))

    def test_reply_can_be_replied_to_and_liked(self):
        reply = Post.objects.create(
            root_post=self.post,
            user=self.other_user,
            content="First-level reply",
        )
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("comment_create", args=[reply.pk]),
            {"content": "Nested reply", "next": reverse("discover")},
        )

        nested_reply = Post.objects.get(root_post=reply)
        like_response = self.client.post(
            reverse("post_like", args=[nested_reply.pk]),
            {"next": reverse("discover")},
        )
        self.assertIsNone(self.post.root_post_id)
        self.assertEqual(nested_reply.root_post, reply)
        self.assertIn(self.owner, nested_reply.liked_by.all())
        self.assertRedirects(like_response, reverse("discover"))

        unlike_response = self.client.post(
            reverse("post_like", args=[nested_reply.pk]),
            {"next": reverse("discover")},
        )
        self.assertNotIn(self.owner, nested_reply.liked_by.all())
        self.assertRedirects(unlike_response, reverse("discover"))
        self.assertRedirects(response, reverse("discover"))

    def test_post_can_be_saved_and_unsaved(self):
        self.client.force_login(self.owner)

        save_response = self.client.post(
            reverse("post_save", args=[self.post.pk]),
            {"next": reverse("discover")},
        )
        self.assertIn(self.owner, self.post.saved_by.all())
        self.assertRedirects(save_response, reverse("discover"))

        unsave_response = self.client.post(
            reverse("post_save", args=[self.post.pk]),
            {"next": reverse("discover")},
        )
        self.assertNotIn(self.owner, self.post.saved_by.all())
        self.assertRedirects(unsave_response, reverse("discover"))

    def test_anonymous_user_cannot_create_comment(self):
        response = self.client.post(
            reverse("comment_create", args=[self.post.pk]),
            {"content": "Anonymous comment"},
        )

        self.assertFalse(Post.objects.filter(root_post__isnull=False).exists())
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('comment_create', args=[self.post.pk])}",
        )

    def test_discover_post_cards_include_comment_action(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse("discover"))

        self.assertContains(response, "Comment")
        self.assertContains(
            response,
            reverse("comment_create", args=[self.post.pk]),
        )
