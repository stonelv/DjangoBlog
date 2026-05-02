from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils.timezone import now

from accounts.models import BlogUser


class SearchLog(models.Model):
    keyword = models.CharField(
        _('搜索关键词'),
        max_length=200,
        db_index=True,
        help_text=_('用户搜索的关键词')
    )
    user = models.ForeignKey(
        BlogUser,
        verbose_name=_('搜索用户'),
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        help_text=_('执行搜索的用户（匿名用户为null）')
    )
    ip_address = models.GenericIPAddressField(
        _('IP地址'),
        null=True,
        blank=True,
        help_text=_('搜索请求的IP地址')
    )
    user_agent = models.TextField(
        _('用户代理'),
        null=True,
        blank=True,
        help_text=_('浏览器User-Agent')
    )
    referer = models.URLField(
        _('来源页面'),
        null=True,
        blank=True,
        max_length=500,
        help_text=_('搜索请求的来源URL')
    )
    result_count = models.PositiveIntegerField(
        _('搜索结果数'),
        default=0,
        help_text=_('该次搜索返回的结果数量')
    )
    search_time = models.DateTimeField(
        _('搜索时间'),
        default=now,
        db_index=True,
        help_text=_('搜索发生的时间')
    )

    class Meta:
        verbose_name = _('搜索日志')
        verbose_name_plural = verbose_name
        ordering = ['-search_time']
        indexes = [
            models.Index(fields=['-search_time']),
            models.Index(fields=['keyword', '-search_time']),
        ]

    def __str__(self):
        return f"{self.keyword} - {self.search_time.strftime('%Y-%m-%d %H:%M:%S')}"

    @classmethod
    def log_search(cls, keyword, user=None, ip_address=None, user_agent=None, referer=None, result_count=0):
        """
        记录搜索日志的便捷方法
        """
        if not keyword or not keyword.strip():
            return None
        
        keyword = keyword.strip()[:200]
        
        search_log = cls(
            keyword=keyword,
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
            referer=referer,
            result_count=result_count
        )
        search_log.save()
        return search_log

    @classmethod
    def get_top_keywords(cls, days=7, limit=20):
        """
        获取最近N天的热门搜索关键词
        """
        from django.db.models import Count
        from datetime import timedelta
        
        end_time = now()
        start_time = end_time - timedelta(days=days)
        
        return cls.objects.filter(
            search_time__gte=start_time,
            search_time__lte=end_time
        ).values('keyword').annotate(
            search_count=Count('id')
        ).order_by('-search_count')[:limit]

    @classmethod
    def get_search_trend(cls, days=30):
        """
        获取最近N天的搜索趋势（按天统计）
        """
        from django.db.models import Count
        from django.db.models.functions import TruncDate
        from datetime import timedelta
        
        end_time = now()
        start_time = end_time - timedelta(days=days)
        
        return cls.objects.filter(
            search_time__gte=start_time,
            search_time__lte=end_time
        ).annotate(
            search_date=TruncDate('search_time')
        ).values('search_date').annotate(
            total_searches=Count('id')
        ).order_by('search_date')
