from django.conf import settings
from django.db import models
from django.utils.timezone import now
from django.utils.translation import gettext_lazy as _

from blog.models import Article


# Create your models here.

class Comment(models.Model):
    body = models.TextField('正文', max_length=300)
    creation_time = models.DateTimeField(_('creation time'), default=now)
    last_modify_time = models.DateTimeField(_('last modify time'), default=now)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('author'),
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        help_text=_('登录用户的评论作者'))
    nickname = models.CharField(
        _('昵称'),
        max_length=100,
        blank=True,
        null=True,
        help_text=_('匿名评论者的昵称'))
    email = models.EmailField(
        _('邮箱'),
        blank=True,
        null=True,
        help_text=_('匿名评论者的邮箱'))
    ip_address = models.GenericIPAddressField(
        _('IP地址'),
        blank=True,
        null=True,
        help_text=_('评论者的IP地址'))
    article = models.ForeignKey(
        Article,
        verbose_name=_('article'),
        on_delete=models.CASCADE)
    parent_comment = models.ForeignKey(
        'self',
        verbose_name=_('parent comment'),
        blank=True,
        null=True,
        on_delete=models.CASCADE)
    is_enable = models.BooleanField(_('enable'),
                                    default=False, blank=False, null=False)

    class Meta:
        ordering = ['-id']
        verbose_name = _('comment')
        verbose_name_plural = verbose_name
        get_latest_by = 'id'
        indexes = [
            # 优化评论列表查询：article + parent_comment + is_enable组合索引
            models.Index(fields=['article', 'parent_comment', 'is_enable'], name='idx_art_parent_enable'),
            # 优化侧边栏评论查询：is_enable + id组合索引
            models.Index(fields=['is_enable', '-id'], name='idx_enable_id'),
        ]

    def get_author_name(self):
        if self.author:
            return self.author.nickname or self.author.username
        return self.nickname or _('匿名用户')

    def __str__(self):
        return f'{self.get_author_name()}: {self.body[:50]}'

    def get_reactions_summary(self, user=None):
        """
        获取评论的 reactions 统计信息
        返回格式: {
            '👍': {
                'count': 5,
                'has_reacted': True,
                'users': ['Alice', 'Bob', 'Charlie']
            },
            '❤️': {'count': 3, 'has_reacted': False, 'users': [...]},
            ...
        }
        """
        from django.db.models import Count

        reactions = CommentReaction.objects.filter(
            comment=self
        ).values('reaction_type').annotate(count=Count('id'))

        result = {}
        for reaction in reactions:
            emoji = reaction['reaction_type']

            reaction_users = CommentReaction.objects.filter(
                comment=self,
                reaction_type=emoji
            ).select_related('user')[:10]

            user_names = [r.user.nickname or r.user.username for r in reaction_users]

            result[emoji] = {
                'count': reaction['count'],
                'has_reacted': False,
                'users': user_names
            }

            if user and user.is_authenticated:
                result[emoji]['has_reacted'] = CommentReaction.objects.filter(
                    comment=self,
                    user=user,
                    reaction_type=emoji
                ).exists()

        return result


class SpamKeyword(models.Model):
    keyword = models.CharField(
        _('关键词'),
        max_length=100,
        unique=True,
        help_text=_('垃圾评论关键词，包含这些关键词的评论将被拦截'))
    is_active = models.BooleanField(
        _('是否启用'),
        default=True,
        help_text=_('是否启用该关键词过滤'))
    creation_time = models.DateTimeField(_('创建时间'), default=now)

    class Meta:
        verbose_name = _('垃圾关键词')
        verbose_name_plural = _('垃圾关键词')
        ordering = ['-creation_time']

    def __str__(self):
        return self.keyword


class BlockedIP(models.Model):
    ip_address = models.GenericIPAddressField(
        _('IP地址'),
        unique=True,
        help_text=_('被拉黑的IP地址，来自该IP的评论将被拦截'))
    reason = models.TextField(
        _('拉黑原因'),
        blank=True,
        null=True,
        help_text=_('拉黑该IP的原因'))
    creation_time = models.DateTimeField(_('创建时间'), default=now)
    expire_time = models.DateTimeField(
        _('过期时间'),
        blank=True,
        null=True,
        help_text=_('拉黑过期时间，为空表示永久拉黑'))

    class Meta:
        verbose_name = _('拉黑IP')
        verbose_name_plural = _('拉黑IP')
        ordering = ['-creation_time']

    def __str__(self):
        return self.ip_address


class BlockedEmail(models.Model):
    email = models.EmailField(
        _('邮箱'),
        unique=True,
        help_text=_('被拉黑的邮箱，使用该邮箱的评论将被拦截'))
    reason = models.TextField(
        _('拉黑原因'),
        blank=True,
        null=True,
        help_text=_('拉黑该邮箱的原因'))
    creation_time = models.DateTimeField(_('创建时间'), default=now)
    expire_time = models.DateTimeField(
        _('过期时间'),
        blank=True,
        null=True,
        help_text=_('拉黑过期时间，为空表示永久拉黑'))

    class Meta:
        verbose_name = _('拉黑邮箱')
        verbose_name_plural = _('拉黑邮箱')
        ordering = ['-creation_time']

    def __str__(self):
        return self.email


class CommentSpamLog(models.Model):
    SPAM_TYPE_CHOICES = [
        ('rate_limit', _('限流拦截')),
        ('keyword', _('关键词拦截')),
        ('duplicate', _('重复内容拦截')),
        ('blocked_ip', _('拉黑IP拦截')),
        ('blocked_email', _('拉黑邮箱拦截')),
    ]

    STATUS_CHOICES = [
        ('blocked', _('已拦截')),
        ('released', _('已放行')),
        ('blocked_permanently', _('已永久拉黑')),
    ]

    body = models.TextField(_('评论内容'), max_length=300)
    nickname = models.CharField(
        _('昵称'),
        max_length=100,
        blank=True,
        null=True)
    email = models.EmailField(
        _('邮箱'),
        blank=True,
        null=True)
    ip_address = models.GenericIPAddressField(
        _('IP地址'),
        blank=True,
        null=True)
    article = models.ForeignKey(
        Article,
        verbose_name=_('文章'),
        on_delete=models.SET_NULL,
        blank=True,
        null=True)
    spam_type = models.CharField(
        _('拦截类型'),
        max_length=50,
        choices=SPAM_TYPE_CHOICES)
    spam_reason = models.TextField(
        _('拦截原因'),
        blank=True,
        null=True)
    status = models.CharField(
        _('状态'),
        max_length=50,
        choices=STATUS_CHOICES,
        default='blocked')
    creation_time = models.DateTimeField(_('创建时间'), default=now)
    processed_time = models.DateTimeField(
        _('处理时间'),
        blank=True,
        null=True)
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('处理人'),
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='processed_spam_logs')

    class Meta:
        verbose_name = _('垃圾评论拦截记录')
        verbose_name_plural = _('垃圾评论拦截记录')
        ordering = ['-creation_time']
        indexes = [
            models.Index(fields=['-creation_time'], name='idx_spam_log_created'),
            models.Index(fields=['ip_address'], name='idx_spam_log_ip'),
            models.Index(fields=['email'], name='idx_spam_log_email'),
            models.Index(fields=['status'], name='idx_spam_log_status'),
        ]

    def __str__(self):
        return f'{self.get_spam_type_display()} - {self.ip_address or self.email or "未知"}'


class CommentReaction(models.Model):
    """
    评论的 Emoji 反应/点赞
    """
    REACTION_CHOICES = [
        ('👍', 'thumbs_up'),
        ('👎', 'thumbs_down'),
        ('❤️', 'heart'),
        ('😄', 'laugh'),
        ('🎉', 'hooray'),
        ('😕', 'confused'),
        ('🚀', 'rocket'),
        ('👀', 'eyes'),
    ]

    comment = models.ForeignKey(
        Comment,
        verbose_name=_('comment'),
        on_delete=models.CASCADE,
        related_name='reactions'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('user'),
        on_delete=models.CASCADE
    )
    reaction_type = models.CharField(
        _('reaction type'),
        max_length=10,
        choices=REACTION_CHOICES
    )
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)

    class Meta:
        verbose_name = _('comment reaction')
        verbose_name_plural = _('comment reactions')
        # 每个用户对同一评论的同一种 emoji 只能点一次
        unique_together = ['comment', 'user', 'reaction_type']
        indexes = [
            models.Index(fields=['comment', 'reaction_type'], name='idx_comment_reaction'),
        ]

    def __str__(self):
        return f'{self.user.username} - {self.reaction_type} on comment {self.comment.id}'
