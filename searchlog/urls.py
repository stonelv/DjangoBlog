from django.urls import path

from . import views

app_name = "searchlog"

urlpatterns = [
    path(
        'searchlog/stats/',
        views.search_stats_view,
        name='search_stats'
    ),
    path(
        'searchlog/api/stats/',
        views.search_stats_api,
        name='search_stats_api'
    ),
    path(
        'searchlog/api/top-keywords/',
        views.top_keywords_api,
        name='top_keywords_api'
    ),
    path(
        'searchlog/api/trend/',
        views.search_trend_api,
        name='search_trend_api'
    ),
]
