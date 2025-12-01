import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import Mensaje, Usuarios

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        try:
            print("=" * 50)
            print("🎯 CONNECT - Iniciando conexión WebSocket")
            
            self.room_name = self.scope['url_route']['kwargs']['room_name']
            self.room_group_name = f'chat_{self.room_name}'
            
            print(f"🎯 Room name: {self.room_name}")
            print(f"🎯 Room group: {self.room_group_name}")
            print(f"🎯 Scope keys: {list(self.scope.keys())}")
            
            # Join room group
            await self.channel_layer.group_add(
                self.room_group_name,
                self.channel_name
            )
            
            await self.accept()
            print(f"✅ WebSocket CONECTADO EXITOSAMENTE: {self.room_name}")
            print("=" * 50)
            
        except Exception as e:
            print(f"❌ ERROR en connect: {e}")
            print("=" * 50)
            await self.close()

    async def disconnect(self, close_code):
        print(f"❌ WebSocket DESCONECTADO: Código {close_code}")
        try:
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
            print("✅ Grupo abandonado correctamente")
        except Exception as e:
            print(f"❌ Error en disconnect: {e}")

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            message_type = data.get('type')
            user_cedula = data.get('user')
            
            print(f"📨 Mensaje recibido - Tipo: {message_type}, Usuario: {user_cedula}")

            if message_type == 'message':
                message_content = data['message']
                print(f"💬 Contenido del mensaje: {message_content}")
                
                # Guardar mensaje en la base de datos
                mensaje_obj = await self.save_message(user_cedula, message_content)
                
                if mensaje_obj:
                    # Enviar mensaje al grupo
                    await self.channel_layer.group_send(
                        self.room_group_name,
                        {
                            'type': 'chat_message',
                            'message': message_content,
                            'user': user_cedula,
                            'id': mensaje_obj.id_mensaje,
                            'leido': mensaje_obj.leido
                        }
                    )
                    print(f"💾 Mensaje guardado en DB: {mensaje_obj.id_mensaje}")
                else:
                    print("❌ No se pudo guardar el mensaje en la DB")
                
            elif message_type == 'typing':
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'typing_indicator',
                        'user': user_cedula,
                        'is_typing': data.get('is_typing', True)
                    }
                )
                print(f"⌨️ Typing indicator: {user_cedula} - {data.get('is_typing', True)}")
                
            elif message_type == 'seen':
                mensaje_id = data['id']
                await self.mark_as_read(mensaje_id)
                
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'message_seen',
                        'id': mensaje_id,
                        'user': user_cedula
                    }
                )
                print(f"👀 Mensaje visto: {mensaje_id}")
                
        except Exception as e:
            print(f"❌ Error en receive: {e}")

    async def chat_message(self, event):
        """Handler para mensajes de chat"""
        try:
            await self.send(text_data=json.dumps({
                'type': 'message',
                'message': event['message'],
                'user': event['user'],
                'id': event['id'],
                'leido': event['leido']
            }))
            print(f"📤 Mensaje enviado al grupo: {event['id']}")
        except Exception as e:
            print(f"❌ Error enviando chat_message: {e}")

    async def typing_indicator(self, event):
        """Handler para indicadores de typing"""
        try:
            await self.send(text_data=json.dumps({
                'type': 'typing',
                'user': event['user'],
                'is_typing': event['is_typing']
            }))
        except Exception as e:
            print(f"❌ Error enviando typing_indicator: {e}")

    async def message_seen(self, event):
        """Handler para mensajes vistos"""
        try:
            await self.send(text_data=json.dumps({
                'type': 'seen',
                'id': event['id'],
                'user': event['user']
            }))
        except Exception as e:
            print(f"❌ Error enviando message_seen: {e}")

    @database_sync_to_async
    def save_message(self, user_cedula, content):
        """Guardar mensaje en la base de datos"""
        try:
            print(f"💾 Intentando guardar mensaje de {user_cedula}")
            # Obtener usuarios basado en el room_name
            user1_cedula, user2_cedula = self.room_name.split('_')
            
            emisor = Usuarios.objects.get(cedula=user_cedula)
            
            # Determinar quién es el receptor
            if user_cedula == user1_cedula:
                receptor = Usuarios.objects.get(cedula=user2_cedula)
            else:
                receptor = Usuarios.objects.get(cedula=user1_cedula)
            
            mensaje = Mensaje.objects.create(
                id_emisor=emisor,
                id_receptor=receptor,
                contenido=content
            )
            print(f"✅ Mensaje guardado: ID {mensaje.id_mensaje}")
            return mensaje
        except Exception as e:
            print(f"❌ Error guardando mensaje: {e}")
            return None

    @database_sync_to_async
    def mark_as_read(self, mensaje_id):
        """Marcar mensaje como leído"""
        try:
            mensaje = Mensaje.objects.get(id_mensaje=mensaje_id)
            mensaje.leido = True
            mensaje.save()
            print(f"👀 Mensaje {mensaje_id} marcado como leído")
        except Mensaje.DoesNotExist:
            print(f"⚠️ Mensaje {mensaje_id} no encontrado")