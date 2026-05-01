#!/usr/bin/env python
# encoding: utf-8

import logging
from django.core.management.base import BaseCommand
from django.test import Client
from django.contrib.sites.models import Site

from blog.models import Article
from djangoblog.utils import CacheStats, set_article_detail_cache
from djangoblog.constants import CacheTimeout

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Warm up article detail page cache for recent N articles'

    def add_arguments(self, parser):
        parser.add_argument(
            '--count',
            type=int,
            default=10,
            help='Number of recent articles to warm up (default: 10)'
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Warm up all published articles'
        )
        parser.add_argument(
            '--reset-stats',
            action='store_true',
            help='Reset cache statistics before warming up'
        )
        parser.add_argument(
            '--timeout',
            type=int,
            default=CacheTimeout.HOUR_24,
            help='Cache timeout in seconds (default: 86400 = 24 hours)'
        )

    def handle(self, *args, **options):
        count = options['count']
        warmup_all = options['all']
        reset_stats = options['reset_stats']
        timeout = options['timeout']

        if reset_stats:
            self.stdout.write(self.style.WARNING('Resetting cache statistics...'))
            CacheStats.reset_stats()

        if warmup_all:
            articles = Article.objects.filter(status='p').order_by('-pub_time')
            self.stdout.write(f'Warming up ALL {articles.count()} published articles...')
        else:
            articles = Article.objects.filter(status='p').order_by('-pub_time')[:count]
            self.stdout.write(f'Warming up {len(articles)} recent articles...')

        if not articles:
            self.stdout.write(self.style.WARNING('No published articles found to warm up.'))
            return

        client = Client()
        site = Site.objects.get_current()

        success_count = 0
        fail_count = 0

        self.stdout.write('\n' + '=' * 60)
        self.stdout.write(f'{"ID":<6} {"Title":<40} {"Status":<10}')
        self.stdout.write('=' * 60)

        for article in articles:
            try:
                url = article.get_absolute_url()
                response = client.get(url, HTTP_HOST=site.domain)

                if response.status_code == 200:
                    set_article_detail_cache(
                        article.id,
                        response.content.decode('utf-8'),
                        variant="cp_1",
                        timeout=timeout
                    )
                    status = self.style.SUCCESS('OK')
                    success_count += 1
                else:
                    status = self.style.ERROR(f'HTTP {response.status_code}')
                    fail_count += 1

                title = article.title[:37] + '...' if len(article.title) > 40 else article.title
                self.stdout.write(f'{article.id:<6} {title:<40} {status}')

            except Exception as e:
                title = article.title[:37] + '...' if len(article.title) > 40 else article.title
                self.stdout.write(f'{article.id:<6} {title:<40} {self.style.ERROR("ERROR")}')
                logger.error(f'Error warming up article {article.id}: {e}')
                fail_count += 1

        self.stdout.write('=' * 60)
        self.stdout.write(f'\nWarmup Summary:')
        self.stdout.write(f'  Total articles processed: {success_count + fail_count}')
        self.stdout.write(f'  Successfully cached: {self.style.SUCCESS(str(success_count))}')
        self.stdout.write(f'  Failed: {self.style.ERROR(str(fail_count)) if fail_count > 0 else "0"}')

        stats = CacheStats.get_stats()
        self.stdout.write(f'\nCache Statistics:')
        self.stdout.write(f'  Total Requests: {stats["total_requests"]}')
        self.stdout.write(f'  Cache Hits: {stats["total_hits"]}')
        self.stdout.write(f'  Cache Misses: {stats["total_misses"]}')
        self.stdout.write(f'  Hit Rate: {self.style.SUCCESS(f"{stats[\"hit_rate\"]}%")}')

        if stats['article_hits']:
            self.stdout.write(f'\nTop Articles by Hits:')
            sorted_hits = sorted(stats['article_hits'].items(), key=lambda x: x[1], reverse=True)[:5]
            for article_id, hits in sorted_hits:
                self.stdout.write(f'  Article {article_id}: {hits} hits')

        self.stdout.write('\n' + '=' * 60)
        self.stdout.write(self.style.SUCCESS('Warmup completed!'))
