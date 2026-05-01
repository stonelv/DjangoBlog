import hashlib
import logging
from datetime import timedelta

from django.core.cache import cache
from django.utils.timezone import now
from django.utils.translation import gettext_lazy as _

from .models import BlockedEmail, BlockedIP, CommentSpamLog, SpamKeyword

logger = logging.getLogger(__name__)


class AntiSpamService:
    RATE_LIMIT_IP_KEY = 'anti_spam:ip:{ip}'
    RATE_LIMIT_EMAIL_KEY = 'anti_spam:email:{email}'
    DUPLICATE_CONTENT_KEY = 'anti_spam:content:{hash}'

    RATE_LIMIT_IP_MAX = 5
    RATE_LIMIT_EMAIL_MAX = 3
    RATE_LIMIT_WINDOW = 60

    DUPLICATE_WINDOW = 300

    def __init__(self):
        pass

    def check_blocked_ip(self, ip_address):
        if not ip_address:
            return False, None

        try:
            blocked = BlockedIP.objects.get(ip_address=ip_address)
            if blocked.expire_time and blocked.expire_time < now():
                return False, None
            return True, _('您的IP地址已被限制评论')
        except BlockedIP.DoesNotExist:
            return False, None

    def check_blocked_email(self, email):
        if not email:
            return False, None

        try:
            blocked = BlockedEmail.objects.get(email=email)
            if blocked.expire_time and blocked.expire_time < now():
                return False, None
            return True, _('您的邮箱已被限制评论')
        except BlockedEmail.DoesNotExist:
            return False, None

    def check_rate_limit(self, ip_address=None, email=None):
        if ip_address:
            ip_key = self.RATE_LIMIT_IP_KEY.format(ip=ip_address)
            ip_count = cache.get(ip_key, 0)
            if ip_count >= self.RATE_LIMIT_IP_MAX:
                return True, _('您的评论过于频繁，请稍后再试')
            cache.set(ip_key, ip_count + 1, self.RATE_LIMIT_WINDOW)

        if email:
            email_key = self.RATE_LIMIT_EMAIL_KEY.format(email=email)
            email_count = cache.get(email_key, 0)
            if email_count >= self.RATE_LIMIT_EMAIL_MAX:
                return True, _('您的邮箱评论过于频繁，请稍后再试')
            cache.set(email_key, email_count + 1, self.RATE_LIMIT_WINDOW)

        return False, None

    def check_keywords(self, content):
        if not content:
            return False, None

        active_keywords = SpamKeyword.objects.filter(is_active=True)
        for keyword in active_keywords:
            if keyword.keyword.lower() in content.lower():
                return True, _('评论内容包含违规关键词')

        return False, None

    def check_duplicate_content(self, content, ip_address=None, email=None):
        if not content:
            return False, None

        content_hash = hashlib.md5(content.encode('utf-8')).hexdigest()
        duplicate_key = self.DUPLICATE_CONTENT_KEY.format(hash=content_hash)

        existing = cache.get(duplicate_key)
        if existing:
            if (ip_address and existing.get('ip') == ip_address) or \
               (email and existing.get('email') == email):
                return True, _('您已提交过相同内容的评论，请稍后再试')

        cache.set(duplicate_key, {
            'ip': ip_address,
            'email': email,
            'time': now().isoformat()
        }, self.DUPLICATE_WINDOW)

        return False, None

    def check_all(self, content, ip_address=None, email=None, nickname=None, article=None):
        checks = [
            ('blocked_ip', lambda: self.check_blocked_ip(ip_address)),
            ('blocked_email', lambda: self.check_blocked_email(email)),
            ('rate_limit', lambda: self.check_rate_limit(ip_address, email)),
            ('keyword', lambda: self.check_keywords(content)),
            ('duplicate', lambda: self.check_duplicate_content(content, ip_address, email)),
        ]

        for spam_type, check_func in checks:
            is_spam, reason = check_func()
            if is_spam:
                self.log_spam(
                    body=content,
                    nickname=nickname,
                    email=email,
                    ip_address=ip_address,
                    article=article,
                    spam_type=spam_type,
                    spam_reason=str(reason) if reason else None
                )
                return True, reason

        return False, None

    def log_spam(self, body, nickname=None, email=None, ip_address=None,
                 article=None, spam_type='unknown', spam_reason=None):
        try:
            spam_log = CommentSpamLog.objects.create(
                body=body,
                nickname=nickname,
                email=email,
                ip_address=ip_address,
                article=article,
                spam_type=spam_type,
                spam_reason=spam_reason,
                status='blocked'
            )
            logger.info(f'Spam comment logged: {spam_log}')
            return spam_log
        except Exception as e:
            logger.error(f'Failed to log spam: {e}')
            return None

    def release_spam(self, spam_log_id, admin_user):
        try:
            spam_log = CommentSpamLog.objects.get(id=spam_log_id)
            spam_log.status = 'released'
            spam_log.processed_time = now()
            spam_log.processed_by = admin_user
            spam_log.save()
            logger.info(f'Spam log {spam_log_id} released by {admin_user}')
            return True, spam_log
        except CommentSpamLog.DoesNotExist:
            return False, _('拦截记录不存在')

    def block_ip_from_spam(self, spam_log_id, admin_user, reason=None, duration_days=None):
        try:
            spam_log = CommentSpamLog.objects.get(id=spam_log_id)
            if not spam_log.ip_address:
                return False, _('该拦截记录没有IP地址')

            expire_time = None
            if duration_days:
                expire_time = now() + timedelta(days=duration_days)

            BlockedIP.objects.update_or_create(
                ip_address=spam_log.ip_address,
                defaults={
                    'reason': reason or _('从垃圾评论拦截记录拉黑'),
                    'expire_time': expire_time
                }
            )

            spam_log.status = 'blocked_permanently'
            spam_log.processed_time = now()
            spam_log.processed_by = admin_user
            spam_log.save()

            logger.info(f'IP {spam_log.ip_address} blocked by {admin_user}')
            return True, None
        except CommentSpamLog.DoesNotExist:
            return False, _('拦截记录不存在')

    def block_email_from_spam(self, spam_log_id, admin_user, reason=None, duration_days=None):
        try:
            spam_log = CommentSpamLog.objects.get(id=spam_log_id)
            if not spam_log.email:
                return False, _('该拦截记录没有邮箱地址')

            expire_time = None
            if duration_days:
                expire_time = now() + timedelta(days=duration_days)

            BlockedEmail.objects.update_or_create(
                email=spam_log.email,
                defaults={
                    'reason': reason or _('从垃圾评论拦截记录拉黑'),
                    'expire_time': expire_time
                }
            )

            spam_log.status = 'blocked_permanently'
            spam_log.processed_time = now()
            spam_log.processed_by = admin_user
            spam_log.save()

            logger.info(f'Email {spam_log.email} blocked by {admin_user}')
            return True, None
        except CommentSpamLog.DoesNotExist:
            return False, _('拦截记录不存在')


anti_spam_service = AntiSpamService()
