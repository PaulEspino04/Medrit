from django.shortcuts import render, redirect
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from .models import Mensaje
from register.models import Usuarios

def chat_room(request, room_name):
    # ❗ Usar el nombre exacto de la sesión
    usuario_id = request.session.get("usuario_id")
    if not usuario_id:
        return redirect("login_view")

    try:
        usuario_actual = Usuarios.objects.get(id_usuario=usuario_id)
    except Usuarios.DoesNotExist:
        return redirect("login_view")

    try:
        # room_name es la cédula del otro usuario
        otro = Usuarios.objects.get(cedula=room_name)
    except Usuarios.DoesNotExist:
        return HttpResponse("Usuario no encontrado", status=404)

    # Crear room name consistente (ordenado alfabéticamente)
    participantes = sorted([str(usuario_actual.cedula), str(room_name)])
    room_id = f"{participantes[0]}_{participantes[1]}"

    # Obtener mensajes entre los dos usuarios
    mensajes = Mensaje.objects.filter(
        id_emisor__in=[usuario_actual, otro],
        id_receptor__in=[usuario_actual, otro]
    ).select_related('id_emisor', 'id_receptor').order_by("fecha_envio")

    # Obtener el último ID de mensaje para inicializar
    ultimo_mensaje_id = mensajes.last().id_mensaje if mensajes else 0

    return render(request, "chat/chat.html", {
        "room_name": room_id,
        "mensajes": mensajes,
        "usuario": usuario_actual,
        "otro_usuario": otro,
        "ultimo_mensaje_id": ultimo_mensaje_id,
    })

@csrf_exempt
def enviar_mensaje(request):
    print("🔍 ENVIAR_MENSAJE - Iniciando...")
    
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    try:
        data = json.loads(request.body)
        print(f"🔍 ENVIAR_MENSAJE - Datos recibidos: {data}")
        
        contenido = data.get('contenido', '').strip()
        room_name = data.get('room_name', '').strip()  # 🔥 CAMBIÉ 'sala' por 'room_name'
        
        # ❗ Usar el nombre exacto de la sesión
        usuario_id = request.session.get('usuario_id')
        
        print(f"🔍 ENVIAR_MENSAJE - contenido: '{contenido}', room_name: '{room_name}', usuario_id: {usuario_id}")
        
        if not contenido:
            return JsonResponse({'error': 'El mensaje no puede estar vacío'}, status=400)
        
        if not room_name:
            return JsonResponse({'error': 'Room name es requerido'}, status=400)
            
        if not usuario_id:
            return JsonResponse({'error': 'No autenticado'}, status=401)
        
        # Obtener usuario actual
        usuario_actual = Usuarios.objects.get(id_usuario=usuario_id)
        user1_cedula, user2_cedula = room_name.split('_')
        
        # Determinar receptor
        if usuario_actual.cedula == user1_cedula:
            receptor = Usuarios.objects.get(cedula=user2_cedula)
        else:
            receptor = Usuarios.objects.get(cedula=user1_cedula)
        
        # Crear mensaje
        mensaje = Mensaje.objects.create(
            id_emisor=usuario_actual,
            id_receptor=receptor,
            contenido=contenido
        )
        
        print(f"✅ ENVIAR_MENSAJE - Mensaje creado ID: {mensaje.id_mensaje}")
        
        return JsonResponse({
            'success': True,
            'id_mensaje': mensaje.id_mensaje,
            'contenido': mensaje.contenido,
            'fecha_envio': mensaje.fecha_envio.isoformat(),
            'leido': mensaje.leido
        })
        
    except Usuarios.DoesNotExist:
        print("❌ ENVIAR_MENSAJE - Usuario no encontrado")
        return JsonResponse({'error': 'Usuario no encontrado'}, status=404)
    except Exception as e:
        print(f"❌ ENVIAR_MENSAJE - Error: {e}")
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def obtener_mensajes(request):
    print("🔍 OBTENER_MENSAJES - Iniciando...")
    
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    try:
        data = json.loads(request.body)
        print(f"🔍 OBTENER_MENSAJES - Datos recibidos: {data}")
        
        room_name = data.get('room_name', '').strip()  # 🔥 CAMBIÉ 'sala' por 'room_name'
        usuario_id = request.session.get('usuario_id')
        ultimo_mensaje_id = data.get('ultimo_mensaje_id', 0)
        
        print(f"🔍 OBTENER_MENSAJES - room_name: '{room_name}', usuario_id: {usuario_id}, ultimo_id: {ultimo_mensaje_id}")
        
        if not room_name:
            return JsonResponse({'error': 'Room name es requerido'}, status=400)
            
        if not usuario_id:
            return JsonResponse({'error': 'No autenticado'}, status=401)
        
        usuario_actual = Usuarios.objects.get(id_usuario=usuario_id)
        user1_cedula, user2_cedula = room_name.split('_')
        
        # Obtener el otro usuario
        if usuario_actual.cedula == user1_cedula:
            otro = Usuarios.objects.get(cedula=user2_cedula)
        else:
            otro = Usuarios.objects.get(cedula=user1_cedula)
        
        # Obtener mensajes nuevos
        mensajes = Mensaje.objects.filter(
            id_emisor__in=[usuario_actual, otro],
            id_receptor__in=[usuario_actual, otro],
            id_mensaje__gt=ultimo_mensaje_id
        ).select_related('id_emisor', 'id_receptor').order_by("fecha_envio")
        
        # Marcar mensajes como leídos (solo los del otro usuario dirigidos a mí)
        mensajes.filter(id_receptor=usuario_actual, id_emisor=otro, leido=False).update(leido=True)
        
        mensajes_data = []
        for mensaje in mensajes:
            mensajes_data.append({
                'id_mensaje': mensaje.id_mensaje,
                'contenido': mensaje.contenido,
                'fecha_envio': mensaje.fecha_envio.isoformat(),
                'leido': mensaje.leido,
                'es_mio': mensaje.id_emisor.id_usuario == usuario_actual.id_usuario,
                'usuario_nombre': mensaje.id_emisor.nombre_completo  # 🔥 AGREGADO
            })
        
        nuevo_ultimo_id = mensajes.last().id_mensaje if mensajes else ultimo_mensaje_id
        
        print(f"✅ OBTENER_MENSAJES - {len(mensajes_data)} mensajes encontrados")
        
        return JsonResponse({
            'success': True,
            'mensajes': mensajes_data,
            'ultimo_mensaje_id': nuevo_ultimo_id
        })
        
    except Usuarios.DoesNotExist:
        print("❌ OBTENER_MENSAJES - Usuario no encontrado")
        return JsonResponse({'error': 'Usuario no encontrado'}, status=404)
    except Exception as e:
        print(f"❌ OBTENER_MENSAJES - Error: {e}")
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def marcar_como_leido(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            mensaje_id = data.get('mensaje_id')
            usuario_id = request.session.get('usuario_id')
            
            if not all([mensaje_id, usuario_id]):
                return JsonResponse({'error': 'Datos incompletos'}, status=400)
            
            mensaje = Mensaje.objects.get(id_mensaje=mensaje_id)
            if mensaje.id_receptor.id_usuario == int(usuario_id):
                mensaje.leido = True
                mensaje.save()
            
            return JsonResponse({'success': True})
            
        except Mensaje.DoesNotExist:
            return JsonResponse({'error': 'Mensaje no encontrado'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Método no permitido'}, status=405)