from django import forms
from django.contrib.auth.models import User
from .models import Profile

class LoginForm(forms.Form):
    rfc = forms.CharField(max_length=13, label="RFC")
    curp = forms.CharField(max_length=18, label="CURP")

class RegisterForm(forms.ModelForm):
    nombre = forms.CharField(max_length=150, label="Nombre")
    correo = forms.EmailField(label="Correo")
    rfc = forms.CharField(max_length=13, label="RFC")
    curp = forms.CharField(max_length=18, label="CURP")
    password = forms.CharField(widget=forms.PasswordInput, label="Contraseña")

    class Meta:
        model = User
        fields = ("username", "email", "password")  # username lo usamos internamente

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        user.username = self.cleaned_data["rfc"]  # usamos RFC como username
        user.email = self.cleaned_data["correo"]
        if commit:
            user.save()
            Profile.objects.create(
                user=user,
                rfc=self.cleaned_data["rfc"],
                curp=self.cleaned_data["curp"]
            )
        return user
