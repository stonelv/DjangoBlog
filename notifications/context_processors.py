def unread_notifications(request):
    if request.user.is_authenticated:
        from .models import Notification
        unread_count = Notification.objects.filter(
            recipient=request.user,
            read=False
        ).count()
        return {
            'unread_notifications_count': unread_count,
        }
    return {}
