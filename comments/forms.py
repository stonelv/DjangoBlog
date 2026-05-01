from django import forms
from django.forms import ModelForm
from django.utils.translation import gettext_lazy as _

from .models import Comment


class CommentForm(ModelForm):
    parent_comment_id = forms.IntegerField(
        widget=forms.HiddenInput, required=False)
    nickname = forms.CharField(
        label=_('昵称'),
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': _('请输入昵称')})
    )
    email = forms.EmailField(
        label=_('邮箱'),
        required=False,
        widget=forms.EmailInput(attrs={'placeholder': _('请输入邮箱')})
    )

    class Meta:
        model = Comment
        fields = ['body', 'nickname', 'email']

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if self.user and self.user.is_authenticated:
            self.fields['nickname'].widget = forms.HiddenInput()
            self.fields['email'].widget = forms.HiddenInput()
            self.fields['nickname'].required = False
            self.fields['email'].required = False
        else:
            self.fields['nickname'].required = True
            self.fields['email'].required = True

    def clean(self):
        cleaned_data = super().clean()

        if not self.user or not self.user.is_authenticated:
            nickname = cleaned_data.get('nickname')
            email = cleaned_data.get('email')

            if not nickname:
                self.add_error('nickname', _('请输入昵称'))
            if not email:
                self.add_error('email', _('请输入邮箱'))

        return cleaned_data
