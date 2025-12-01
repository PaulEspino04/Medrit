import requests
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import make_password
from django.views.decorators.csrf import csrf_protect
from .models import Usuarios
import re
from difflib import SequenceMatcher
import unicodedata

@csrf_protect
def registro(request):
    if request.method == "POST":
        # Obtener datos del formulario
        nombre = request.POST.get("nombre", "").strip().upper()
        cedula = request.POST.get("cedula", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        
        print(f"🔍 Datos recibidos: {nombre}, {cedula}, {email}")
        
        # 🔹 1. Validar campos vacíos
        if not all([nombre, cedula, email, password]):
            messages.error(request, "Todos los campos son obligatorios.")
            return render(request, "register/index.html")
        
        # 🔹 2. Validar formato de cédula
        if not validar_formato_cedula(cedula):
            messages.error(request, "La cédula debe contener exactamente 8 dígitos numéricos válidos.")
            return render(request, "register/index.html")
        
        # 🔹 3. Validar formato de email
        if not validar_email(email):
            messages.error(request, "El formato del email no es válido.")
            return render(request, "register/index.html")
        
        # 🔹 4. Validar fortaleza de contraseña
        if not validar_password(password):
            messages.error(request, "La contraseña debe tener al menos 8 caracteres, incluir mayúsculas, minúsculas y números.")
            return render(request, "register/index.html")
        
        # 🔹 5. Verificar duplicados en NUESTRA base de datos
        try:
            if Usuarios.objects.filter(cedula=cedula).exists():
                messages.error(request, "❌ Esta cédula ya está registrada en el sistema.")
                return render(request, "register/index.html")
                
            if Usuarios.objects.filter(email=email).exists():
                messages.error(request, "❌ Este email ya está registrado en el sistema.")
                return render(request, "register/index.html")
        except Exception as e:
            messages.error(request, "Error verificando datos existentes.")
            return render(request, "register/index.html")
        
        # 🔹 6. Verificar cédula con la API de la SEP
        resultado_api = verificar_cedula_api(cedula, nombre)
        if not resultado_api["existe"]:
            messages.error(request, resultado_api["mensaje"])
            return render(request, "register/index.html")
        
        # 🔹 7. Validar que sea del área médica
        if not resultado_api["es_medico"]:
            messages.error(request, "❌ Solo se permiten registros de profesionales del área médica y de la salud.")
            return render(request, "register/index.html")
        
        # 🔹 8. Validar similitud del nombre
        if not resultado_api["nombre_coincide"]:
            messages.error(request, f"❌ El nombre ingresado no coincide con el registrado en la cédula profesional. Nombre registrado en la SEP: {resultado_api['nombre_real']}")
            return render(request, "register/index.html")
        
        # 🔹 9. Guardar usuario en la base de datos (SOLO los campos básicos)
        try:
            usuario = Usuarios(
                nombre_completo=nombre,
                email=email,
                cedula=cedula
            )
            usuario.password = make_password(password)
            usuario.save()
            
            print(f"✅ Usuario guardado: {usuario.id_usuario}")
            messages.success(request, resultado_api["mensaje"])
            return redirect("login_view")
            
        except Exception as e:
            print(f"❌ Error al guardar: {e}")
            messages.error(request, f"Error al registrar usuario: {str(e)}")
            return render(request, "register/index.html")
    
    return render(request, "register/index.html")

def verificar_cedula_api(cedula, nombre_solicitado):
    """
    Verifica si la cédula existe usando la API de RapidAPI
    y valida que sea del área médica y que el nombre coincida
    """
    try:
        url = "https://cedulas-profesionales-sep.p.rapidapi.com/api/v1/sep/cedula"
        
        querystring = {"cedula": cedula}
        
        headers = {
            "x-rapidapi-key": "61d981f04dmsh85787e5982994a6p1bbef5jsnf4ed45419823",
            "x-rapidapi-host": "cedulas-profesionales-sep.p.rapidapi.com"
        }
        
        print(f"🔍 Verificando cédula {cedula} con API...")
        response = requests.get(url, headers=headers, params=querystring, timeout=15)
        
        print(f"📡 Respuesta API - Status: {response.status_code}")
        
        if response.status_code == 200:
            datos = response.json()
            print(f"📊 Datos API: {datos}")
            
            if isinstance(datos, dict) and datos.get('success') == True:
                lista_datos = datos.get('data', [])
                if isinstance(lista_datos, list) and len(lista_datos) > 0:
                    info_cedula = lista_datos[0]
                    
                    # 🔹 CONSTRUIR NOMBRE COMPLETO CORRECTAMENTE según la estructura real
                    nombre_real = construir_nombre_completo(info_cedula)
                    profesion = info_cedula.get('profesion', '')
                    
                    print(f"👤 Nombre real de API: {nombre_real}")
                    print(f"🎓 Profesión: {profesion}")
                    
                    # 🔹 VALIDACIONES
                    es_medico = es_profesion_medica(profesion)
                    nombre_coincide = validar_similitud_nombre(nombre_solicitado, nombre_real)
                    
                    if es_medico and nombre_coincide:
                        mensaje = f"✅ Registro exitoso. Cédula profesional verificada - {nombre_real}"
                        if profesion:
                            mensaje += f" - {profesion}"
                        
                        return {
                            "existe": True,
                            "es_medico": True,
                            "nombre_coincide": True,
                            "nombre_real": nombre_real,
                            "mensaje": mensaje
                        }
                    else:
                        mensaje_error = "Cédula encontrada pero "
                        if not es_medico:
                            mensaje_error += "no es del área médica"
                        if not nombre_coincide:
                            if not es_medico:
                                mensaje_error += " y "
                            mensaje_error += "el nombre no coincide"
                        
                        return {
                            "existe": True,
                            "es_medico": es_medico,
                            "nombre_coincide": nombre_coincide,
                            "nombre_real": nombre_real,
                            "mensaje": mensaje_error
                        }
                else:
                    return {
                        "existe": False,
                        "es_medico": False,
                        "nombre_coincide": False,
                        "mensaje": "❌ La cédula no existe en el registro de la SEP"
                    }
            else:
                return {
                    "existe": False,
                    "es_medico": False,
                    "nombre_coincide": False,
                    "mensaje": "❌ La cédula no existe en el registro de la SEP"
                }
                
        elif response.status_code == 404:
            return {
                "existe": False,
                "es_medico": False,
                "nombre_coincide": False,
                "mensaje": "❌ La cédula no existe en el registro de la SEP"
            }
        else:
            return {
                "existe": False,
                "es_medico": False,
                "nombre_coincide": False,
                "mensaje": f"⚠️ Error del servicio (Código: {response.status_code})"
            }
            
    except requests.exceptions.Timeout:
        return {
            "existe": False,
            "es_medico": False,
            "nombre_coincide": False,
            "mensaje": "⏰ Tiempo de espera agotado. Intente nuevamente."
        }
    except requests.exceptions.ConnectionError:
        return {
            "existe": False,
            "es_medico": False, 
            "nombre_coincide": False,
            "mensaje": "🌐 Error de conexión. Verifique su internet."
        }
    except Exception as e:
        return {
            "existe": False,
            "es_medico": False,
            "nombre_coincide": False,
            "mensaje": f"⚠️ Error en la verificación: {str(e)}"
        }

def construir_nombre_completo(info_cedula):
    """
    Construye el nombre completo según la estructura real de la API:
    PRIMER_APELLIDO SEGUNDO_APELLIDO NOMBRE
    """
    nombre = info_cedula.get('nombre', '')
    primer_apellido = info_cedula.get('primerApellido', '')
    segundo_apellido = info_cedula.get('segundoApellido', '')
    
    # Construir nombre completo en formato: APELLIDO1 APELLIDO2 NOMBRE(S)
    partes_nombre = []
    if primer_apellido:
        partes_nombre.append(primer_apellido.upper())
    if segundo_apellido:
        partes_nombre.append(segundo_apellido.upper())
    if nombre:
        partes_nombre.append(nombre.upper())
    
    nombre_completo = ' '.join(partes_nombre)
    print(f"🔨 Nombre construido: {nombre_completo}")
    return nombre_completo

def es_profesion_medica(profesion):
    """
    Valida si la profesión pertenece al área médica o de la salud
    usando la lista completa de especialidades
    """
    if not profesion:
        return False
    
    profesion_upper = profesion.upper()
    print(f"🔍 Validando profesión: {profesion_upper}")
    
    # LISTA COMPLETA DE ESPECIALIDADES MÉDICAS EN MAYÚSCULAS
    especialidades_medicas = [
        # LICENCIATURAS / GRADOS PROFESIONALES
        "MÉDICO CIRUJANO",
        "MÉDICO CIRUJANO Y PARTERO", 
        "MÉDICO GENERAL",
        "MEDICINA",
        "LICENCIATURA EN ENFERMERÍA",
        "ENFERMERA",
        "ENFERMERO",
        "LICENCIATURA EN NUTRICIÓN HUMANA",
        "LICENCIATURA EN QUÍMICO FARMACÉUTICO BIOLOGO",
        "QUÍMICO FARMACÉUTICO",
        "LICENCIATURA EN TERAPIA FÍSICA",
        "FISIOTERAPIA",
        "LICENCIATURA EN ODONTOLOGÍA",
        "CIRUGÍA DENTAL",
        "LICENCIATURA EN BIOQUÍMICA CLÍNICA",
        "LICENCIATURA EN RADIOLOGÍA",
        "TÉCNICO EN RAYOS X",
        "LICENCIATURA EN PSICOLOGÍA",
        "PSICOLOGÍA CLÍNICA",
        "NEUROPSICOLOGÍA",
        "LICENCIATURA EN MEDICINA VETERINARIA Y ZOOTECNIA",
        "QUÍMICO CLÍNICO",
        "BIOTECNOLOGÍA CON APLICACIÓN EN SALUD",
        
        # ESPECIALIDADES MÉDICAS
        "ESPECIALIDAD EN ANESTESIOLOGÍA",
        "ESPECIALIDAD EN ANATOMÍA PATOLÓGICA",
        "ESPECIALIDAD EN PATOLOGÍA",
        "ESPECIALIDAD EN CARDIOLOGÍA",
        "ESPECIALIDAD EN CARDIOLOGÍA PEDIÁTRICA",
        "ESPECIALIDAD EN CIRUGÍA GENERAL",
        "ESPECIALIDAD EN CIRUGÍA PEDIÁTRICA",
        "ESPECIALIDAD EN CIRUGÍA CARDIOVASCULAR",
        "ESPECIALIDAD EN CIRUGÍA PLÁSTICA, ESTÉTICA Y REPARADORA",
        "ESPECIALIDAD EN CIRUGÍA ORTOPÉDICA Y TRAUMATOLOGÍA",
        "ESPECIALIDAD EN DERMATOLOGÍA",
        "ESPECIALIDAD EN GASTROENTEROLOGÍA Y ENDOSCOPÍA DIGESTIVA",
        "ESPECIALIDAD EN HEPATOLOGÍA CLÍNICA",
        "ESPECIALIDAD EN GERIATRÍA",
        "ESPECIALIDAD EN GINECOLOGÍA Y OBSTETRICIA",
        "ESPECIALIDAD EN HEMATOLOGÍA",
        "ESPECIALIDAD EN HEMATOLOGÍA PEDIÁTRICA",
        "ESPECIALIDAD EN HEMATOLOGÍA ONCOLÓGICA",
        "ESPECIALIDAD EN INFECTOLOGÍA",
        "ESPECIALIDAD EN INFECTOLOGÍA DE ADULTOS",
        "ESPECIALIDAD EN INFECTOLOGÍA PEDIÁTRICA",
        "ESPECIALIDAD EN ENDOCRINOLOGÍA",
        "ESPECIALIDAD EN ENDOCRINOLOGÍA PEDIÁTRICA",
        "ESPECIALIDAD EN MEDICINA INTERNA",
        "ESPECIALIDAD EN MEDICINA FAMILIAR",
        "ESPECIALIDAD EN MEDICINA FORENSE",
        "ESPECIALIDAD EN MEDICINA LEGAL",
        "ESPECIALIDAD EN MEDICINA DEL TRABAJO",
        "ESPECIALIDAD EN MEDICINA OCUPACIONAL",
        "ESPECIALIDAD EN MEDICINA DEL DEPORTE",
        "ESPECIALIDAD EN MEDICINA NUCLEAR",
        "ESPECIALIDAD EN MEDICINA CRÍTICA",
        "ESPECIALIDAD EN MEDICINA DEL ENFERMO EN ESTADO CRÍTICO",
        "ESPECIALIDAD EN MEDICINA DE URGENCIAS",
        "ESPECIALIDAD EN URGENCIAS MÉDICO-QUIRÚRGICAS",
        "ESPECIALIDAD EN NEFROLOGÍA",
        "ESPECIALIDAD EN NEUMOLOGÍA",
        "ESPECIALIDAD EN NEUMOLOGÍA PEDIÁTRICA",
        "ESPECIALIDAD EN NEUROCIRUGÍA",
        "ESPECIALIDAD EN NEUROLOGÍA",
        "ESPECIALIDAD EN ONCOLOGÍA CLÍNICA",
        "ESPECIALIDAD EN ONCOLOGÍA RADIOTERÁPICA",
        "ESPECIALIDAD EN RADIOTERAPIA",
        "ESPECIALIDAD EN OFTALMOLOGÍA",
        "ESPECIALIDAD EN OTORRINOLARINGOLOGÍA",
        "ESPECIALIDAD EN PATOLOGÍA CLÍNICA",
        "ESPECIALIDAD EN LABORATORIO CLÍNICO",
        "ESPECIALIDAD EN PEDIATRÍA",
        "ESPECIALIDAD EN GASTROENTEROLOGÍA PEDIÁTRICA",
        "ESPECIALIDAD EN PSIQUIATRÍA",
        "ESPECIALIDAD EN REHABILITACIÓN",
        "ESPECIALIDAD EN MEDICINA DE REHABILITACIÓN",
        "ESPECIALIDAD EN TOXICOLOGÍA CLÍNICA",
        "ESPECIALIDAD EN TOXICOLOGÍA FORENSE",
        "ESPECIALIDAD EN RADIOLOGÍA E IMAGEN DIAGNÓSTICA",
        "ESPECIALIDAD EN IMAGENOLOGÍA DIAGNÓSTICA Y TERAPÉUTICA",
        "ESPECIALIDAD EN DERMATOPATOLOGÍA",
        "ESPECIALIDAD EN HEPATOPATOLOGÍA",
        "ESPECIALIDAD EN HEPATOLOGÍA",
        "ESPECIALIDAD EN PATOLOGÍA FORENSE",
        "ESPECIALIDAD EN PARASITOLOGÍA E INMUNOLOGÍA",
        "ESPECIALIDAD EN INMUNOLOGÍA CLÍNICA",
        "ESPECIALIDAD EN MEDICINA ESCOLAR",
        "ESPECIALIDAD EN MEDICINA PARA LOS SERVICIOS RURALES DE SALUD",
        "ESPECIALIDAD EN CIRUGÍA TORÁCICA",
        "ESPECIALIDAD EN CIRUGÍA TORÁCICA CARDIOVASCULAR",
        "ESPECIALIDAD EN CARDIOLOGÍA INTERVENCIONISTA",
        "ESPECIALIDAD EN CIRUGÍA HEPATOBILIAR",
        "ESPECIALIDAD EN ONCOLOGÍA PEDIÁTRICA",
        
        # MAESTRÍAS
        "MAESTRÍA EN SALUD PÚBLICA",
        "MAESTRÍA EN SALUD PÚBLICA Y ADMINISTRACIÓN",
        "MAESTRÍA EN EPIDEMIOLOGÍA",
        "MAESTRÍA EN CIENCIAS FORENSES",
        "MAESTRÍA EN CIENCIAS EN MÉDICA FORENSE",
        "MAESTRÍA EN CIENCIAS BIOMÉDICAS",
        "MAESTRÍA EN BIOÉTICA",
        "MAESTRÍA EN INVESTIGACIÓN CLÍNICA",
        "MAESTRÍA EN GENÉTICA MÉDICA",
        "MAESTRÍA EN CIENCIAS GENÓMICAS APLICADAS A LA SALUD",
        "MAESTRÍA EN ADMINISTRACIÓN HOSPITALARIA",
        "MAESTRÍA EN GESTIÓN DE SERVICIOS DE SALUD",
        "MAESTRÍA EN TOXICOLOGÍA CLÍNICA",
        "MAESTRÍA EN TOXICOLOGÍA FORENSE",
        "MAESTRÍA EN REHABILITACIÓN",
        "MAESTRÍA EN TERAPIA FÍSICA",
        "MAESTRÍA EN NUTRICIÓN CLÍNICA",
        "MAESTRÍA EN FARMACOLOGÍA CLÍNICA",
        "MAESTRÍA EN CIENCIAS MÉDICAS",
        "MAESTRÍA EN INVESTIGACIÓN BIOMÉDICA",
        
        # DOCTORADOS
        "DOCTORADO EN CIENCIAS MÉDICAS",
        "DOCTORADO EN CIENCIAS EN SALUD",
        "DOCTORADO EN CIENCIAS BIOMÉDICAS",
        "DOCTORADO EN SALUD PÚBLICA",
        "DOCTORADO EN CIENCIAS FORENSES",
        "DOCTORADO EN INVESTIGACIÓN CLÍNICA",
        "DOCTORADO EN GENÓMICA",
        "DOCTORADO EN BIOINFORMÁTICA APLICADA A LA SALUD",
        "DOCTORADO EN EPIDEMIOLOGÍA",
        
        # OTRAS DENOMINACIONES
        "MEDICO LEGISTA",
        "ESPECIALIDAD EN MEDICINA LEGAL Y FORENSE",
        "MAESTRÍA EN CIENCIAS FORENSES",
        "PERITO EN MEDICINA FORENSE",
        "ESPECIALIDAD PARA SERVICIOS RURALES",
        "ESPECIALIDAD PARA SERVICIOS ESCOLARES"
    ]
    
    # Verificar si la profesión está en la lista completa
    for especialidad in especialidades_medicas:
        if especialidad in profesion_upper:
            print(f"✅ Profesión médica encontrada en lista: {especialidad}")
            return True
    
    # Búsqueda por palabras clave para casos donde no coincide exactamente
    palabras_clave_medicas = [
        "MÉDICO", "MEDICO", "DOCTOR", "CIRUJANO", "ENFERMER", 
        "ODONTÓLOGO", "ODONTOLOG", "PSICÓLOGO", "PSICOLOG",
        "NUTRIÓLOGO", "NUTRIOLOG", "FARMACÉUTICO", "FARMACEUT",
        "VETERINARIO", "VETERINARIA", "RADIÓLOGO", "RADIOLOG",
        "PATÓLOGO", "PATOLOG", "ANESTESIÓLOGO", "ANESTESIOLOG",
        "PEDIATRA", "GINECÓLOGO", "GINECOLOG", "CARDIÓLOGO", "CARDIOLOG",
        "DERMATÓLOGO", "DERMATOLOG", "GASTROENTERÓLOGO", "GASTROENTEROLOG",
        "NEUMÓLOGO", "NEUMOLOG", "NEFRÓLOGO", "NEFROLOG", "ONCÓLOGO", "ONCOLOG",
        "OFTALMÓLOGO", "OFTALMOLOG", "OTORRINOLARINGÓLOGO", "OTORRINOLARINGOLOG",
        "URÓLOGO", "UROLOG", "ORTOPEDISTA", "TRAUMATÓLOGO", "TRAUMATOLOG",
        "NEURÓLOGO", "NEUROLOG", "PSIQUIATRA", "ANESTESIÓLOGO", "ANESTESIOLOG",
        "ESPECIALIDAD", "MAESTRÍA", "DOCTORADO", "LICENCIATURA"
    ]
    
    for palabra in palabras_clave_medicas:
        if palabra in profesion_upper:
            print(f"✅ Palabra clave médica encontrada: {palabra}")
            return True
    
    print(f"❌ Profesión no reconocida como médica: {profesion_upper}")
    return False

def validar_similitud_nombre(nombre_solicitado, nombre_real):
    """
    Valida la similitud entre el nombre solicitado y el nombre real
    """
    if not nombre_real or not nombre_solicitado:
        return False
    
    # Normalizar nombres
    nombre_sol_norm = normalizar_nombre(nombre_solicitado)
    nombre_real_norm = normalizar_nombre(nombre_real)
    
    print(f"🔍 Comparando nombres:")
    print(f"   Solicitado: '{nombre_solicitado}' -> '{nombre_sol_norm}'")
    print(f"   Real: '{nombre_real}' -> '{nombre_real_norm}'")
    
    # Método 1: Similitud de secuencia
    similitud = SequenceMatcher(None, nombre_sol_norm, nombre_real_norm).ratio()
    print(f"   Similitud secuencial: {similitud:.2f}")
    
    # Método 2: Comparación por componentes
    componentes_sol = set(nombre_sol_norm.split())
    componentes_real = set(nombre_real_norm.split())
    
    print(f"   Componentes solicitado: {componentes_sol}")
    print(f"   Componentes real: {componentes_real}")
    
    if componentes_sol and componentes_real:
        coincidencias = componentes_sol.intersection(componentes_real)
        porcentaje_coincidencia = len(coincidencias) / max(len(componentes_sol), len(componentes_real))
        print(f"   Coincidencias: {coincidencias}")
        print(f"   Porcentaje coincidencia: {porcentaje_coincidencia:.2f}")
    else:
        porcentaje_coincidencia = 0
    
    # CRITERIO DE ACEPTACIÓN: 
    return similitud >= 0.7 or porcentaje_coincidencia >= 0.6

def normalizar_nombre(nombre):
    """
    Normaliza un nombre para comparación:
    - Convierte a mayúsculas
    - Elimina acentos y caracteres especiales
    - Elimina palabras irrelevantes
    """
    # Convertir a mayúsculas y eliminar espacios extra
    nombre = nombre.upper().strip()
    
    # Eliminar acentos usando unicodedata
    nombre = ''.join(
        c for c in unicodedata.normalize('NFD', nombre)
        if unicodedata.category(c) != 'Mn'
    )
    
    # Eliminar prefijos comunes y palabras irrelevantes
    palabras_irrelevantes = [
        'DR', 'DRA', 'DOCTOR', 'DOCTORA', 'LIC', 'LICENCIADO', 
        'LICENCIADA', 'ING', 'INGENIERO', 'INGENIERA', 'MTRO', 'MAESTRO',
        'MAESTRA', 'SR', 'SRA', 'SRTA', 'PROF', 'PROFESOR', 'PROFESORA'
    ]
    
    partes = nombre.split()
    partes_filtradas = [p for p in partes if p not in palabras_irrelevantes and len(p) > 1]
    
    return ' '.join(partes_filtradas)

def validar_formato_cedula(cedula):
    """
    Valida el formato de la cédula
    """
    if not re.match(r'^(\d{7}|\d{8})$', cedula):
        return False
    
    # Lista de cédulas obviamente inválidas
    cedulas_invalidas = [
        "00000000", "11111111", "22222222", "33333333",
        "44444444", "55555555", "66666666", "77777777",
        "88888888", "99999999", "12345678", "87654321",
        "01234567", "76543210"
    ]
    
    if cedula in cedulas_invalidas:
        return False
    
    return True

def validar_email(email):
    """
    Valida el formato del email
    """
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validar_password(password):
    """
    Valida la fortaleza de la contraseña
    """
    if len(password) < 8:
        return False
    
    # Debe tener al menos una mayúscula, una minúscula y un número
    if not re.search(r'[A-Z]', password):
        return False
    if not re.search(r'[a-z]', password):
        return False
    if not re.search(r'\d', password):
        return False
    
    return True