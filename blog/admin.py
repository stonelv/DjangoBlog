from django import forms
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

# Register your models here.
from .models import Article, Category, Tag, Links, SideBar, BlogSettings, DonationRecord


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


class ArticlelAdmin(admin.ModelAdmin):
    list_per_page = 20
    search_fields = ('body', 'title')
    form = ArticleForm
    list_display = (
        'id',
        'title',
        'author',
        'link_to_category',
        'creation_time',
        'views',
        'status',
        'type',
        'article_order')
    list_display_links = ('id', 'title')
    list_filter = ('status', 'type', 'category')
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

    def link_to_category(self, obj):
        info = (obj.category._meta.app_label, obj.category._meta.model_name)
        link = reverse('admin:%s_%s_change' % info, args=(obj.category.id,))
        return format_html(u'<a href="%s">%s</a>' % (link, obj.category.name))

    link_to_category.short_description = _('category')

    def get_form(self, request, obj=None, **kwargs):
        form = super(ArticlelAdmin, self).get_form(request, obj, **kwargs)
        form.base_fields['author'].queryset = get_user_model(
        ).objects.filter(is_superuser=True)
        return form

    def save_model(self, request, obj, form, change):
        super(ArticlelAdmin, self).save_model(request, obj, form, change)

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


def confirm_donation(modeladmin, request, queryset):
    queryset.update(status='confirmed')


def cancel_donation(modeladmin, request, queryset):
    queryset.update(status='cancelled')


confirm_donation.short_description = '确认选中的打赏记录'
cancel_donation.short_description = '取消选中的打赏记录'


class DonationRecordAdmin(admin.ModelAdmin):
    list_per_page = 20
    list_display = (
        'id',
        'nickname',
        'amount',
        'method',
        'proof_type_display',
        'transaction_id',
        'proof_image_preview',
        'article_link',
        'status',
        'creation_time',
        'ip_address',
    )
    list_display_links = ('id', 'nickname')
    list_filter = ('status', 'method', 'proof_type', 'creation_time')
    search_fields = ('nickname', 'message', 'ip_address', 'article__title', 'transaction_id')
    date_hierarchy = 'creation_time'
    readonly_fields = ('creation_time', 'last_modify_time', 'ip_address', 'user_agent')
    exclude = ('last_modify_time',)
    actions = [confirm_donation, cancel_donation]
    raw_id_fields = ('article',)
    fieldsets = (
        (None, {
            'fields': ('article', 'amount', 'method', 'status')
        }),
        ('打赏人信息', {
            'fields': ('nickname', 'message', 'ip_address', 'user_agent')
        }),
        ('支付凭证', {
            'fields': ('proof_type', 'transaction_id', 'proof_image')
        }),
        ('时间信息', {
            'fields': ('creation_time',)
        }),
    )

    def proof_type_display(self, obj):
        return obj.get_proof_type_display() if obj.proof_type else '-'

    proof_type_display.short_description = '凭证类型'
    proof_type_display.admin_order_field = 'proof_type'

    def proof_image_preview(self, obj):
        if obj.proof_image:
            return format_html(
                u'<a href="%s" target="_blank"><img src="%s" style="max-width: 50px; max-height: 50px;"/></a>' %
                (obj.proof_image.url, obj.proof_image.url)
            )
        return '-'

    proof_image_preview.short_description = '凭证图片'

    def article_link(self, obj):
        if obj.article:
            link = reverse('admin:blog_article_change', args=[obj.article.id])
            return format_html(u'<a href="%s">%s</a>' % (link, obj.article.title))
        return '-'

    article_link.short_description = '关联文章'

    def save_model(self, request, obj, form, change):
        if not change:
            obj.ip_address = request.META.get('REMOTE_ADDR', '')
            obj.user_agent = request.META.get('HTTP_USER_AGENT', '')
        super().save_model(request, obj, form, change)
