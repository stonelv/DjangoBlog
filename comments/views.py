# Create your views here.
import logging

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext_lazy as _
from django.views import View

from accounts.models import BlogUser
from blog.models import Article
from djangoblog.base_views import SecureFormView
from .anti_spam import anti_spam_service
from .forms import CommentForm
from .models import Comment, CommentReaction

logger = logging.getLogger(__name__)


class CommentPostView(SecureFormView):
    """
    评论提交视图

    使用 SecureFormView 基类，自动提供 CSRF 保护
    支持登录用户评论，匿名评论需受站点配置控制
    集成反垃圾检查机制
    """
    form_class = CommentForm
    template_name = 'blog/article_detail.html'

    def dispatch(self, request, *args, **kwargs):
        from djangoblog.utils import get_blog_setting
        blog_setting = get_blog_setting()
        user = request.user

        if not user.is_authenticated and not blog_setting.allow_anonymous_comment:
            from django.urls import reverse
            return HttpResponseRedirect(
                f"{reverse('account:login')}?next={request.get_full_path()}"
            )

        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get(self, request, *args, **kwargs):
        article_id = self.kwargs['article_id']
        article = get_object_or_404(Article, pk=article_id)
        url = article.get_absolute_url()
        return HttpResponseRedirect(url + "#comments")

    def form_invalid(self, form):
        article_id = self.kwargs['article_id']
        article = get_object_or_404(Article, pk=article_id)

        messages.error(
            self.request,
            _('评论提交失败，请检查输入信息是否正确。')
        )

        return self.render_to_response({
            'form': form,
            'article': article
        })

    def get_client_ip(self):
        request = self.request
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR', '')
        return ip

    def form_valid(self, form):
        """提交的数据验证合法后的逻辑"""
        user = self.request.user
        article_id = self.kwargs['article_id']
        article = get_object_or_404(Article, pk=article_id)

        if article.comment_status == 'c' or article.status == 'c':
            raise ValidationError(_("该文章评论已关闭."))

        ip_address = self.get_client_ip()
        body = form.cleaned_data.get('body', '')
        nickname = form.cleaned_data.get('nickname', '')
        email = form.cleaned_data.get('email', '')

        is_spam, spam_reason = anti_spam_service.check_all(
            content=body,
            ip_address=ip_address,
            email=email if email else None,
            nickname=nickname if nickname else None,
            article=article
        )

        if is_spam:
            messages.error(
                self.request,
                spam_reason or _('评论提交失败，请稍后再试。')
            )
            return self.form_invalid(form)

        comment = form.save(False)
        comment.article = article
        comment.ip_address = ip_address

        from djangoblog.utils import get_blog_setting
        settings = get_blog_setting()
        if not settings.comment_need_review:
            comment.is_enable = True

        if user.is_authenticated:
            try:
                author = BlogUser.objects.get(pk=user.pk)
                comment.author = author
                comment.nickname = None
                comment.email = None
            except BlogUser.DoesNotExist:
                logger.error(f'Authenticated user {user.pk} not found in BlogUser')
                comment.author = None
        else:
            comment.author = None
            comment.nickname = nickname
            comment.email = email

        if form.cleaned_data.get('parent_comment_id'):
            try:
                parent_comment = Comment.objects.get(
                    pk=form.cleaned_data['parent_comment_id'])
                comment.parent_comment = parent_comment
            except Comment.DoesNotExist:
                logger.warning(f'Parent comment {form.cleaned_data["parent_comment_id"]} not found')

        comment.save(True)

        messages.success(
            self.request,
            _('评论提交成功！') if comment.is_enable else _('评论已提交，等待审核。')
        )

        return HttpResponseRedirect(
            "%s#div-comment-%d" %
            (article.get_absolute_url(), comment.pk))


class CommentReactionView(View):
    """
    评论 Emoji 反应 API
    GET /comment/<comment_id>/react - 获取 reactions（公开）
    POST /comment/<comment_id>/react - 切换 reaction（需要登录）
    """

    def get(self, request, comment_id):
        """获取评论的 reactions 数据（公开访问）"""
        comment = get_object_or_404(Comment, id=comment_id, is_enable=True)

        # 传递用户信息，如果未登录则传递 None
        user = request.user if request.user.is_authenticated else None
        reactions_data = comment.get_reactions_summary(user)

        return JsonResponse({
            'success': True,
            'reactions': reactions_data
        })

    def post(self, request, comment_id):
        # POST 需要登录验证
        if not request.user.is_authenticated:
            return JsonResponse({
                'success': False,
                'error': 'Authentication required'
            }, status=401)
        # 获取评论（只有已启用的评论才能点赞）
        comment = get_object_or_404(Comment, id=comment_id, is_enable=True)

        # 获取 reaction 类型
        reaction_type = request.POST.get('reaction_type')

        # 验证 reaction_type 是否合法
        valid_reactions = [choice[0] for choice in CommentReaction.REACTION_CHOICES]
        if reaction_type not in valid_reactions:
            return JsonResponse({
                'error': 'Invalid reaction type'
            }, status=400)

        # 切换 reaction（如果已存在则删除，否则创建）
        reaction, created = CommentReaction.objects.get_or_create(
            comment=comment,
            user=request.user,
            reaction_type=reaction_type
        )

        if not created:
            # 已存在，删除它（取消点赞）
            reaction.delete()
            action = 'removed'
        else:
            action = 'added'

        # 返回该评论的所有 reactions 统计
        reactions_data = comment.get_reactions_summary(request.user)

        return JsonResponse({
            'success': True,
            'action': action,
            'reactions': reactions_data
        })
