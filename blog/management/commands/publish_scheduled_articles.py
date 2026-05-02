import logging

from django.core.management.base import BaseCommand
from django.utils.timezone import now

from blog.models import Article

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Publish scheduled articles that have reached their scheduled publish time'

    def handle(self, *args, **options):
        current_time = now()
        self.stdout.write(f'Checking for scheduled articles to publish at {current_time}')

        scheduled_articles = Article.objects.filter(
            status='s',
            scheduled_publish_time__lte=current_time
        )

        count = 0
        for article in scheduled_articles:
            try:
                article.publish()
                count += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Successfully published scheduled article: #{article.id} - {article.title}'
                    )
                )
                logger.info(f'Published scheduled article: #{article.id} - {article.title}')
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f'Failed to publish article #{article.id} - {article.title}: {str(e)}'
                    )
                )
                logger.error(f'Failed to publish article #{article.id}: {str(e)}', exc_info=True)

        if count == 0:
            self.stdout.write(self.style.WARNING('No scheduled articles were found to publish'))
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f'Successfully published {count} scheduled article(s)'
                )
            )

        return count
