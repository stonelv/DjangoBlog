from django.contrib import admin, messages
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .anti_spam import anti_spam_service
from .models import (
    BlockedEmail, BlockedIP, Comment, CommentReaction, CommentSpamLog,
    SpamKeyword,
)


def disable_commentstatus(modeladmin, request, queryset):
    queryset.update(is_enable=False)


def enable_commentstatus(modeladmin, request, queryset):
    queryset.update(is_enable=True)


disable_commentstatus.short_description = _('Disable comments')
enable_commentstatus.short_description = _('Enable comments')


class CommentAdmin(admin.ModelAdmin):
    list_per_page = 20
    list_display = (
        'id',
        'body',
        'author_info',
        'link_to_article',
        'is_enable',
        'creation_time')
    list_display_links = ('id', 'body', 'is_enable')
    list_filter = ('is_enable', 'creation_time')
    exclude = ('creation_time', 'last_modify_time')
    actions = [disable_commentstatus, enable_commentstatus]
    raw_id_fields = ('author', 'article', 'parent_comment')
    search_fields = ('body', 'nickname', 'email', 'ip_address')
    readonly_fields = ('ip_address',)

    def author_info(self, obj):
        if obj.author:
            info = (obj.author._meta.app_label, obj.author._meta.model_name)
            link = reverse('admin:%s_%s_change' % info, args=(obj.author.id,))
            return format_html(
                u'<a href="%s">%s</a>' %
                (link, obj.author.nickname if obj.author.nickname else obj.author.email))
        elif obj.nickname:
            return format_html(
                u'%s <br><small>%s</small><br><small>IP: %s</small>' %
                (obj.nickname, obj.email or '', obj.ip_address or ''))
        return _('匿名用户')

    author_info.short_description = _('作者')

    def link_to_article(self, obj):
        info = (obj.article._meta.app_label, obj.article._meta.model_name)
        link = reverse('admin:%s_%s_change' % info, args=(obj.article.id,))
        return format_html(
            u'<a href="%s">%s</a>' % (link, obj.article.title))

    link_to_article.short_description = _('Article')


class CommentReactionAdmin(admin.ModelAdmin):
    list_display = ('id', 'reaction_type', 'link_to_comment', 'link_to_user', 'created_at')
    list_display_links = ('id', 'reaction_type')
    list_filter = ('reaction_type', 'created_at')
    raw_id_fields = ('comment', 'user')
    search_fields = ('comment__body', 'user__username')
    date_hierarchy = 'created_at'

    def link_to_comment(self, obj):
        info = (obj.comment._meta.app_label, obj.comment._meta.model_name)
        link = reverse('admin:%s_%s_change' % info, args=(obj.comment.id,))
        return format_html(
            u'<a href="%s">Comment #%s</a>' % (link, obj.comment.id))

    def link_to_user(self, obj):
        info = (obj.user._meta.app_label, obj.user._meta.model_name)
        link = reverse('admin:%s_%s_change' % info, args=(obj.user.id,))
        return format_html(
            u'<a href="%s">%s</a>' %
            (link, obj.user.nickname if obj.user.nickname else obj.user.username))

    link_to_comment.short_description = _('Comment')
    link_to_user.short_description = _('User')


class SpamKeywordAdmin(admin.ModelAdmin):
    list_per_page = 20
    list_display = ('id', 'keyword', 'is_active', 'creation_time')
    list_display_links = ('id', 'keyword')
    list_filter = ('is_active', 'creation_time')
    search_fields = ('keyword',)
    actions = ['activate_keywords', 'deactivate_keywords']

    def activate_keywords(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(
            request,
            _('成功启用 %(count)d 个关键词') % {'count': updated},
            messages.SUCCESS
        )
    activate_keywords.short_description = _('启用选中的关键词')

    def deactivate_keywords(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(
            request,
            _('成功禁用 %(count)d 个关键词') % {'count': updated},
            messages.SUCCESS
        )
    deactivate_keywords.short_description = _('禁用选中的关键词')


class BlockedIPAdmin(admin.ModelAdmin):
    list_per_page = 20
    list_display = ('id', 'ip_address', 'reason', 'expire_time', 'creation_time')
    list_display_links = ('id', 'ip_address')
    list_filter = ('creation_time', 'expire_time')
    search_fields = ('ip_address', 'reason')
    actions = ['unblock_ips']
    readonly_fields = ('creation_time',)

    def unblock_ips(self, request, queryset):
        count = queryset.count()
        queryset.delete()
        self.message_user(
            request,
            _('成功解除 %(count)d 个IP的拉黑') % {'count': count},
            messages.SUCCESS
        )
    unblock_ips.short_description = _('解除选中IP的拉黑')


class BlockedEmailAdmin(admin.ModelAdmin):
    list_per_page = 20
    list_display = ('id', 'email', 'reason', 'expire_time', 'creation_time')
    list_display_links = ('id', 'email')
    list_filter = ('creation_time', 'expire_time')
    search_fields = ('email', 'reason')
    actions = ['unblock_emails']
    readonly_fields = ('creation_time',)

    def unblock_emails(self, request, queryset):
        count = queryset.count()
        queryset.delete()
        self.message_user(
            request,
            _('成功解除 %(count)d 个邮箱的拉黑') % {'count': count},
            messages.SUCCESS
        )
    unblock_emails.short_description = _('解除选中邮箱的拉黑')


class CommentSpamLogAdmin(admin.ModelAdmin):
    list_per_page = 20
    list_display = (
        'id',
        'spam_type_display',
        'body_preview',
        'nickname',
        'email',
        'ip_address',
        'status',
        'creation_time'
    )
    list_display_links = ('id', 'body_preview')
    list_filter = ('spam_type', 'status', 'creation_time')
    search_fields = ('body', 'nickname', 'email', 'ip_address', 'spam_reason')
    readonly_fields = (
        'body', 'nickname', 'email', 'ip_address', 'article',
        'spam_type', 'spam_reason', 'status', 'creation_time',
        'processed_time', 'processed_by'
    )
    date_hierarchy = 'creation_time'
    actions = [
        'release_spam_logs',
        'block_ips_from_spam',
        'block_emails_from_spam'
    ]

    def spam_type_display(self, obj):
        return obj.get_spam_type_display()
    spam_type_display.short_description = _('拦截类型')

    def body_preview(self, obj):
        return obj.body[:50] + '...' if len(obj.body) > 50 else obj.body
    body_preview.short_description = _('评论内容')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return True

    def release_spam_logs(self, request, queryset):
        released_count = 0
        for spam_log in queryset.filter(status='blocked'):
            success, _ = anti_spam_service.release_spam(spam_log.id, request.user)
            if success:
                released_count += 1

        self.message_user(
            request,
            _('成功放行 %(count)d 条拦截记录') % {'count': released_count},
            messages.SUCCESS
        )
    release_spam_logs.short_description = _('一键放行选中的拦截记录')

    def block_ips_from_spam(self, request, queryset):
        blocked_count = 0
        for spam_log in queryset.filter(ip_address__isnull=False):
            success, _ = anti_spam_service.block_ip_from_spam(
                spam_log.id,
                request.user,
                reason=_('从垃圾评论拦截记录批量拉黑')
            )
            if success:
                blocked_count += 1

        self.message_user(
            request,
            _('成功拉黑 %(count)d 个IP地址') % {'count': blocked_count},
            messages.SUCCESS
        )
    block_ips_from_spam.short_description = _('一键拉黑选中记录的IP地址')

    def block_emails_from_spam(self, request, queryset):
        blocked_count = 0
        for spam_log in queryset.filter(email__isnull=False):
            success, _ = anti_spam_service.block_email_from_spam(
                spam_log.id,
                request.user,
                reason=_('从垃圾评论拦截记录批量拉黑')
            )
            if success:
                blocked_count += 1

        self.message_user(
            request,
            _('成功拉黑 %(count)d 个邮箱地址') % {'count': blocked_count},
            messages.SUCCESS
        )
    block_emails_from_spam.short_description = _('一键拉黑选中记录的邮箱地址')


admin.site.register(Comment, CommentAdmin)
admin.site.register(CommentReaction, CommentReactionAdmin)
admin.site.register(SpamKeyword, SpamKeywordAdmin)
admin.site.register(BlockedIP, BlockedIPAdmin)
admin.site.register(BlockedEmail, BlockedEmailAdmin)
admin.site.register(CommentSpamLog, CommentSpamLogAdmin)
