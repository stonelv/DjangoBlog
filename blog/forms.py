import logging

from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from haystack.forms import SearchForm

from blog.models import Article, Category, Tag

logger = logging.getLogger(__name__)


class BlogSearchForm(SearchForm):
    querydata = forms.CharField(required=True)

    def search(self):
        datas = super(BlogSearchForm, self).search()
        if not self.is_valid():
            return self.no_query_found()

        if self.cleaned_data['querydata']:
            logger.info(self.cleaned_data['querydata'])
        return datas


class ArticleForm(forms.ModelForm):
    scheduled_publish_time = forms.DateTimeField(
        label=_('Scheduled Publish Time'),
        required=False,
        widget=forms.DateTimeInput(
            attrs={
                'type': 'datetime-local',
                'class': 'form-input',
            },
            format='%Y-%m-%dT%H:%M'
        ),
        input_formats=['%Y-%m-%dT%H:%M'],
        help_text=_('Optional. Set a future time to automatically publish this article.')
    )

    class Meta:
        model = Article
        fields = [
            'title',
            'body',
            'status',
            'scheduled_publish_time',
            'category',
            'tags',
            'show_toc',
            'comment_status',
        ]
        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class': 'form-input',
                    'placeholder': _('Enter article title'),
                }
            ),
            'status': forms.Select(
                attrs={
                    'class': 'form-select',
                }
            ),
            'category': forms.Select(
                attrs={
                    'class': 'form-select',
                }
            ),
            'tags': forms.SelectMultiple(
                attrs={
                    'class': 'form-select',
                }
            ),
            'show_toc': forms.CheckboxInput(
                attrs={
                    'class': 'form-checkbox',
                }
            ),
            'comment_status': forms.Select(
                attrs={
                    'class': 'form-select',
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            if self.instance.scheduled_publish_time:
                self.fields['scheduled_publish_time'].initial = \
                    self.instance.scheduled_publish_time.strftime('%Y-%m-%dT%H:%M')

    def clean(self):
        cleaned_data = super().clean()
        status = cleaned_data.get('status')
        scheduled_time = cleaned_data.get('scheduled_publish_time')

        if status == 's':
            if not scheduled_time:
                self.add_error(
                    'scheduled_publish_time',
                    _('Scheduled publish time is required when status is "Scheduled".')
                )
            elif scheduled_time <= timezone.now():
                self.add_error(
                    'scheduled_publish_time',
                    _('Scheduled publish time must be in the future.')
                )

        return cleaned_data
