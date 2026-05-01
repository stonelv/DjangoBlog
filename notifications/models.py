from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class NotificationType(models.TextChoices):
    COMMENT_REPLY = ('comment_reply', _('Comment Reply'))
    COMMENT_REACTION = ('comment_reaction', _('Comment Reaction'))
    ARTICLE_REACTION = ('article_reaction', _('Article Reaction'))
    ARTICLE_FAVORITE = ('article_favorite', _('Article Favorite'))


class Notification(models.Model):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('recipient'),
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('actor'),
        on_delete=models.CASCADE,
        related_name='sent_notifications',
        blank=True,
        null=True
    )
    notification_type = models.CharField(
        _('notification type'),
        max_length=30,
        choices=NotificationType.choices
    )
    read = models.BooleanField(_('read'), default=False)
    timestamp = models.DateTimeField(_('timestamp'), default=timezone.now)

    target_content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        related_name='notify_target',
        blank=True,
        null=True
    )
    target_object_id = models.PositiveIntegerField(blank=True, null=True)
    target = GenericForeignKey('target_content_type', 'target_object_id')

    action_object_content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        related_name='notify_action',
        blank=True,
        null=True
    )
    action_object_object_id = models.PositiveIntegerField(blank=True, null=True)
    action_object = GenericForeignKey('action_object_content_type', 'action_object_object_id')

    class Meta:
        verbose_name = _('notification')
        verbose_name_plural = _('notifications')
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['recipient', '-timestamp']),
            models.Index(fields=['recipient', 'read', '-timestamp']),
        ]

    def __str__(self):
        return f'{self.actor} {self.notification_type} -> {self.recipient}'

    def mark_as_read(self):
        if not self.read:
            self.read = True
            self.save(update_fields=['read'])

    def get_notification_message(self):
        if self.notification_type == NotificationType.COMMENT_REPLY:
            if self.actor:
                return _('%(actor)s 回复了你的评论') % {'actor': self.actor.nickname or self.actor.username}
            return _('有人回复了你的评论')
        elif self.notification_type == NotificationType.COMMENT_REACTION:
            if self.actor:
                return _('%(actor)s 点赞了你的评论') % {'actor': self.actor.nickname or self.actor.username}
            return _('有人点赞了你的评论')
        elif self.notification_type == NotificationType.ARTICLE_REACTION:
            if self.actor:
                return _('%(actor)s 点赞了你的文章') % {'actor': self.actor.nickname or self.actor.username}
            return _('有人点赞了你的文章')
        elif self.notification_type == NotificationType.ARTICLE_FAVORITE:
            if self.actor:
                return _('%(actor)s 收藏了你的文章') % {'actor': self.actor.nickname or self.actor.username}
            return _('有人收藏了你的文章')
        return _('你有一条新通知')

    def get_target_url(self):
        if self.target:
            if hasattr(self.target, 'get_absolute_url'):
                return self.target.get_absolute_url()
        return None
