"""
Test cases for notification system
包括文章点赞/收藏通知生成、权限控制等核心业务逻辑
"""
from django.test import TestCase, Client
from django.urls import reverse

from accounts.models import BlogUser
from blog.models import Article, Category, ArticleReaction, ArticleFavorite
from notifications.models import Notification, NotificationType


class ArticleReactionNotificationTest(TestCase):
    """测试文章点赞通知业务逻辑"""

    def setUp(self):
        """设置测试环境"""
        self.category = Category.objects.create(
            name='Test Category',
            slug='test-category'
        )

        self.author = BlogUser.objects.create_user(
            username='author',
            email='author@example.com',
            password='password'
        )

        self.reactor = BlogUser.objects.create_user(
            username='reactor',
            email='reactor@example.com',
            password='password'
        )

        self.article = Article.objects.create(
            title='Test Article',
            body='Test content',
            author=self.author,
            category=self.category,
            status='p',
            type='a',
            comment_status='o'
        )

    def test_article_reaction_creates_notification_for_author(self):
        """测试文章点赞后作者产生 1 条未读通知"""
        reaction = ArticleReaction.objects.create(
            article=self.article,
            user=self.reactor,
            reaction_type='👍'
        )

        notifications = Notification.objects.filter(
            recipient=self.author,
            notification_type=NotificationType.ARTICLE_REACTION
        )

        self.assertEqual(notifications.count(), 1)
        notification = notifications.first()
        self.assertEqual(notification.actor, self.reactor)
        self.assertEqual(notification.recipient, self.author)
        self.assertFalse(notification.read)
        self.assertEqual(notification.notification_type, NotificationType.ARTICLE_REACTION)

    def test_self_article_reaction_does_not_create_notification(self):
        """测试自己点赞自己的文章不产生通知"""
        ArticleReaction.objects.create(
            article=self.article,
            user=self.author,
            reaction_type='👍'
        )

        notifications = Notification.objects.filter(
            recipient=self.author,
            notification_type=NotificationType.ARTICLE_REACTION
        )

        self.assertEqual(notifications.count(), 0)

    def test_duplicate_reaction_does_not_create_duplicate_notification(self):
        """测试同一种反应不会产生重复未读通知"""
        ArticleReaction.objects.create(
            article=self.article,
            user=self.reactor,
            reaction_type='👍'
        )

        notifications1 = Notification.objects.filter(
            recipient=self.author,
            notification_type=NotificationType.ARTICLE_REACTION
        )
        self.assertEqual(notifications1.count(), 1)

        from django.core.exceptions import ValidationError
        with self.assertRaises(Exception):
            ArticleReaction.objects.create(
                article=self.article,
                user=self.reactor,
                reaction_type='👍'
            )

        notifications2 = Notification.objects.filter(
            recipient=self.author,
            notification_type=NotificationType.ARTICLE_REACTION
        )
        self.assertEqual(notifications2.count(), 1)

    def test_different_reaction_types_create_separate_notifications(self):
        """测试不同的反应类型可以创建不同的通知"""
        ArticleReaction.objects.create(
            article=self.article,
            user=self.reactor,
            reaction_type='👍'
        )

        ArticleReaction.objects.create(
            article=self.article,
            user=self.reactor,
            reaction_type='❤️'
        )

        notifications = Notification.objects.filter(
            recipient=self.author,
            notification_type=NotificationType.ARTICLE_REACTION
        )

        self.assertEqual(notifications.count(), 2)

    def test_notification_message_contains_actor_name(self):
        """测试通知消息包含正确的文案"""
        ArticleReaction.objects.create(
            article=self.article,
            user=self.reactor,
            reaction_type='👍'
        )

        notification = Notification.objects.get(
            recipient=self.author,
            notification_type=NotificationType.ARTICLE_REACTION
        )

        message = notification.get_notification_message()
        self.assertIn(self.reactor.nickname or self.reactor.username, message)
        self.assertIn('点赞了你的文章', message)


class ArticleFavoriteNotificationTest(TestCase):
    """测试文章收藏通知业务逻辑"""

    def setUp(self):
        """设置测试环境"""
        self.category = Category.objects.create(
            name='Test Category',
            slug='test-category'
        )

        self.author = BlogUser.objects.create_user(
            username='author',
            email='author@example.com',
            password='password'
        )

        self.favoriter = BlogUser.objects.create_user(
            username='favoriter',
            email='favoriter@example.com',
            password='password'
        )

        self.article = Article.objects.create(
            title='Test Article',
            body='Test content',
            author=self.author,
            category=self.category,
            status='p',
            type='a',
            comment_status='o'
        )

    def test_article_favorite_creates_notification_for_author(self):
        """测试文章收藏后作者产生 1 条未读通知"""
        favorite = ArticleFavorite.objects.create(
            article=self.article,
            user=self.favoriter
        )

        notifications = Notification.objects.filter(
            recipient=self.author,
            notification_type=NotificationType.ARTICLE_FAVORITE
        )

        self.assertEqual(notifications.count(), 1)
        notification = notifications.first()
        self.assertEqual(notification.actor, self.favoriter)
        self.assertEqual(notification.recipient, self.author)
        self.assertFalse(notification.read)
        self.assertEqual(notification.notification_type, NotificationType.ARTICLE_FAVORITE)

    def test_self_article_favorite_does_not_create_notification(self):
        """测试自己收藏自己的文章不产生通知"""
        ArticleFavorite.objects.create(
            article=self.article,
            user=self.author
        )

        notifications = Notification.objects.filter(
            recipient=self.author,
            notification_type=NotificationType.ARTICLE_FAVORITE
        )

        self.assertEqual(notifications.count(), 0)

    def test_notification_message_contains_actor_name(self):
        """测试通知消息包含正确的文案"""
        ArticleFavorite.objects.create(
            article=self.article,
            user=self.favoriter
        )

        notification = Notification.objects.get(
            recipient=self.author,
            notification_type=NotificationType.ARTICLE_FAVORITE
        )

        message = notification.get_notification_message()
        self.assertIn(self.favoriter.nickname or self.favoriter.username, message)
        self.assertIn('收藏了你的文章', message)

    def test_notification_target_points_to_article(self):
        """测试通知的目标指向正确的文章"""
        ArticleFavorite.objects.create(
            article=self.article,
            user=self.favoriter
        )

        notification = Notification.objects.get(
            recipient=self.author,
            notification_type=NotificationType.ARTICLE_FAVORITE
        )

        self.assertIsNotNone(notification.target)
        self.assertEqual(notification.target, self.article)

    def test_notification_get_target_url(self):
        """测试通知可以获取正确的目标URL"""
        ArticleFavorite.objects.create(
            article=self.article,
            user=self.favoriter
        )

        notification = Notification.objects.get(
            recipient=self.author,
            notification_type=NotificationType.ARTICLE_FAVORITE
        )

        url = notification.get_target_url()
        self.assertIsNotNone(url)
        self.assertIn(str(self.article.id), url)


class NotificationListViewPermissionTest(TestCase):
    """测试通知列表页权限控制 - 只能看自己的通知"""

    def setUp(self):
        """设置测试环境"""
        self.category = Category.objects.create(
            name='Test Category',
            slug='test-category'
        )

        self.user1 = BlogUser.objects.create_user(
            username='user1',
            email='user1@example.com',
            password='password'
        )

        self.user2 = BlogUser.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='password'
        )

        self.article = Article.objects.create(
            title='Test Article',
            body='Test content',
            author=self.user1,
            category=self.category,
            status='p',
            type='a'
        )

        ArticleReaction.objects.create(
            article=self.article,
            user=self.user2,
            reaction_type='👍'
        )

        self.client = Client()

    def test_unauthenticated_user_cannot_access_notification_list(self):
        """测试未登录用户不能访问通知列表"""
        response = self.client.get(reverse('notifications:list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_user_can_only_see_own_notifications(self):
        """测试用户只能看到自己的通知"""
        self.client.login(username='user2', password='password')
        response = self.client.get(reverse('notifications:list'))
        self.assertEqual(response.status_code, 200)

        notifications = response.context['notifications']
        self.assertEqual(len(notifications), 0)

        self.client.logout()

        self.client.login(username='user1', password='password')
        response = self.client.get(reverse('notifications:list'))
        self.assertEqual(response.status_code, 200)

        notifications = response.context['notifications']
        self.assertEqual(len(notifications), 1)

    def test_user_cannot_mark_others_notification_as_read(self):
        """测试用户不能标记他人的通知为已读"""
        notification = Notification.objects.filter(recipient=self.user1).first()
        self.assertIsNotNone(notification)
        self.assertFalse(notification.read)

        self.client.login(username='user2', password='password')
        response = self.client.post(
            reverse('notifications:mark_read', args=[notification.id]),
            data={}
        )
        self.assertEqual(response.status_code, 404)

        notification.refresh_from_db()
        self.assertFalse(notification.read)

    def test_user_can_mark_own_notification_as_read(self):
        """测试用户可以标记自己的通知为已读"""
        notification = Notification.objects.filter(recipient=self.user1).first()
        self.assertFalse(notification.read)

        self.client.login(username='user1', password='password')
        response = self.client.post(
            reverse('notifications:mark_read', args=[notification.id]),
            data={}
        )
        self.assertEqual(response.status_code, 302)

        notification.refresh_from_db()
        self.assertTrue(notification.read)

    def test_user_cannot_delete_others_notification(self):
        """测试用户不能删除他人的通知"""
        notification = Notification.objects.filter(recipient=self.user1).first()
        notification_id = notification.id

        self.client.login(username='user2', password='password')
        response = self.client.post(
            reverse('notifications:delete', args=[notification_id]),
            data={}
        )
        self.assertEqual(response.status_code, 404)

        self.assertTrue(Notification.objects.filter(id=notification_id).exists())

    def test_user_can_delete_own_notification(self):
        """测试用户可以删除自己的通知"""
        notification = Notification.objects.filter(recipient=self.user1).first()
        notification_id = notification.id

        self.client.login(username='user1', password='password')
        response = self.client.post(
            reverse('notifications:delete', args=[notification_id]),
            data={}
        )
        self.assertEqual(response.status_code, 302)

        self.assertFalse(Notification.objects.filter(id=notification_id).exists())


class NotificationMarkAllReadTest(TestCase):
    """测试全部已读功能"""

    def setUp(self):
        """设置测试环境"""
        self.category = Category.objects.create(
            name='Test Category',
            slug='test-category'
        )

        self.author = BlogUser.objects.create_user(
            username='author',
            email='author@example.com',
            password='password'
        )

        self.user1 = BlogUser.objects.create_user(
            username='user1',
            email='user1@example.com',
            password='password'
        )

        self.user2 = BlogUser.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='password'
        )

        self.article = Article.objects.create(
            title='Test Article',
            body='Test content',
            author=self.author,
            category=self.category,
            status='p',
            type='a'
        )

        ArticleReaction.objects.create(
            article=self.article,
            user=self.user1,
            reaction_type='👍'
        )
        ArticleFavorite.objects.create(
            article=self.article,
            user=self.user2
        )

        self.client = Client()

    def test_mark_all_as_read(self):
        """测试全部已读功能"""
        unread_count = Notification.objects.filter(
            recipient=self.author,
            read=False
        ).count()
        self.assertEqual(unread_count, 2)

        self.client.login(username='author', password='password')
        response = self.client.post(
            reverse('notifications:mark_all_read'),
            data={}
        )
        self.assertEqual(response.status_code, 302)

        unread_count = Notification.objects.filter(
            recipient=self.author,
            read=False
        ).count()
        self.assertEqual(unread_count, 0)
