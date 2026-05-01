from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import Notification


class ReadStatusFilter(admin.SimpleListFilter):
    title = _('read status')
    parameter_name = 'read'

    def lookups(self, request, model_admin):
        return (
            ('0', _('Unread')),
            ('1', _('Read')),
        )

    def queryset(self, request, queryset):
        if self.value() == '0':
            return queryset.filter(read=False)
        if self.value() == '1':
            return queryset.filter(read=True)
        return queryset


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'recipient',
        'actor',
        'notification_type',
        'read',
        'timestamp',
    )
    list_display_links = ('id',)
    list_filter = (
        'notification_type',
        ReadStatusFilter,
        'timestamp',
    )
    search_fields = (
        'recipient__username',
        'recipient__email',
        'recipient__nickname',
        'actor__username',
        'actor__email',
        'actor__nickname',
    )
    readonly_fields = (
        'recipient',
        'actor',
        'notification_type',
        'timestamp',
        'target_content_type',
        'target_object_id',
        'action_object_content_type',
        'action_object_object_id',
    )
    fieldsets = (
        (None, {
            'fields': ('recipient', 'actor', 'notification_type', 'read')
        }),
        (_('Related Objects'), {
            'fields': ('target_content_type', 'target_object_id',
                       'action_object_content_type', 'action_object_object_id')
        }),
        (_('Timestamps'), {
            'fields': ('timestamp',)
        }),
    )
    ordering = ('-timestamp',)
    date_hierarchy = 'timestamp'
    actions = ['mark_as_read', 'mark_as_unread']

    def mark_as_read(self, request, queryset):
        updated = queryset.update(read=True)
        self.message_user(request, _('%d notifications marked as read.') % updated)
    mark_as_read.short_description = _('Mark selected notifications as read')

    def mark_as_unread(self, request, queryset):
        updated = queryset.update(read=False)
        self.message_user(request, _('%d notifications marked as unread.') % updated)
    mark_as_unread.short_description = _('Mark selected notifications as unread')
