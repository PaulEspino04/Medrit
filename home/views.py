from django.shortcuts import render, redirect
from .utils import usuarios_online
from register.models import Usuarios  # 👈 Añadir esta importación

def home_view(request):
    # ❗ Usar los nombres EXACTOS de la sesión
    usuario_id = request.session.get("usuario_id")
    usuario_cedula = request.session.get("usuario_cedula")
    usuario_nombre = request.session.get("usuario_nombre")

    # Si no hay sesión, redirigir al login
    if not usuario_id:
        return redirect("login_view")

    # Obtener usuario actual para excluirlo de la lista
    try:
        usuario_actual = Usuarios.objects.get(id_usuario=usuario_id)
    except Usuarios.DoesNotExist:
        return redirect("login_view")

    # Filtrar usuarios online para excluir al usuario actual
    online_all = usuarios_online()
    online_users = [user for user in online_all if user.id_usuario != usuario_actual.id_usuario]

    context = {
        "online_users": online_users,
        "nombre": usuario_nombre,
        "cedula": usuario_cedula,
        "usuario_actual": usuario_actual,
        "room_name": "general"
    }

    return render(request, "home/index.html", context)