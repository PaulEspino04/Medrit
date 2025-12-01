from django.contrib.sessions.models import Session
from register.models import Usuarios
from django.utils import timezone

def usuarios_online():
    usuarios_unicos = set()
    usuarios_final = []

    # Obtener sesiones activas
    sesiones = Session.objects.filter(expire_date__gt=timezone.now())

    for ses in sesiones:
        try:
            data = ses.get_decoded()

            # 👇 Buscar por los nombres EXACTOS que guardas en login
            usuario_id = data.get("usuario_id")
            usuario_cedula = data.get("usuario_cedula")
            usuario_nombre = data.get("usuario_nombre")

            # Si no hay datos de usuario, continuar
            if not usuario_id:
                continue

            # Buscar usuario en la base de datos por ID
            usr = Usuarios.objects.get(id_usuario=usuario_id)

            # Evitar duplicados usando el ID del usuario
            if usr.id_usuario not in usuarios_unicos:
                usuarios_unicos.add(usr.id_usuario)
                usuarios_final.append(usr)

        except Usuarios.DoesNotExist:
            continue
        except Exception as e:
            print("ERROR usuarios_online:", e)
            continue

    return usuarios_final