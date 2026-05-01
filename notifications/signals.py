import logging

from django.contrib.contenttypes.models import ContentType
from django.db.models.signals import post_save
from django.dispatch import receiver

from blog.models import Article, ArticleReaction, ArticleFavorite
from comments.models import Comment, CommentReaction
from .models import Notification, NotificationType

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Comment)
def create_comment_reply_notification(sender, instance, created, **kwargs):
    if not created:
        return

    if not instance.is_enable:
        return

    if instance.parent_comment:
        parent_comment = instance.parent_comment
        recipient = parent_comment.author
        actor = instance.author

        if recipient and actor and recipient != actor:
            try:
                Notification.objects.create(
                    recipient=recipient,
                    actor=actor,
                    notification_type=NotificationType.COMMENT_REPLY,
                    target_content_type=ContentType.objects.get_for_model(Comment),
                    target_object_id=parent_comment.id,
                    action_object_content_type=ContentType.objects.get_for_model(Comment),
                    action_object_object_id=instance.id,
                )
                logger.info(f'Created comment reply notification: {actor} -> {recipient}')
            except Exception as e:
                logger.error(f'Failed to create comment reply notification: {e}')


@receiver(post_save, sender=CommentReaction)
def create_comment_reaction_notification(sender, instance, created, **kwargs):
    if not created:
        return

    comment = instance.comment
    recipient = comment.author
    actor = instance.user

    if recipient and actor and recipient != actor:
        try:
            existing = Notification.objects.filter(
                recipient=recipient,
                actor=actor,
                notification_type=NotificationType.COMMENT_REACTION,
                target_content_type=ContentType.objects.get_for_model(Comment),
                target_object_id=comment.id,
                read=False
            ).first()

            if not existing:
                Notification.objects.create(
                    recipient=recipient,
                    actor=actor,
                    notification_type=NotificationType.COMMENT_REACTION,
                    target_content_type=ContentType.objects.get_for_model(Comment),
                    target_object_id=comment.id,
                    action_object_content_type=ContentType.objects.get_for_model(CommentReaction),
                    action_object_object_id=instance.id,
                )
                logger.info(f'Created comment reaction notification: {actor} -> {recipient}')
        except Exception as e:
            logger.error(f'Failed to create comment reaction notification: {e}')


@receiver(post_save, sender=ArticleReaction)
def create_article_reaction_notification(sender, instance, created, **kwargs):
    if not created:
        return

    article = instance.article
    recipient = article.author
    actor = instance.user

    if recipient and actor and recipient != actor:
        try:
            existing = Notification.objects.filter(
                recipient=recipient,
                actor=actor,
                notification_type=NotificationType.ARTICLE_REACTION,
                target_content_type=ContentType.objects.get_for_model(Article),
                target_object_id=article.id,
                read=False
            ).first()

            if not existing:
                Notification.objects.create(
                    recipient=recipient,
                    actor=actor,
                    notification_type=NotificationType.ARTICLE_REACTION,
                    target_content_type=ContentType.objects.get_for_model(Article),
                    target_object_id=article.id,
                    action_object_content_type=ContentType.objects.get_for_model(ArticleReaction),
                    action_object_object_id=instance.id,
                )
                logger.info(f'Created article reaction notification: {actor} -> {recipient}')
        except Exception as e:
            logger.error(f'Failed to create article reaction notification: {e}')


@receiver(post_save, sender=ArticleFavorite)
def create_article_favorite_notification(sender, instance, created, **kwargs):
    if not created:
        return

    article = instance.article
    recipient = article.author
    actor = instance.user

    if recipient and actor and recipient != actor:
        try:
            existing = Notification.objects.filter(
                recipient=recipient,
                actor=actor,
                notification_type=NotificationType.ARTICLE_FAVORITE,
                target_content_type=ContentType.objects.get_for_model(Article),
                target_object_id=article.id,
                read=False
            ).first()

            if not existing:
                Notification.objects.create(
                    recipient=recipient,
                    actor=actor,
                    notification_type=NotificationType.ARTICLE_FAVORITE,
                    target_content_type=ContentType.objects.get_for_model(Article),
                    target_object_id=article.id,
                    action_object_content_type=ContentType.objects.get_for_model(ArticleFavorite),
                    action_object_object_id=instance.id,
                )
                logger.info(f'Created article favorite notification: {actor} -> {recipient}')
        except Exception as e:
            logger.error(f'Failed to create article favorite notification: {e}')
