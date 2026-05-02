import logging
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.http import JsonResponse
from django.shortcuts import render
from django.utils.timezone import now
from haystack.query import SearchQuerySet
from haystack.views import SearchView

from blog.views import EsSearchView
from .models import SearchLog

logger = logging.getLogger(__name__)


class SearchLogMixin:
    """
    搜索日志记录混合类
    可以与任何 SearchView 子类结合使用
    """

    def get_context(self):
        """
        获取上下文并记录搜索日志
        """
        context = super().get_context()

        try:
            self._log_search(context)
        except Exception as e:
            logger.error(f"记录搜索日志时出错: {str(e)}")

        return context

    def _log_search(self, context):
        """
        记录搜索日志
        """
        query = getattr(self, 'query', None)
        if not query:
            return

        page = context.get('page')
        result_count = 0
        if page:
            try:
                result_count = page.paginator.count
            except Exception:
                pass

        user = None
        if self.request.user.is_authenticated:
            user = self.request.user

        ip_address = self._get_client_ip()
        user_agent = self.request.META.get('HTTP_USER_AGENT', '')[:1000]
        referer = self.request.META.get('HTTP_REFERER', '')[:500]

        SearchLog.log_search(
            keyword=query,
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
            referer=referer,
            result_count=result_count
        )

    def _get_client_ip(self):
        """
        获取客户端真实IP地址
        """
        x_forwarded_for = self.request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = self.request.META.get('REMOTE_ADDR', '')
        return ip


class LoggedEsSearchView(SearchLogMixin, EsSearchView):
    """
    带搜索日志记录功能的 Elasticsearch 搜索视图
    继承 EsSearchView 以获得高亮功能，同时通过 SearchLogMixin 记录日志
    """
    pass


class LoggedSearchView(SearchLogMixin, SearchView):
    """
    带搜索日志记录功能的基础搜索视图
    """

    def build_form(self, form_kwargs=None):
        """Override to enable highlighting"""
        if form_kwargs is None:
            form_kwargs = {}

        if self.searchqueryset is None:
            sqs = SearchQuerySet().highlight()
        else:
            sqs = self.searchqueryset.highlight()

        form_kwargs['searchqueryset'] = sqs
        return super().build_form(form_kwargs=form_kwargs)


@login_required
def search_stats_view(request):
    """
    搜索统计页面视图
    需要超级用户权限
    """
    if not request.user.is_superuser:
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden()

    return render(request, 'searchlog/stats.html')


def search_stats_api(request):
    """
    搜索统计汇总 API
    返回搜索概览数据
    """
    if not request.user.is_superuser:
        return JsonResponse({'error': 'Forbidden'}, status=403)

    end_time = now()
    start_time_7d = end_time - timedelta(days=7)
    start_time_30d = end_time - timedelta(days=30)

    total_searches = SearchLog.objects.count()
    searches_7d = SearchLog.objects.filter(
        search_time__gte=start_time_7d,
        search_time__lte=end_time
    ).count()
    searches_30d = SearchLog.objects.filter(
        search_time__gte=start_time_30d,
        search_time__lte=end_time
    ).count()

    unique_keywords = SearchLog.objects.values('keyword').distinct().count()

    top_keywords = SearchLog.objects.filter(
        search_time__gte=start_time_7d,
        search_time__lte=end_time
    ).values('keyword').annotate(
        search_count=Count('id')
    ).order_by('-search_count')[:10]

    data = {
        'total_searches': total_searches,
        'searches_7d': searches_7d,
        'searches_30d': searches_30d,
        'unique_keywords': unique_keywords,
        'top_keywords': list(top_keywords),
    }

    return JsonResponse(data)


def top_keywords_api(request):
    """
    热门关键词 API
    支持参数: days (统计天数), limit (返回数量)
    """
    if not request.user.is_superuser:
        return JsonResponse({'error': 'Forbidden'}, status=403)

    days = int(request.GET.get('days', 7))
    limit = int(request.GET.get('limit', 20))

    end_time = now()
    start_time = end_time - timedelta(days=days)

    top_keywords = SearchLog.objects.filter(
        search_time__gte=start_time,
        search_time__lte=end_time
    ).values('keyword').annotate(
        search_count=Count('id'),
        avg_results=Count('result_count')
    ).order_by('-search_count')[:limit]

    return JsonResponse({
        'days': days,
        'keywords': list(top_keywords)
    })


def search_trend_api(request):
    """
    搜索趋势 API
    按天返回搜索数量趋势
    支持参数: days (统计天数)
    """
    if not request.user.is_superuser:
        return JsonResponse({'error': 'Forbidden'}, status=403)

    days = int(request.GET.get('days', 30))

    end_time = now()
    start_time = end_time - timedelta(days=days)

    trend_data = SearchLog.objects.filter(
        search_time__gte=start_time,
        search_time__lte=end_time
    ).annotate(
        search_date=TruncDate('search_time')
    ).values('search_date').annotate(
        total_searches=Count('id'),
        unique_ips=Count('ip_address', distinct=True)
    ).order_by('search_date')

    serialized_trend = []
    for item in trend_data:
        search_date = item.get('search_date')
        if search_date:
            if hasattr(search_date, 'strftime'):
                search_date_str = search_date.strftime('%Y-%m-%d')
            else:
                search_date_str = str(search_date)
        else:
            search_date_str = ''
        
        serialized_trend.append({
            'search_date': search_date_str,
            'total_searches': item.get('total_searches', 0),
            'unique_ips': item.get('unique_ips', 0)
        })

    return JsonResponse({
        'days': days,
        'trend': serialized_trend
    })
