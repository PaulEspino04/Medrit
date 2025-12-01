from django.utils.timezone import now
from register.models import Usuarios

class OnlineNowMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user_id = request.session.get("usuario_id")

        if user_id:
            try:
                usuario = Usuarios.objects.get(id_usuario=user_id)
                usuario.last_seen = now()
                usuario.save(update_fields=["last_seen"])
            except Usuarios.DoesNotExist:
                pass

        return self.get_response(request)
