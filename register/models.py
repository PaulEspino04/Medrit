from django.db import models
from django.contrib.auth.hashers import make_password, check_password
from django.utils import timezone

class Usuarios(models.Model):  
    id_usuario = models.AutoField(primary_key=True)
    nombre_completo = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)
    cedula = models.CharField(max_length=8, unique=True)
    
    # 🔹 Campos con valores por defecto que necesitas
    foto_perfil = models.TextField(default='home/static/home/images/default_picture.jpg')  # o la URL/path por defecto que uses
    fecha_registro = models.DateTimeField(auto_now_add=True)
    estado_cuenta = models.CharField(max_length=20, default='activo')
    last_seen = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'usuarios'
    
    def __str__(self):
        return f"{self.nombre_completo} - {self.cedula}"
    
    def set_password(self, raw_password):
        self.password = make_password(raw_password)
    
    def check_password(self, raw_password):
        return check_password(raw_password, self.password)