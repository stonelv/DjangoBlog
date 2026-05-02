from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import SearchLog


class SearchLogAdmin(admin.ModelAdmin):
    list_display = (
        'keyword',
        'user',
        'ip_address',
        'result_count',
        'search_time',
        'search_count_link'
    )
    list_filter = ('search_time',)
    search_fields = ('keyword', 'ip_address', 'user__username')
    readonly_fields = (
        'keyword',
        'user',
        'ip_address',
        'user_agent',
        'referer',
        'result_count',
        'search_time'
    )
    date_hierarchy = 'search_time'
    ordering = ['-search_time']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def search_count_link(self, obj):
        from django.urls import reverse
        url = reverse('admin:searchlog_searchlog_changelist')
        return format_html(
            '<a href="{}?q={}">查看同关键词</a>',
            url,
            obj.keyword
        )
    search_count_link.short_description = _('关联搜索')

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        
        from datetime import timedelta
        from django.utils.timezone import now
        
        end_time = now()
        start_time_7d = end_time - timedelta(days=7)
        start_time_30d = end_time - timedelta(days=30)
        
        top_keywords_7d = SearchLog.objects.filter(
            search_time__gte=start_time_7d,
            search_time__lte=end_time
        ).values('keyword').annotate(
            search_count=Count('id')
        ).order_by('-search_count')[:10]
        
        top_keywords_30d = SearchLog.objects.filter(
            search_time__gte=start_time_30d,
            search_time__lte=end_time
        ).values('keyword').annotate(
            search_count=Count('id')
        ).order_by('-search_count')[:10]
        
        extra_context['top_keywords_7d'] = top_keywords_7d
        extra_context['top_keywords_30d'] = top_keywords_30d
        
        return super().changelist_view(request, extra_context=extra_context)



