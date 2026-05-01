from django import forms
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db.models import Max
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

# Register your models here.
from .models import Article, Category, Tag, Links, SideBar, BlogSettings, Series, SeriesArticle


class SeriesArticleInline(admin.TabularInline):
    """系列文章内联编辑"""
    model = SeriesArticle
    extra = 1
    raw_id_fields = ('article',)
    ordering = ('order',)
    verbose_name = _('series article')
    verbose_name_plural = _('series articles')

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('article')


class SeriesForm(forms.ModelForm):
    class Meta:
        model = Series
        fields = '__all__'


class SeriesAdmin(admin.ModelAdmin):
    """系列管理"""
    form = SeriesForm
    list_per_page = 20
    list_display = (
        'id',
        'name',
        'article_count',
        'index',
        'is_enable',
        'creation_time',
        'last_modify_time'
    )
    list_display_links = ('id', 'name')
    list_filter = ('is_enable',)
    search_fields = ('name', 'description')
    exclude = ('slug', 'creation_time', 'last_modify_time')
    inlines = [SeriesArticleInline]
    actions = ['enable_series', 'disable_series']

    def article_count(self, obj):
        return obj.get_article_count()
    article_count.short_description = _('article count')

    def enable_series(self, request, queryset):
        queryset.update(is_enable=True)
    enable_series.short_description = _('Enable selected series')

    def disable_series(self, request, queryset):
        queryset.update(is_enable=False)
    disable_series.short_description = _('Disable selected series')

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        from djangoblog.utils import cache
        cache.clear()


class SeriesArticleAdmin(admin.ModelAdmin):
    """系列文章关联管理"""
    list_per_page = 20
    list_display = (
        'id',
        'series',
        'article',
        'order',
        'article_status',
        'article_pub_time'
    )
    list_display_links = ('id',)
    list_filter = ('series',)
    search_fields = ('series__name', 'article__title')
    raw_id_fields = ('series', 'article')
    ordering = ('series', 'order')
    actions = ['reorder_articles']

    def article_status(self, obj):
        return obj.article.get_status_display()
    article_status.short_description = _('status')

    def article_pub_time(self, obj):
        return obj.article.pub_time
    article_pub_time.short_description = _('publish time')

    def reorder_articles(self, request, queryset):
        """重新排序选中的系列文章"""
        from django.contrib import messages
        series_ids = queryset.values_list('series', flat=True).distinct()
        for series_id in series_ids:
            articles = SeriesArticle.objects.filter(series_id=series_id).order_by('order')
            for idx, sa in enumerate(articles):
                sa.order = idx + 1
                sa.save(update_fields=['order'])
        messages.success(request, _('Articles have been reordered successfully.'))
    reorder_articles.short_description = _('Reorder selected series articles')


class ArticleForm(forms.ModelForm):
    # body = forms.CharField(widget=AdminPagedownWidget())

    class Meta:
        model = Article
        fields = '__all__'


def makr_article_publish(modeladmin, request, queryset):
    queryset.update(status='p')


def draft_article(modeladmin, request, queryset):
    queryset.update(status='d')


def close_article_commentstatus(modeladmin, request, queryset):
    queryset.update(comment_status='c')


def open_article_commentstatus(modeladmin, request, queryset):
    queryset.update(comment_status='o')


makr_article_publish.short_description = _('Publish selected articles')
draft_article.short_description = _('Draft selected articles')
close_article_commentstatus.short_description = _('Close article comments')
open_article_commentstatus.short_description = _('Open article comments')


class ArticleForm(forms.ModelForm):
    """文章表单，添加系列选择字段（单选）"""
    series = forms.ModelChoiceField(
        queryset=Series.objects.filter(is_enable=True),
        required=False,
        label=_('series'),
        help_text=_('选择文章所属的系列（一篇文章只能属于一个系列）'),
        empty_label=_('None')
    )

    class Meta:
        model = Article
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            series = self.instance.get_series()
            if series:
                self.initial['series'] = series.pk


class ArticlelAdmin(admin.ModelAdmin):
    list_per_page = 20
    search_fields = ('body', 'title')
    form = ArticleForm
    list_display = (
        'id',
        'title',
        'author',
        'link_to_category',
        'series_display',
        'creation_time',
        'views',
        'status',
        'type',
        'article_order')
    list_display_links = ('id', 'title')
    list_filter = ('status', 'type', 'category', 'series')
    date_hierarchy = 'creation_time'
    filter_horizontal = ('tags',)
    exclude = ('creation_time', 'last_modify_time')
    view_on_site = True
    actions = [
        makr_article_publish,
        draft_article,
        close_article_commentstatus,
        open_article_commentstatus]
    raw_id_fields = ('author', 'category',)
    fieldsets = (
        (None, {
            'fields': ('title', 'body', 'author', 'category', 'tags', 'series')
        }),
        (_('Publish Settings'), {
            'fields': ('pub_time', 'status', 'comment_status', 'type', 'article_order', 'show_toc')
        }),
    )

    def link_to_category(self, obj):
        info = (obj.category._meta.app_label, obj.category._meta.model_name)
        link = reverse('admin:%s_%s_change' % info, args=(obj.category.id,))
        return format_html(u'<a href="%s">%s</a>' % (link, obj.category.name))

    link_to_category.short_description = _('category')

    def series_display(self, obj):
        series = obj.get_series()
        if series:
            info = (series._meta.app_label, series._meta.model_name)
            link = reverse('admin:%s_%s_change' % info, args=(series.id,))
            return format_html(u'<a href="%s">%s</a>' % (link, series.name))
        return '-'
    series_display.short_description = _('series')

    def save_model(self, request, obj, form, change):
        """保存文章时处理系列关系"""
        super().save_model(request, obj, form, change)
        
        series = form.cleaned_data.get('series')
        current_series_article = SeriesArticle.objects.filter(article=obj).first()
        
        if series:
            if current_series_article:
                if current_series_article.series != series:
                    current_series_article.delete()
                    max_order = SeriesArticle.objects.filter(series=series).aggregate(
                        Max('order')
                    )['order__max'] or 0
                    SeriesArticle.objects.create(
                        series=series,
                        article=obj,
                        order=max_order + 1
                    )
            else:
                max_order = SeriesArticle.objects.filter(series=series).aggregate(
                    Max('order')
                )['order__max'] or 0
                SeriesArticle.objects.create(
                    series=series,
                    article=obj,
                    order=max_order + 1
                )
        else:
            if current_series_article:
                current_series_article.delete()

    def get_form(self, request, obj=None, **kwargs):
        form = super(ArticlelAdmin, self).get_form(request, obj, **kwargs)
        form.base_fields['author'].queryset = get_user_model(
        ).objects.filter(is_superuser=True)
        return form

    def get_view_on_site_url(self, obj=None):
        if obj:
            url = obj.get_full_url()
            return url
        else:
            from djangoblog.utils import get_current_site
            site = get_current_site().domain
            return site


class TagAdmin(admin.ModelAdmin):
    exclude = ('slug', 'last_mod_time', 'creation_time')


class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent_category', 'index')
    exclude = ('slug', 'last_mod_time', 'creation_time')


class LinksAdmin(admin.ModelAdmin):
    exclude = ('last_mod_time', 'creation_time')


class SideBarAdmin(admin.ModelAdmin):
    list_display = ('name', 'content', 'is_enable', 'sequence')
    exclude = ('last_mod_time', 'creation_time')


class BlogSettingsAdmin(admin.ModelAdmin):
    """单例配置Admin - 直接跳转到编辑页面"""

    def has_add_permission(self, request):
        """如果已经存在配置，则禁止添加"""
        return not BlogSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        """禁止删除配置"""
        return False

    def changelist_view(self, request, extra_context=None):
        """列表页直接跳转到编辑页面"""
        from django.http import HttpResponseRedirect
        obj = BlogSettings.objects.first()
        if obj:
            return HttpResponseRedirect(
                reverse('admin:blog_blogsettings_change', args=[obj.pk])
            )
        # 如果不存在配置，跳转到添加页面
        return HttpResponseRedirect(
            reverse('admin:blog_blogsettings_add')
        )

    def save_model(self, request, obj, form, change):
        """保存设置时清除缓存"""
        super().save_model(request, obj, form, change)
        # 确保缓存被清除
        from djangoblog.utils import cache
        cache.clear()
        self.message_user(request, '设置已保存，缓存已清除')
