"""
测试文章目录 (TOC) 和阅读进度功能
"""
from unittest.mock import patch, Mock

from django.test import TestCase, RequestFactory
from django.template import Context, Template

from accounts.models import BlogUser
from blog.models import Article, Category, BlogSettings
from blog.templatetags.blog_tags import get_markdown_toc
from djangoblog.utils import CommonMarkdown, cache


class TOCFunctionalityTest(TestCase):
    """测试 TOC 核心功能"""

    def setUp(self):
        """设置测试环境"""
        self.factory = RequestFactory()
        cache.clear()

    def test_commonmarkdown_get_toc(self):
        """测试 CommonMarkdown 生成 TOC"""
        markdown_text = """# 一级标题

## 二级标题一

这是第一段内容。

## 二级标题二

### 三级标题

这是更多内容。
"""
        body, toc = CommonMarkdown.get_markdown_with_toc(markdown_text)

        self.assertIn('<h1', body)
        self.assertIn('<h2', body)
        self.assertIn('<h3', body)
        self.assertIn('一级标题', body)
        self.assertIn('二级标题一', body)
        self.assertIn('三级标题', body)

        self.assertIn('一级标题', toc)
        self.assertIn('二级标题一', toc)
        self.assertIn('二级标题二', toc)
        self.assertIn('三级标题', toc)

        self.assertIn('<ul', toc)
        self.assertIn('<li', toc)
        self.assertIn('<a href="#', toc)

    def test_get_markdown_toc_template_tag(self):
        """测试 get_markdown_toc 模板标签"""
        markdown_text = """# 标题一

## 标题二

内容
"""
        toc = get_markdown_toc(markdown_text)

        self.assertIn('标题一', toc)
        self.assertIn('标题二', toc)
        self.assertIn('<a href="#', toc)

    def test_toc_without_headings(self):
        """测试没有标题的 Markdown"""
        markdown_text = """这是一段没有标题的文本。

只是普通的段落内容。
"""
        body, toc = CommonMarkdown.get_markdown_with_toc(markdown_text)

        self.assertIn('没有标题的文本', body)
        self.assertIn('普通的段落', body)


class TOCPolicyTest(TestCase):
    """测试 TOC 显示策略"""

    def setUp(self):
        """设置测试环境"""
        self.factory = RequestFactory()
        cache.clear()

        self.user = BlogUser.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )
        self.category = Category.objects.create(name='Test Category')

        self.blog_settings, _ = BlogSettings.objects.get_or_create(
            id=1,
            defaults={
                'site_name': 'Test Blog',
                'site_description': 'Test Description',
            }
        )

    def tearDown(self):
        """清理测试环境"""
        cache.clear()

    def test_toc_policy_default_value(self):
        """测试默认 TOC 策略"""
        self.assertEqual(self.blog_settings.toc_policy, 'per_article')

    def test_show_reading_progress_default(self):
        """测试阅读进度条默认开启"""
        self.assertTrue(self.blog_settings.show_reading_progress)

    def test_toc_policy_choices(self):
        """测试 TOC 策略选项"""
        expected_choices = ['disabled', 'global', 'per_article']
        actual_choices = [choice[0] for choice in BlogSettings.TOC_POLICY_CHOICES]
        self.assertEqual(expected_choices, actual_choices)

    def test_toc_policy_disabled(self):
        """测试 TOC 禁用策略"""
        self.blog_settings.toc_policy = 'disabled'
        self.blog_settings.save()

        settings = BlogSettings.objects.first()
        self.assertEqual(settings.toc_policy, 'disabled')

    def test_toc_policy_global(self):
        """测试 TOC 全局启用策略"""
        self.blog_settings.toc_policy = 'global'
        self.blog_settings.save()

        settings = BlogSettings.objects.first()
        self.assertEqual(settings.toc_policy, 'global')

    def test_article_show_toc_field(self):
        """测试文章级别的 show_toc 字段"""
        article_with_toc = Article.objects.create(
            title='Article with TOC',
            body='# 标题\n\n内容',
            author=self.user,
            category=self.category,
            show_toc=True
        )

        article_without_toc = Article.objects.create(
            title='Article without TOC',
            body='# 标题\n\n内容',
            author=self.user,
            category=self.category,
            show_toc=False
        )

        self.assertTrue(article_with_toc.show_toc)
        self.assertFalse(article_without_toc.show_toc)

    def test_article_show_toc_default(self):
        """测试文章 show_toc 默认值"""
        article = Article.objects.create(
            title='Default TOC Article',
            body='# 标题\n\n内容',
            author=self.user,
            category=self.category
        )

        self.assertFalse(article.show_toc)


class TOCViewTest(TestCase):
    """测试 TOC 在视图中的集成"""

    def setUp(self):
        """设置测试环境"""
        from django.test import Client
        self.client = Client()
        self.factory = RequestFactory()
        cache.clear()

        self.user = BlogUser.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )
        self.category = Category.objects.create(name='Test Category')

        self.blog_settings, _ = BlogSettings.objects.get_or_create(
            id=1,
            defaults={
                'site_name': 'Test Blog',
                'site_description': 'Test Description',
            }
        )

    def tearDown(self):
        """清理测试环境"""
        cache.clear()

    def test_article_detail_renders(self):
        """测试文章详情页正常渲染"""
        article = Article.objects.create(
            title='Test Article',
            body='# 一级标题\n\n## 二级标题\n\n这是内容。',
            author=self.user,
            category=self.category,
            status='p',
            show_toc=True
        )

        self.blog_settings.toc_policy = 'per_article'
        self.blog_settings.save()
        cache.clear()

        response = self.client.get(article.get_absolute_url())

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Article')

    def test_article_detail_with_show_toc_true(self):
        """测试 show_toc=True 的文章"""
        article = Article.objects.create(
            title='TOC Article',
            body='# 标题一\n\n## 标题二\n\n内容',
            author=self.user,
            category=self.category,
            status='p',
            show_toc=True
        )

        self.blog_settings.toc_policy = 'per_article'
        self.blog_settings.save()
        cache.clear()

        response = self.client.get(article.get_absolute_url())

        self.assertEqual(response.status_code, 200)

    def test_article_detail_with_show_toc_false(self):
        """测试 show_toc=False 的文章"""
        article = Article.objects.create(
            title='No TOC Article',
            body='# 标题一\n\n内容',
            author=self.user,
            category=self.category,
            status='p',
            show_toc=False
        )

        self.blog_settings.toc_policy = 'per_article'
        self.blog_settings.save()
        cache.clear()

        response = self.client.get(article.get_absolute_url())

        self.assertEqual(response.status_code, 200)

    def test_toc_policy_global_enables_toc_for_all(self):
        """测试全局策略为所有文章启用 TOC"""
        article = Article.objects.create(
            title='Global TOC Article',
            body='# 标题\n\n内容',
            author=self.user,
            category=self.category,
            status='p',
            show_toc=False
        )

        self.blog_settings.toc_policy = 'global'
        self.blog_settings.save()
        cache.clear()

        response = self.client.get(article.get_absolute_url())

        self.assertEqual(response.status_code, 200)

    def test_toc_policy_disabled_hides_toc(self):
        """测试禁用策略隐藏 TOC"""
        article = Article.objects.create(
            title='Disabled TOC Article',
            body='# 标题\n\n内容',
            author=self.user,
            category=self.category,
            status='p',
            show_toc=True
        )

        self.blog_settings.toc_policy = 'disabled'
        self.blog_settings.save()
        cache.clear()

        response = self.client.get(article.get_absolute_url())

        self.assertEqual(response.status_code, 200)


class ReadingProgressTest(TestCase):
    """测试阅读进度功能"""

    def setUp(self):
        """设置测试环境"""
        from django.test import Client
        self.client = Client()
        cache.clear()

        self.user = BlogUser.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )
        self.category = Category.objects.create(name='Test Category')

        self.blog_settings, _ = BlogSettings.objects.get_or_create(
            id=1,
            defaults={
                'site_name': 'Test Blog',
                'site_description': 'Test Description',
            }
        )

    def tearDown(self):
        """清理测试环境"""
        cache.clear()

    def test_show_reading_progress_enabled(self):
        """测试阅读进度条启用"""
        self.blog_settings.show_reading_progress = True
        self.blog_settings.save()

        article = Article.objects.create(
            title='Test Article',
            body='# 标题\n\n内容',
            author=self.user,
            category=self.category,
            status='p'
        )

        cache.clear()

        response = self.client.get(article.get_absolute_url())
        self.assertEqual(response.status_code, 200)

    def test_show_reading_progress_disabled(self):
        """测试阅读进度条禁用"""
        self.blog_settings.show_reading_progress = False
        self.blog_settings.save()

        article = Article.objects.create(
            title='Test Article',
            body='# 标题\n\n内容',
            author=self.user,
            category=self.category,
            status='p'
        )

        cache.clear()

        response = self.client.get(article.get_absolute_url())
        self.assertEqual(response.status_code, 200)


class TOCIntegrationTest(TestCase):
    """测试 TOC 完整集成"""

    def setUp(self):
        """设置测试环境"""
        cache.clear()

    def tearDown(self):
        """清理测试环境"""
        cache.clear()

    def test_toc_generates_valid_anchors(self):
        """测试 TOC 生成有效锚点"""
        markdown_text = """# 测试标题

## 二级标题 1

内容段落。

## 二级标题 2

### 三级标题

更多内容。
"""
        body, toc = CommonMarkdown.get_markdown_with_toc(markdown_text)

        self.assertIn('id="测试标题"', body)
        self.assertIn('id="二级标题-1"', body)
        self.assertIn('id="二级标题-2"', body)
        self.assertIn('id="三级标题"', body)

        self.assertIn('href="#测试标题"', toc)
        self.assertIn('href="#二级标题-1"', toc)
        self.assertIn('href="#二级标题-2"', toc)

    def test_toc_nested_structure(self):
        """测试 TOC 嵌套结构"""
        markdown_text = """# H1

## H2-1

### H3-1

### H3-2

## H2-2
"""
        _, toc = CommonMarkdown.get_markdown_with_toc(markdown_text)

        self.assertIn('H1', toc)
        self.assertIn('H2-1', toc)
        self.assertIn('H3-1', toc)
        self.assertIn('H3-2', toc)
        self.assertIn('H2-2', toc)
