from django import forms
from .models import UserRegistrationModel

class UserRegistrationForm(forms.ModelForm):

    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Enter password',
        }),
        min_length=6
    )

    class Meta:
        model = UserRegistrationModel
        exclude = ['status']  # ✅ auto set to 'waiting'

    # ✅ UNIQUE VALIDATIONS
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if UserRegistrationModel.objects.filter(email=email).exists():
            raise forms.ValidationError("Email already exists")
        return email

    def clean_mobile(self):
        mobile = self.cleaned_data.get('mobile')
        if UserRegistrationModel.objects.filter(mobile=mobile).exists():
            raise forms.ValidationError("Mobile already exists")
        return mobile

    def clean_loginid(self):
        loginid = self.cleaned_data.get('loginid')
        if UserRegistrationModel.objects.filter(loginid=loginid).exists():
            raise forms.ValidationError("Login ID already exists")
        return loginid