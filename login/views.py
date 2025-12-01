import re
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import check_password
from register.models import Usuarios
from home.utils import usuarios_online

def login_view(request):
    # Si ya está logueado, redirigir al home
    if 'usuario_id' in request.session:
        return redirect('home')
    
    if request.method == "POST":
        cedula = request.POST.get("cedula", "").strip()
        password = request.POST.get("password", "")

        if not cedula or not password:
            messages.error(request, "Cédula y contraseña son obligatorios")
            return render(request, "login/index.html")

        if not re.match(r'^(\d{7}|\d{8})$', cedula):
            messages.error(request, "La cédula debe tener 7 u 8 dígitos")
            return render(request, "login/index.html")

        try:
            # 🔥 CAMBIO IMPORTANTE: Usar get_object_or_404
            from django.shortcuts import get_object_or_404
            usuario = get_object_or_404(Usuarios, cedula=cedula)

            if check_password(password, usuario.password):
                # ✔ Crear sesión con TODOS los datos necesarios
                request.session['usuario_id'] = usuario.id_usuario
                request.session['usuario_nombre'] = usuario.nombre_completo
                request.session['usuario_cedula'] = usuario.cedula
                request.session['usuario_email'] = getattr(usuario, 'email', '')
                request.session.set_expiry(3600)  # 1 hora
                
                # Forzar guardado de sesión
                request.session.save()

                print(f"✅ LOGIN EXITOSO - Usuario: {usuario.nombre_completo}, ID: {usuario.id_usuario}")
                messages.success(request, f"Bienvenido/a {usuario.nombre_completo}!")
                return redirect("home")

            else:
                messages.error(request, "Contraseña incorrecta")
                return render(request, "login/index.html")

        except Exception as e:
            print(f"❌ ERROR LOGIN: {e}")
            messages.error(request, "Cédula no registrada o error del sistema")
            return render(request, "login/index.html")

    return render(request, "login/index.html")

def logout_view(request):
    """Cierra la sesión del usuario"""
    print("🔍 DEBUG LOGOUT - Sesión antes:", dict(request.session))
    
    try:
        # Método más robusto para limpiar sesión
        session_keys = list(request.session.keys())
        for key in session_keys:
            del request.session[key]
        
        request.session.flush()
        request.session.clear()
        
        print("✅ DEBUG LOGOUT - Sesión completamente limpiada")
        messages.success(request, "Sesión cerrada correctamente")
    except Exception as e:
        print(f"❌ DEBUG LOGOUT - Error: {e}")
        messages.error(request, "Error al cerrar sesión")
    
    return redirect('login_view')