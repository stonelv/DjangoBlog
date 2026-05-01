from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST

from .models import Notification


@login_required
def notification_list(request):
    notifications = Notification.objects.filter(
        recipient=request.user
    ).select_related('actor', 'target_content_type')

    paginator = Paginator(notifications, settings.PAGINATE_BY)
    page = request.GET.get('page', 1)
    try:
        page = int(page)
    except (ValueError, TypeError):
        page = 1
    notifications_page = paginator.page(page)

    unread_count = Notification.objects.filter(
        recipient=request.user,
        read=False
    ).count()

    context = {
        'notifications': notifications_page,
        'unread_count': unread_count,
        'page_type': _('Notifications'),
    }

    return render(request, 'notifications/notification_list.html', context)


@login_required
@require_POST
def mark_as_read(request, notification_id):
    notification = get_object_or_404(
        Notification,
        id=notification_id,
        recipient=request.user
    )
    notification.mark_as_read()

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})

    return HttpResponseRedirect(request.META.get('HTTP_REFERER', reverse('notifications:list')))


@login_required
@require_POST
def mark_all_as_read(request):
    Notification.objects.filter(
        recipient=request.user,
        read=False
    ).update(read=True)

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})

    return HttpResponseRedirect(request.META.get('HTTP_REFERER', reverse('notifications:list')))


@login_required
@require_POST
def delete_notification(request, notification_id):
    notification = get_object_or_404(
        Notification,
        id=notification_id,
        recipient=request.user
    )
    notification.delete()

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})

    return HttpResponseRedirect(request.META.get('HTTP_REFERER', reverse('notifications:list')))


@login_required
def notification_detail_redirect(request, notification_id):
    notification = get_object_or_404(
        Notification,
        id=notification_id,
        recipient=request.user
    )

    if not notification.read:
        notification.mark_as_read()

    target_url = notification.get_target_url()
    if target_url:
        if target_url.find('#') < 0:
            if hasattr(notification.target, 'id'):
                target_url = f"{target_url}#div-comment-{notification.target.id}"
        return redirect(target_url)

    return redirect('notifications:list')
