#!/usr/bin/env python
# encoding: utf-8

from django.core.management.base import BaseCommand

from djangoblog.utils import CacheStats


class Command(BaseCommand):
    help = 'Display cache hit/miss statistics for article detail pages'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Reset all cache statistics'
        )
        parser.add_argument(
            '--top',
            type=int,
            default=10,
            help='Number of top articles to display (default: 10)'
        )

    def handle(self, *args, **options):
        reset = options['reset']
        top_count = options['top']

        if reset:
            self.stdout.write(self.style.WARNING('Resetting all cache statistics...'))
            CacheStats.reset_stats()
            self.stdout.write(self.style.SUCCESS('Cache statistics have been reset.'))
            return

        stats = CacheStats.get_stats()

        self.stdout.write('\n' + '=' * 70)
        self.stdout.write(self.style.MIGRATE_HEADING('Article Detail Cache Statistics'))
        self.stdout.write('=' * 70)

        self.stdout.write('\nOverall Statistics:')
        self.stdout.write(f'  Total Requests: {stats["total_requests"]}')
        self.stdout.write(f'  Cache Hits: {self.style.SUCCESS(str(stats["total_hits"]))}')
        self.stdout.write(f'  Cache Misses: {self.style.WARNING(str(stats["total_misses"]))}')

        hit_rate = stats["hit_rate"]
        if hit_rate >= 80:
            rate_style = self.style.SUCCESS
        elif hit_rate >= 50:
            rate_style = self.style.WARNING
        else:
            rate_style = self.style.ERROR

        self.stdout.write(f'  Hit Rate: {rate_style(f"{hit_rate}%")}')

        if stats['total_requests'] > 0:
            self.stdout.write('\n' + '-' * 70)
            self.stdout.write('Performance Analysis:')

            if hit_rate >= 80:
                self.stdout.write('  Status: ' + self.style.SUCCESS('Excellent') + ' - Cache is working very well!')
            elif hit_rate >= 50:
                self.stdout.write('  Status: ' + self.style.WARNING('Good') + ' - Consider warming up more articles.')
            else:
                self.stdout.write('  Status: ' + self.style.ERROR('Needs Improvement') + ' - Run warmup command to improve hit rate.')

            self.stdout.write(f'\n  Recommendation:')
            if hit_rate < 50:
                self.stdout.write('  - Run "python manage.py warmup_articles --all" to cache all articles')
                self.stdout.write('  - Consider increasing cache timeout')
            elif hit_rate < 80:
                self.stdout.write('  - Run "python manage.py warmup_articles --count 50" to cache more articles')

        if stats['article_hits']:
            self.stdout.write('\n' + '-' * 70)
            self.stdout.write(f'Top {min(top_count, len(stats["article_hits"]))} Articles by Cache Hits:')
            self.stdout.write(f'{"Article ID":<12} {"Hits":<8} {"Misses":<8} {"Hit Rate":<10}')
            self.stdout.write('-' * 70)

            sorted_articles = sorted(
                stats['article_hits'].items(),
                key=lambda x: x[1],
                reverse=True
            )[:top_count]

            for article_id, hits in sorted_articles:
                misses = stats['article_misses'].get(article_id, 0)
                total = hits + misses
                rate = (hits / total * 100) if total > 0 else 0

                if rate >= 80:
                    rate_str = self.style.SUCCESS(f'{rate:.1f}%')
                elif rate >= 50:
                    rate_str = self.style.WARNING(f'{rate:.1f}%')
                else:
                    rate_str = self.style.ERROR(f'{rate:.1f}%')

                self.stdout.write(f'{article_id:<12} {hits:<8} {misses:<8} {rate_str}')

        if stats['article_misses']:
            self.stdout.write('\n' + '-' * 70)
            self.stdout.write(f'Top {min(top_count, len(stats["article_misses"]))} Articles with Most Cache Misses:')
            self.stdout.write(f'{"Article ID":<12} {"Misses":<8} {"Hits":<8}')
            self.stdout.write('-' * 70)

            sorted_misses = sorted(
                stats['article_misses'].items(),
                key=lambda x: x[1],
                reverse=True
            )[:top_count]

            for article_id, misses in sorted_misses:
                hits = stats['article_hits'].get(article_id, 0)
                self.stdout.write(f'{article_id:<12} {self.style.WARNING(str(misses)):<8} {hits:<8}')

        self.stdout.write('\n' + '=' * 70)
        self.stdout.write('Useful Commands:')
        self.stdout.write('  python manage.py warmup_articles --count 10    # Warm up 10 recent articles')
        self.stdout.write('  python manage.py warmup_articles --all          # Warm up all published articles')
        self.stdout.write('  python manage.py cache_stats --reset            # Reset all statistics')
        self.stdout.write('  python manage.py clear_cache                     # Clear all cache')
        self.stdout.write('=' * 70)
