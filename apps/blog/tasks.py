from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from apps.blog.models import Comment


@shared_task
def send_new_comment_email(comment_id: int) -> None:
    comment = Comment.objects.select_related("author", "post__author").get(
        pk=comment_id
    )

    if comment.author_id == comment.post.author_id:
        return

    send_mail(
        subject=f'New comment on "{comment.post.title}"',
        message=f"{comment.author.first_name} "
        f"{comment.author.last_name}: {comment.body}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[comment.post.author.email],
    )
