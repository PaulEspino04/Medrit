from django.contrib import admin
from django.urls import path
from login import views as login_views
from home import views as home_views
from register import views as registro_views
from stream import views as stream_views
from chat import views as chat_views

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # 🔥 ORDEN CORRECTO: URLs específicas primero, genéricas al final
    
    # Login/Logout
    path('', login_views.login_view, name="login_view"),
    path('logout/', login_views.logout_view, name="logout"),
    
    # Register
    path('register/', registro_views.registro, name="register"),
    
    # Home
    path('home/', home_views.home_view, name="home"),
    
    # Stream
    path('stream/', stream_views.stream, name="stream"),
    
    # Chat endpoints
    path('enviar_mensaje/', chat_views.enviar_mensaje, name='enviar_mensaje'),
    path('obtener_mensajes/', chat_views.obtener_mensajes, name='obtener_mensajes'),
    path('marcar_leido/', chat_views.marcar_como_leido, name='marcar_leido'),
    
    # 🔥 CHAT ROOM DEBE IR AL FINAL - es la URL más genérica
    path('chat/<str:room_name>/', chat_views.chat_room, name='chat_room'),
]