from django.db import models
from register.models import Usuarios


class Mensaje(models.Model):
    id_mensaje = models.AutoField(primary_key=True)
    id_emisor = models.ForeignKey(
        Usuarios,
        on_delete=models.CASCADE,
        db_column="id_emisor",
        related_name="mensajes_enviados"
    )
    id_receptor = models.ForeignKey(
        Usuarios,
        on_delete=models.CASCADE,
        db_column="id_receptor",
        related_name="mensajes_recibidos"
    )
    contenido = models.TextField()
    fecha_envio = models.DateTimeField(auto_now_add=True)
    leido = models.BooleanField(default=False)

    class Meta:
        db_table = "mensajes"  # <--- Importantísimo
        ordering = ['fecha_envio']  # <--- NUEVO: Ordenar por fecha automáticamente

    def __str__(self):
        return f"{self.id_emisor.nombre_completo} → {self.id_receptor.nombre_completo}: {self.contenido[:30]}"