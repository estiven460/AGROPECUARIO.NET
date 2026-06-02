from django.db import models
from django.http import JsonResponse  
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
from django.db.models import Q, Sum
from .models import (
    Radicado, HoraRadicado, Usuario, Rol, EquipoEjecutor, ProgramaFormacion, 
    Competencia, CompetenciaPorPrograma, ResultadoAprendizaje, Ficha, Ambiente, 
    ProgramacionSemanal, Horario, Municipio
)
from django.utils import timezone
from datetime import datetime, timedelta

import json
import math
import time
import urllib.parse
import urllib.request
from django.views.decorators.csrf import csrf_exempt


# ============= FUNCIONES DE AUTENTICACIÓN =============

def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        # Buscar TODOS los usuarios con ese email (diferentes roles)
        usuarios = Usuario.objects.filter(email=email, activo=True).select_related('rol')
        
        if not usuarios.exists():
            messages.error(request, 'Usuario no encontrado o inactivo')
            return render(request, 'login.html')
        
        # Verificar contraseña para cada usuario
        usuario_valido = None
        for usuario in usuarios:
            if check_password(password, usuario.password_hash):
                usuario_valido = usuario
                break
        
        if usuario_valido:
            # Guardar en sesión el usuario actual
            request.session['usuario_id'] = usuario_valido.id_usuario
            request.session['usuario_nombre'] = usuario_valido.nombre
            request.session['usuario_rol'] = usuario_valido.rol.nombre_rol
            request.session['usuario_email'] = usuario_valido.email
            
            # Guardar TODOS los roles que tiene este usuario
            roles_usuario = []
            for u in usuarios:
                if check_password(password, u.password_hash):
                    roles_usuario.append({
                        'id': u.id_usuario,
                        'rol': u.rol.nombre_rol,
                        'equipo': u.equipo.nombre_equipo if u.equipo else None
                    })
            
            request.session['roles_usuario'] = roles_usuario
            request.session['multiple_roles'] = len(roles_usuario) > 1
            
            messages.success(request, f'¡Bienvenido {usuario_valido.nombre}!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Contraseña incorrecta')
    
    return render(request, 'login.html')



def registro_view(request):
    roles = Rol.objects.all()
    equipos = EquipoEjecutor.objects.filter(activo=True)
    
    # Obtener coordinadores y dinamizadores ya asignados
    coordinadores_asignados = Usuario.objects.filter(
        rol__nombre_rol='coordinador', 
        equipo__isnull=False,
        activo=True
    ).select_related('equipo')
    
    dinamizadores_asignados = Usuario.objects.filter(
        rol__nombre_rol='dinamizador',
        equipo__isnull=False,
        activo=True
    ).values_list('equipo_id', flat=True)
    
    # Crear un diccionario de coordinadores por equipo
    coordinador_por_equipo = {}
    for coord in coordinadores_asignados:
        if coord.equipo_id:
            coordinador_por_equipo[coord.equipo_id] = coord
    
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        numero_documento = request.POST.get('numero_documento')
        email = request.POST.get('email')
        telefono = request.POST.get('telefono')
        password = request.POST.get('password')
        rol_id = request.POST.get('rol')
        equipo_id = request.POST.get('equipo')
        tipo_vinculacion = request.POST.get('tipo_vinculacion')
        
        # Validar que no exista el mismo email con el mismo rol
        if Usuario.objects.filter(email=email, rol_id=rol_id).exists():
            messages.error(request, f'Ya existe un usuario con este email y el rol seleccionado.')
            return redirect('registro')
        
        # VALIDACIONES SEGÚN EL ROL
        rol = Rol.objects.get(id_rol=rol_id)
        
        # Si es coordinador, verificar que el equipo no tenga ya coordinador
        if rol.nombre_rol == 'coordinador' and equipo_id:
            if int(equipo_id) in [c.equipo_id for c in coordinadores_asignados if c.equipo_id]:
                messages.error(request, 'Este equipo ya tiene un coordinador asignado')
                return redirect('registro')
        
        # Si es dinamizador, verificar que el equipo no tenga ya dinamizador
        if rol.nombre_rol == 'dinamizador' and equipo_id:
            if int(equipo_id) in dinamizadores_asignados:
                messages.error(request, 'Este equipo ya tiene un dinamizador asignado')
                return redirect('registro')
        
        # Crear usuario base
        usuario = Usuario(
            nombre=nombre,
            numero_documento=numero_documento,
            email=email,
            telefono=telefono,
            password_hash=make_password(password),
            rol_id=rol_id,
            equipo_id=equipo_id if equipo_id else None,
        )
        
        # Asignar tipo de vinculación solo si es instructor
        if rol.nombre_rol == 'instructor' and tipo_vinculacion:
            usuario.tipo_vinculacion = tipo_vinculacion
        
        # ASIGNACIONES AUTOMÁTICAS SEGÚN EL ROL
        
        # 1. Si es DINAMIZADOR, asignarle automáticamente el coordinador del equipo
        if rol.nombre_rol == 'dinamizador' and equipo_id:
            equipo_id_int = int(equipo_id)
            if equipo_id_int in coordinador_por_equipo:
                usuario.coordinador = coordinador_por_equipo[equipo_id_int]
                messages.info(request, f'Se te ha asignado automáticamente a {coordinador_por_equipo[equipo_id_int].nombre} como coordinador')
        
        # 2. Si es INSTRUCTOR y seleccionó Sistemas (id_equipo=1), asignar Félix como dinamizador
        if rol.nombre_rol == 'instructor' and equipo_id == '1':
            try:
                felix = Usuario.objects.get(email='felix.rage@sena.edu.co', rol__nombre_rol='dinamizador', activo=True)
                usuario.dinamizador = felix
                usuario.coordinador = felix.coordinador
                messages.info(request, f'Se te ha asignado automáticamente a {felix.nombre} como dinamizador')
            except Usuario.DoesNotExist:
                messages.warning(request, 'No se encontró el dinamizador Félix. Contacta al administrador.')
            except Usuario.MultipleObjectsReturned:
                felix = Usuario.objects.filter(email='felix.rage@sena.edu.co', rol__nombre_rol='dinamizador', activo=True).first()
                usuario.dinamizador = felix
                usuario.coordinador = felix.coordinador
        
        # 3. Si es INSTRUCTOR y selecciona otro equipo, verificar si tiene dinamizador
        elif rol.nombre_rol == 'instructor' and equipo_id and equipo_id != '1':
            dinamizador_del_equipo = Usuario.objects.filter(
                equipo_id=equipo_id,
                rol__nombre_rol='dinamizador',
                activo=True
            ).first()
            
            if dinamizador_del_equipo:
                usuario.dinamizador = dinamizador_del_equipo
                usuario.coordinador = dinamizador_del_equipo.coordinador
                messages.info(request, f'Se te ha asignado automáticamente a {dinamizador_del_equipo.nombre} como dinamizador')
        
        try:
            usuario.save()
            messages.success(request, f'Registro exitoso como {rol.nombre_rol}. Ahora puedes iniciar sesión.')
            return redirect('login')
        except Exception as e:
            messages.error(request, f'Error al registrar: {str(e)}')
    
    # Preparar información de equipos para el template
    equipos_con_info = []
    for equipo in equipos:
        coordinador = coordinador_por_equipo.get(equipo.id_equipo)
        dinamizador = Usuario.objects.filter(
            equipo=equipo,
            rol__nombre_rol='dinamizador',
            activo=True
        ).first()
        
        equipo_info = {
            'id_equipo': equipo.id_equipo,
            'nombre_equipo': equipo.nombre_equipo,
            'tiene_coordinador': coordinador is not None,
            'tiene_dinamizador': dinamizador is not None,
            'coordinador_nombre': coordinador.nombre if coordinador else None,
            'dinamizador_nombre': dinamizador.nombre if dinamizador else None,
            'disponible_para_coordinador': not coordinador,
            'disponible_para_dinamizador': not dinamizador,
        }
        equipos_con_info.append(equipo_info)
    
    # Queryset de coordinadores y dinamizadores para los selects del template
    coordinadores = Usuario.objects.filter(
        rol__nombre_rol='coordinador',
        activo=True
    ).order_by('nombre')

    dinamizadores = Usuario.objects.filter(
        rol__nombre_rol='dinamizador',
        activo=True
    ).order_by('nombre')

    context = {
        'roles': roles,
        'equipos': equipos_con_info,
        'coordinadores': coordinadores,
        'dinamizadores': dinamizadores,
    }
    return render(request, 'registro.html', context)

def logout_view(request):
    request.session.flush()
    messages.success(request, 'Sesión cerrada exitosamente')
    return redirect('login')

def cambiar_rol_view(request):
    if request.method == 'POST':
        rol_id = request.POST.get('rol_id')
        
        try:
            nuevo_usuario = Usuario.objects.get(id_usuario=rol_id, activo=True)
            request.session['usuario_id'] = nuevo_usuario.id_usuario
            request.session['usuario_rol'] = nuevo_usuario.rol.nombre_rol
            messages.success(request, f'✓ Ahora estás viendo como {nuevo_usuario.rol.nombre_rol}')
        except Usuario.DoesNotExist:
            messages.error(request, 'Rol no válido')
    
    return redirect('dashboard')



def cargar_archivo_radicado_view(request, radicado_id):
    if 'usuario_id' not in request.session:
        messages.error(request, 'Debes iniciar sesión primero')
        return redirect('login')
    
    usuario_actual = Usuario.objects.get(id_usuario=request.session['usuario_id'])
    radicado = get_object_or_404(Radicado, id_radicado=radicado_id)
    
    if radicado.instructor != usuario_actual:
        messages.error(request, 'No tienes permiso para cargar archivo en este radicado')
        return redirect('listar_radicados')
    
    # Solo se puede cargar archivo si está aprobado
    if radicado.estado not in ['aprobado_dinamizador', 'aprobado_coordinador']:
        messages.error(request, 'El radicado debe estar aprobado para cargar el archivo soporte')
        return redirect('listar_radicados')
    
    # Verificar si ya se cargó el archivo
    if radicado.archivo_pdf:
        messages.warning(request, 'Ya se cargó un archivo para este radicado')
        return redirect('listar_radicados')
    
    if request.method == 'POST' and request.FILES.get('archivo_pdf'):
        archivo = request.FILES['archivo_pdf']
        
        if not archivo.name.endswith('.pdf'):
            messages.error(request, 'Solo se permiten archivos PDF')
            return redirect('cargar_archivo_radicado', radicado_id=radicado_id)
        
        # Guardar archivo
        import os
        from django.core.files.storage import default_storage
        from datetime import datetime
        
        nombre_archivo = f"radicados/{radicado.numero_radicado}_{datetime.now().strftime('%Y%m%d%H%M%S')}.pdf"
        ruta = default_storage.save(nombre_archivo, archivo)
        
        radicado.archivo_pdf = ruta
        radicado.fecha_carga_archivo = timezone.now()  # Usa el timezone importado
        radicado.save()
        
        # ===========================================
        # GUARDAR HORAS EN LA TABLA HoraRadicado
        # ===========================================
        # Importar el modelo dentro de la función
        from .models import HoraRadicado
        
        # Obtener el mes y año actual
        ahora = timezone.now()
        
        # Crear registro de horas del radicado
        hora_radicado = HoraRadicado(
            instructor=radicado.instructor,
            radicado=radicado,
            horas=radicado.total_horas,
            mes=ahora.month,
            año=ahora.year,
            created_at=ahora
        )
        hora_radicado.save()
        
        messages.success(
            request, 
            f'✅ Archivo cargado exitosamente.\n'
            f'📊 Se han sumado {radicado.total_horas} horas al instructor {radicado.instructor.nombre}.\n'
            f'📄 Radicado completado.'
        )
        return redirect('listar_radicados')
    
    context = {
        'user': usuario_actual,
        'radicado': radicado,
    }
    return render(request, 'cargar_archivo_radicado.html', context)

def puede_gestionar_fichas(usuario):
    """
    Verifica si el usuario puede gestionar fichas.
    Solo dinamizadores que NO sean de Bilingüismo (id_equipo=3) ni Transversal (id_equipo=2)
    """
    try:
        # Buscar el registro del usuario como dinamizador
        usuario_como_dinamizador = Usuario.objects.get(
            email=usuario.email,
            rol__nombre_rol='dinamizador',
            activo=True
        )
        # Equipos que NO pueden crear fichas: Bilingüismo (3) y Transversal (2)
        equipos_restringidos = [2, 3]  # Transversal y Bilingüismo
        return usuario_como_dinamizador.equipo_id not in equipos_restringidos
    except Usuario.DoesNotExist:
        return False


# ============= FUNCIONES DE RADICADOS =============

def listar_radicados_view(request):
    if 'usuario_id' not in request.session:
        messages.error(request, 'Debes iniciar sesión primero')
        return redirect('login')
    
    usuario_actual = Usuario.objects.get(id_usuario=request.session['usuario_id'])
    
    # Obtener todos los roles del usuario
    usuarios_mismo_email = Usuario.objects.filter(
        email=usuario_actual.email, 
        activo=True
    ).select_related('rol')
    
    roles_flat = [u.rol.nombre_rol for u in usuarios_mismo_email]
    
    vista = request.GET.get('vista')
    
    # Si no hay vista seleccionada, usar el rol activo
    if not vista:
        vista = usuario_actual.rol.nombre_rol
    
    # Filtrar según la vista
    if vista == 'instructor':
        radicados = Radicado.objects.filter(instructor=usuario_actual).order_by('-created_at')
        
    elif vista == 'dinamizador':
        try:
            usuario_como_dinamizador = Usuario.objects.get(
                email=usuario_actual.email,
                rol__nombre_rol='dinamizador',
                activo=True
            )
            radicados = Radicado.objects.filter(
                instructor__dinamizador=usuario_como_dinamizador,
                estado='pendiente'
            ).select_related('instructor', 'ficha').order_by('-created_at')
        except Usuario.DoesNotExist:
            radicados = Radicado.objects.none()
            
    elif vista == 'coordinador':
        try:
            usuario_como_coordinador = Usuario.objects.get(
                email=usuario_actual.email,
                rol__nombre_rol='coordinador',
                activo=True
            )
            radicados = Radicado.objects.filter(
                instructor__dinamizador__coordinador=usuario_como_coordinador,
                estado='pendiente'
            ).select_related('instructor', 'ficha').order_by('-created_at')
        except Usuario.DoesNotExist:
            radicados = Radicado.objects.none()
    else:
        radicados = Radicado.objects.none()
    
    # Agregar propiedad puede_ver_pdf a cada radicado
    for rad in radicados:
        rad.puede_ver_pdf = rad.puede_ver_pdf(usuario_actual)
        if rad.aprobado_por:
            rad.aprobado_por_nombre = rad.aprobado_por.nombre
            rad.aprobado_por_rol = rad.aprobado_por.rol.nombre_rol
    
    context = {
        'user': usuario_actual,
        'radicados': radicados,
        'roles_flat': roles_flat,
    }
    
    # ⚠️ IMPORTANTE: Siempre debe haber un return al final
    return render(request, 'listar_radicados.html', context)


def crear_radicado_view(request):
    if 'usuario_id' not in request.session:
        messages.error(request, 'Debes iniciar sesión primero')
        return redirect('login')
    
    usuario_actual = Usuario.objects.get(id_usuario=request.session['usuario_id'])
    
    if usuario_actual.rol.nombre_rol != 'instructor':
        messages.error(request, 'Solo los instructores pueden crear actividades adicionales')
        return redirect('dashboard')
    
    fichas = Ficha.objects.filter(activa=True).select_related('programa_formacion')
    
    if request.method == 'POST':
        # ===========================================
        # VALIDACIÓN: Verificar conflictos con programación existente
        # ===========================================
        fecha_inicio = request.POST.get('fecha_inicio')
        fecha_fin = request.POST.get('fecha_fin')
        horario_desde = request.POST.get('horario_desde')
        horario_hasta = request.POST.get('horario_hasta')
        dias_seleccionados = request.POST.get('dias_seleccionados', '')
        
        # Convertir fechas
        try:
            fecha_inicio_date = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            fecha_fin_date = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
        except ValueError:
            messages.error(request, 'Formato de fecha inválido')
            return redirect('crear_radicado')
        
        # Obtener días seleccionados como lista
        dias_list = dias_seleccionados.split(',') if dias_seleccionados else []
        
        # Mapeo de días a números (0=Lunes, 6=Domingo)
        dias_semana_map = {
            'LUN': 0, 'MAR': 1, 'MIE': 2, 'JUE': 3, 'VIE': 4, 'SAB': 5
        }
        
        # Buscar programaciones del instructor que coincidan con el rango de fechas
        programaciones_existentes = ProgramacionSemanal.objects.filter(
            instructor=usuario_actual,
            fecha_inicio_semana__lte=fecha_fin_date,
            fecha_fin_semana__gte=fecha_inicio_date
        ).select_related('ficha', 'resultado')
        
        conflictos = []
        
        # Verificar cada día en el rango de fechas
        fecha_actual = fecha_inicio_date
        while fecha_actual <= fecha_fin_date:
            # Obtener el nombre del día en español
            dia_nombre_es = fecha_actual.strftime('%A').upper()
            dia_map = {
                'MONDAY': 'LUN', 'TUESDAY': 'MAR', 'WEDNESDAY': 'MIE',
                'THURSDAY': 'JUE', 'FRIDAY': 'VIE', 'SATURDAY': 'SAB', 'SUNDAY': 'DOM'
            }
            dia_codigo = dia_map.get(fecha_actual.strftime('%A').upper(), '')
            
            # Si el día está seleccionado por el usuario
            if dia_codigo in dias_list:
                # Buscar si hay programación ese día
                for prog in programaciones_existentes:
                    dias_prog = prog.get_dias_list()
                    if dia_codigo in dias_prog:
                        # Verificar si el horario se solapa
                        hora_desde_obj = datetime.strptime(horario_desde, '%H:%M').time()
                        hora_hasta_obj = datetime.strptime(horario_hasta, '%H:%M').time()
                        
                        if prog.hora_desde and prog.hora_hasta:
                            if (hora_desde_obj < prog.hora_hasta and hora_hasta_obj > prog.hora_desde):
                                conflictos.append({
                                    'fecha': fecha_actual,
                                    'dia': dia_codigo,
                                    'horario_prog': f"{prog.hora_desde.strftime('%H:%M')} - {prog.hora_hasta.strftime('%H:%M')}",
                                    'ficha': prog.ficha_id,
                                    'resultado': prog.resultado.nombre_resultado[:50]
                                })
            
            fecha_actual += timedelta(days=1)
        
        # Si hay conflictos, mostrar error y no permitir crear
        if conflictos:
            mensaje = "❌ No puedes crear esta actividad adicional porque tienes programación de formación en los siguientes días/horarios:\n\n"
            for c in conflictos[:5]:  # Mostrar máximo 5 conflictos
                mensaje += f"• {c['fecha'].strftime('%d/%m/%Y')} ({c['dia']}): {c['horario_prog']}\n"
                mensaje += f"  - Ficha: {c['ficha']}\n"
            if len(conflictos) > 5:
                mensaje += f"\n... y {len(conflictos) - 5} conflictos más."
            messages.error(request, mensaje)
            return redirect('crear_radicado')
        
        # ===========================================
        # CREAR RADICADO (con los nuevos campos)
        # ===========================================
        ultimo = Radicado.objects.order_by('-id_radicado').first()
        nuevo_numero = f"RAD-{datetime.now().year}-{(ultimo.id_radicado + 1) if ultimo else 1}"
        
        radicado = Radicado(
            numero_radicado=nuevo_numero,
            nombre_radicado=request.POST.get('nombre_radicado'),
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            empresa=request.POST.get('empresa'),
            representante_empresa=request.POST.get('representante_empresa'),
            telefono_empresa=request.POST.get('telefono_empresa'),
            tema_asesoria=request.POST.get('tema_asesoria'),
            lugar=request.POST.get('lugar'),
            horario_desde=horario_desde,
            horario_hasta=horario_hasta,
            horas_por_dia=request.POST.get('horas_por_dia'),
            dias_seleccionados=dias_seleccionados,
            total_dias=request.POST.get('total_dias'),
            total_horas=request.POST.get('total_horas'),
            instructor=usuario_actual,
            ficha_id=request.POST.get('ficha') or None,
            creado_por=usuario_actual,
            estado='pendiente'
        )
        
        try:
            radicado.save()
            messages.success(request, f'✅ Actividad adicional {nuevo_numero} creada exitosamente. Esperando aprobación.')
            return redirect('listar_radicados')
        except Exception as e:
            messages.error(request, f'Error al crear: {str(e)}')
    
    context = {
        'user': usuario_actual,
        'fichas': fichas,
    }
    return render(request, 'crear_radicado.html', context)


def aprobar_radicado_view(request, radicado_id):
    if 'usuario_id' not in request.session:
        messages.error(request, 'Debes iniciar sesión primero')
        return redirect('login')
    
    usuario_actual = Usuario.objects.get(id_usuario=request.session['usuario_id'])
    radicado = get_object_or_404(Radicado, id_radicado=radicado_id)
    
    # Verificar si el usuario tiene rol de dinamizador (aunque no sea el activo)
    tiene_rol_dinamizador = Usuario.objects.filter(
        email=usuario_actual.email,
        rol__nombre_rol='dinamizador',
        activo=True
    ).exists()
    
    tiene_rol_coordinador = Usuario.objects.filter(
        email=usuario_actual.email,
        rol__nombre_rol='coordinador',
        activo=True
    ).exists()
    
    # Verificar permisos según el rol que tenga (no el activo)
    if tiene_rol_dinamizador:
        # Buscar el registro del usuario como dinamizador
        usuario_como_dinamizador = Usuario.objects.get(
            email=usuario_actual.email,
            rol__nombre_rol='dinamizador',
            activo=True
        )
        if not radicado.puede_aprobar_dinamizador(usuario_como_dinamizador):
            messages.error(request, 'No tienes permiso para aprobar este radicado')
            return redirect('listar_radicados')
            
    elif tiene_rol_coordinador:
        # Buscar el registro del usuario como coordinador
        usuario_como_coordinador = Usuario.objects.get(
            email=usuario_actual.email,
            rol__nombre_rol='coordinador',
            activo=True
        )
        if not radicado.puede_aprobar_coordinador(usuario_como_coordinador):
            messages.error(request, 'No tienes permiso para aprobar este radicado')
            return redirect('listar_radicados')
            
    else:
        messages.error(request, 'No tienes permiso para aprobar radicados')
        return redirect('dashboard')
    
    if request.method == 'POST':
        # Usar el usuario con el rol correspondiente para aprobar
        if tiene_rol_dinamizador:
            usuario_aprobador = Usuario.objects.get(
                email=usuario_actual.email,
                rol__nombre_rol='dinamizador',
                activo=True
            )
        else:
            usuario_aprobador = Usuario.objects.get(
                email=usuario_actual.email,
                rol__nombre_rol='coordinador',
                activo=True
            )
        
        radicado.aprobar(usuario_aprobador)
        
        # Mensaje según quién aprobó
        if tiene_rol_dinamizador:
            messages.success(
                request, 
                f'✅ Radicado {radicado.numero_radicado} aprobado por Dinamizador.\n'
                f'El instructor ahora puede cargar el archivo soporte.'
            )
        else:
            messages.success(
                request, 
                f'✅ Radicado {radicado.numero_radicado} aprobado por Coordinador.\n'
                f'El instructor ahora puede cargar el archivo soporte.'
            )
        
    return redirect('listar_radicados')




# ============= FUNCIONES DE DASHBOARD =============

def dashboard_view(request):
    """
    Vista principal del dashboard que maneja la lógica de diferentes roles de usuario.
    Muestra información específica según el rol del usuario (coordinador, dinamizador o instructor).
    """
    # Verificar si el usuario ha iniciado sesión
    if 'usuario_id' not in request.session:
        messages.error(request, 'Debes iniciar sesión primero')
        return redirect('login')
    
    # Obtener el usuario actual con sus relaciones relacionadas
    usuario_actual = Usuario.objects.select_related('rol', 'equipo', 'coordinador', 'dinamizador').get(
        id_usuario=request.session['usuario_id']
    )
    
    # Obtener roles_flat para el menú
    usuarios_mismo_email = Usuario.objects.filter(
        email=usuario_actual.email, 
        activo=True
    ).select_related('rol')
    
    # Crear lista de nombres de roles y verificar si hay múltiples roles
    roles_flat = [u.rol.nombre_rol for u in usuarios_mismo_email]
    multiple_roles = len(usuarios_mismo_email) > 1
    
    context = {
        'user': usuario_actual,
    
        'roles_flat': roles_flat,
        'multiple_roles': multiple_roles,
        'hoy': datetime.now().date(),
        'mes_actual': timezone.now(),
    }
    
    # Datos específicos según el rol ACTIVO
    # Datos específicos según el rol ACTIVO del usuario
    if usuario_actual.rol.nombre_rol == 'coordinador':
        context['dinamizadores'] = Usuario.objects.filter(
            coordinador=usuario_actual,
            rol__nombre_rol='dinamizador',
            activo=True
        ).select_related('equipo')
    
    elif usuario_actual.rol.nombre_rol == 'dinamizador':
        instructores = Usuario.objects.filter(
            dinamizador=usuario_actual,
            rol__nombre_rol='instructor',
            activo=True
        ).select_related('equipo', 'coordinador')
        
        # Calcular horas mensuales para cada instructor
        for instructor in instructores:
            horas_info = get_horas_totales_instructor(instructor.id_usuario)
            instructor.horas_mes = horas_info['total']
            instructor.horas_programacion = horas_info['programacion']
            instructor.horas_radicados = horas_info['radicados']
        
        # Programaciones del mes (incluyendo transversales)
        ahora = datetime.now()
        programaciones_mes = ProgramacionSemanal.objects.filter(
            Q(instructor__in=instructores) | Q(creado_por=usuario_actual),
            fecha_inicio_semana__year=ahora.year,
            fecha_inicio_semana__month=ahora.month
        ).count()
        
        
        # Estadísticas adicionales para dinamizador
        programaciones_count = ProgramacionSemanal.objects.filter(
            instructor__in=instructores
        ).count()
        
        fichas_count = Ficha.objects.filter(
            dinamizador=usuario_actual,
            activa=True
        ).count()
        
        horas_totales_instructores = sum([i.horas_mes for i in instructores])
        
        context['instructores'] = instructores
        context['programaciones_count'] = programaciones_count
        context['fichas_count'] = fichas_count
        context['horas_totales_instructores'] = horas_totales_instructores
            
        context['instructores'] = instructores
    
    elif usuario_actual.rol.nombre_rol == 'instructor':
        # Obtener parámetros de filtro (mes y año)
        mes_seleccionado = request.GET.get('mes')
        año_seleccionado = request.GET.get('año')
        
        ahora = datetime.now()
        
        if not mes_seleccionado:
            mes_seleccionado = ahora.month
        if not año_seleccionado:
            año_seleccionado = ahora.year
        
        try:
            mes_seleccionado = int(mes_seleccionado)
            año_seleccionado = int(año_seleccionado)
        except ValueError:
            mes_seleccionado = ahora.month
            año_seleccionado = ahora.year
        
        # Diccionario de meses en español
        MESES_EN_ESPAÑOL = {
            1: 'Ene', 2: 'Feb', 3: 'Mar', 4: 'Abr',
            5: 'May', 6: 'Jun', 7: 'Jul', 8: 'Ago',
            9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Dic'
        }
        
        # ===========================================
        # CALCULAR HORAS ACUMULADAS DEL AÑO
        # ===========================================
        
        # Horas de programación del año completo
        programaciones_anio = ProgramacionSemanal.objects.filter(
            instructor=usuario_actual,
            fecha_inicio_semana__year=año_seleccionado
        )
        
        horas_programacion_anio = 0
        for prog in programaciones_anio:
            if prog.hora_desde and prog.hora_hasta:
                horas_por_dia = calcular_horas_por_jornada(prog.hora_desde, prog.hora_hasta)
                if prog.dias_seleccionados:
                    dias = len(prog.get_dias_list())
                else:
                    dias = 1
                horas_programacion_anio += horas_por_dia * dias
            else:
                horas_programacion_anio += prog.horas_programadas
        
        # Horas de radicados aprobados del año
        horas_radicados_anio = HoraRadicado.objects.filter(
            instructor=usuario_actual,
            año=año_seleccionado
        ).aggregate(total=Sum('horas'))['total'] or 0
        
        # Total horas acumuladas en el año
        horas_acumuladas_anio = horas_programacion_anio + horas_radicados_anio
        
        # ===========================================
        # META ANUAL SEGÚN TIPO DE VINCULACIÓN
        # ===========================================
        # 1680 horas anuales = 140 horas mensuales x 12 meses
        
        if usuario_actual.tipo_vinculacion == 'Planta':
            # Planta: 100-120 horas mensuales = 1200-1440 horas anuales
            meta_anual_minima = 1200
            meta_anual_maxima = 1440
            meta_mensual_minima = 100
            meta_mensual_maxima = 120
        else:
            # Contrato: 140-180 horas mensuales = 1680-2160 horas anuales
            meta_anual_minima = 1680   # ← META ANUAL MÍNIMA (140h x 12)
            meta_anual_maxima = 2160   # ← META ANUAL MÁXIMA (180h x 12)
            meta_mensual_minima = 140
            meta_mensual_maxima = 180
        
        # Horas restantes para cumplir metas
        horas_restantes_minima_anio = max(0, meta_anual_minima - horas_acumuladas_anio)
        horas_restantes_maxima_anio = max(0, meta_anual_maxima - horas_acumuladas_anio)
        
        # Porcentaje de avance anual (basado en meta máxima)
        porcentaje_anio = round((horas_acumuladas_anio / meta_anual_maxima * 100), 1) if meta_anual_maxima > 0 else 0
        
        # ===========================================
        # CALCULAR HORAS DEL MES SELECCIONADO
        # ===========================================
        
        # Obtener programaciones del instructor (para el mes seleccionado)
        mi_programacion = ProgramacionSemanal.objects.filter(
            instructor=usuario_actual,
            fecha_inicio_semana__year=año_seleccionado,
            fecha_inicio_semana__month=mes_seleccionado
        ).select_related(
            'ficha__programa_formacion', 
            'ficha__horario',
            'resultado__competencia_programa__competencia', 
            'ambiente'
        ).order_by('fecha_inicio_semana')
        
        # Calcular total de horas de programación del mes (suma simple)
        total_horas_programacion = 0
        for prog in mi_programacion:
            total_horas_programacion += prog.horas_programadas
        
        # Calcular horas mensuales de programación (con días)
        horas_programacion_mes = get_horas_mensuales_instructor(
            usuario_actual.id_usuario,
            mes=mes_seleccionado,
            año=año_seleccionado
        )
        
        # Obtener horas de radicados para el mes seleccionado
        horas_radicados_mes = HoraRadicado.objects.filter(
            instructor=usuario_actual,
            mes=mes_seleccionado,
            año=año_seleccionado
        ).aggregate(total=Sum('horas'))['total'] or 0
        
        # Total de horas del mes (programación + radicados)
        horas_totales_mes = horas_programacion_mes + horas_radicados_mes
        
        # ===========================================
        # ESTADO DEL PROGRESO MENSUAL
        # ===========================================
        if horas_totales_mes >= meta_mensual_maxima:
            estado_progreso_mes = 'maxima_alcanzada'
        elif horas_totales_mes >= meta_mensual_minima:
            estado_progreso_mes = 'minima_cumplida'
        else:
            estado_progreso_mes = 'debajo_minima'
        
        horas_faltantes_minima_mes = max(0, meta_mensual_minima - horas_totales_mes)
        horas_disponibles_maxima_mes = max(0, meta_mensual_maxima - horas_totales_mes)
        
        # ===========================================
        # GENERAR MESES PARA EL SELECTOR
        # ===========================================
        meses_del_año = []
        for mes in range(1, 13):
            horas_prog_mes = get_horas_mensuales_instructor(
                usuario_actual.id_usuario,
                mes=mes,
                año=año_seleccionado
            )
            
            horas_rad_mes = HoraRadicado.objects.filter(
                instructor=usuario_actual,
                mes=mes,
                año=año_seleccionado
            ).aggregate(total=Sum('horas'))['total'] or 0
            
            horas_mes = horas_prog_mes + horas_rad_mes
            
            meses_del_año.append({
                'numero': mes,
                'año': año_seleccionado,
                'nombre_corto': MESES_EN_ESPAÑOL[mes],
                'activo': (mes == mes_seleccionado),
                'horas': horas_mes,
                'tiene_programacion': horas_mes > 0
            })
        
        # Calcular mes anterior y siguiente
        if mes_seleccionado == 1:
            mes_anterior_numero = 12
            mes_anterior_año = año_seleccionado - 1
        else:
            mes_anterior_numero = mes_seleccionado - 1
            mes_anterior_año = año_seleccionado

        if mes_seleccionado == 12:
            mes_siguiente_numero = 1
            mes_siguiente_año = año_seleccionado + 1
        else:
            mes_siguiente_numero = mes_seleccionado + 1
            mes_siguiente_año = año_seleccionado
        
        # ===========================================
        # ACTIVIDADES DESARROLLADAS
        # ===========================================
        todas_programaciones = ProgramacionSemanal.objects.filter(
            instructor=usuario_actual
        ).select_related(
            'ficha__programa_formacion',
            'resultado__competencia_programa__competencia'
        ).order_by('ficha_id', '-fecha_inicio_semana')
        
        actividades_por_ficha = {}
        
        for prog in todas_programaciones:
            ficha_id = prog.ficha_id
            if ficha_id not in actividades_por_ficha:
                actividades_por_ficha[ficha_id] = {
                    'ficha': prog.ficha,
                    'programa': prog.ficha.programa_formacion,
                    'fecha_inicio': prog.ficha.fecha_inicio,
                    'fecha_fin': prog.ficha.fecha_fin,
                    'aprendices_matriculados': 0,
                    'aprendices_formacion': 0,
                    'competencias': {},
                    'total_horas': 0
                }
            
            comp_id = prog.resultado.competencia_programa.competencia_id
            comp_nombre = prog.resultado.competencia_programa.competencia.nombre_competencia
            comp_codigo = prog.resultado.competencia_programa.competencia.codigo_competencia
            
            if comp_id not in actividades_por_ficha[ficha_id]['competencias']:
                actividades_por_ficha[ficha_id]['competencias'][comp_id] = {
                    'codigo': comp_codigo,
                    'nombre': comp_nombre,
                    'resultados': {},
                    'horas': 0
                }
            
            res_id = prog.resultado_id
            res_nombre = prog.resultado.nombre_resultado
            
            if res_id not in actividades_por_ficha[ficha_id]['competencias'][comp_id]['resultados']:
                actividades_por_ficha[ficha_id]['competencias'][comp_id]['resultados'][res_id] = {
                    'nombre': res_nombre,
                    'horas': 0
                }
            
            horas_prog = prog.horas_programadas
            actividades_por_ficha[ficha_id]['competencias'][comp_id]['resultados'][res_id]['horas'] += horas_prog
            actividades_por_ficha[ficha_id]['competencias'][comp_id]['horas'] += horas_prog
            actividades_por_ficha[ficha_id]['total_horas'] += horas_prog
        
        # Obtener radicados aprobados del instructor
        radicados_aprobados = Radicado.objects.filter(
            instructor=usuario_actual,
            estado__in=['aprobado_dinamizador', 'aprobado_coordinador']
        )
        
        total_horas_radicados = radicados_aprobados.aggregate(total=Sum('total_horas'))['total'] or 0
        total_horas_formacion = sum([f['total_horas'] for f in actividades_por_ficha.values()])
        
        # Total fichas (para la tarjeta de estadísticas)
        total_fichas = Ficha.objects.filter(activa=True).count()
        
        # ===========================================
        # CONTEXTO PARA EL TEMPLATE
        # ===========================================
        context['mi_programacion'] = mi_programacion
        context['total_horas_programacion'] = total_horas_programacion
        context['horas_programacion'] = horas_programacion_mes
        context['horas_radicados'] = horas_radicados_mes
        context['horas_totales'] = horas_totales_mes
        context['mi_dinamizador'] = usuario_actual.dinamizador
        
        # Metas mensuales
        context['meta_mensual_minima'] = meta_mensual_minima
        context['meta_mensual_maxima'] = meta_mensual_maxima
        context['horas_faltantes_minima'] = horas_faltantes_minima_mes
        context['horas_disponibles_maxima'] = horas_disponibles_maxima_mes
        context['estado_progreso'] = estado_progreso_mes
        
        # Metas anuales
        context['meta_anual_minima'] = meta_anual_minima      # 1680 para Contrato
        context['meta_anual_maxima'] = meta_anual_maxima      # 2160 para Contrato
        context['horas_acumuladas_anio'] = horas_acumuladas_anio
        context['horas_restantes_minima_anio'] = horas_restantes_minima_anio
        context['horas_restantes_maxima_anio'] = horas_restantes_maxima_anio
        context['porcentaje_anio'] = porcentaje_anio
        context['tipo_vinculacion'] = usuario_actual.tipo_vinculacion or 'Contrato'
        context['horas_programacion_anio'] = horas_programacion_anio
        context['horas_radicados_anio'] = horas_radicados_anio
        
        # Selector de meses
        context['meses_del_año'] = meses_del_año
        context['mes_actual'] = mes_seleccionado
        context['año_actual'] = año_seleccionado
        context['mes_nombre'] = MESES_EN_ESPAÑOL[mes_seleccionado]
        context['mes_anterior_numero'] = mes_anterior_numero
        context['mes_anterior_año'] = mes_anterior_año
        context['mes_siguiente_numero'] = mes_siguiente_numero
        context['mes_siguiente_año'] = mes_siguiente_año
        
        # Actividades desarrolladas
        context['actividades_por_ficha'] = actividades_por_ficha.values()
        context['radicados_aprobados'] = radicados_aprobados
        context['total_horas_radicados'] = total_horas_radicados
        context['total_horas_formacion'] = total_horas_formacion
        context['total_horas_general'] = total_horas_formacion + total_horas_radicados
        context['total_fichas'] = total_fichas

    return render(request, 'dashboard.html', context)

def mi_programacion_view(request):
    if 'usuario_id' not in request.session:
        messages.error(request, 'Debes iniciar sesión primero')
        return redirect('login')
    
    usuario_actual = Usuario.objects.select_related('rol', 'equipo', 'coordinador', 'dinamizador').get(
        id_usuario=request.session['usuario_id']
    )
    
    # Solo instructores pueden ver esta página
    if usuario_actual.rol.nombre_rol != 'instructor':
        messages.error(request, 'No tienes permiso para acceder a esta página')
        return redirect('dashboard')
    
    # Obtener roles_flat para el menú
    usuarios_mismo_email = Usuario.objects.filter(
        email=usuario_actual.email, 
        activo=True
    ).select_related('rol')
    
    roles_flat = [u.rol.nombre_rol for u in usuarios_mismo_email]
    multiple_roles = len(usuarios_mismo_email) > 1
    
    # Obtener parámetros de filtro
    mes_seleccionado = request.GET.get('mes')
    año_seleccionado = request.GET.get('año')
    
    # Valores por defecto (mes y año actual)
    from datetime import datetime, timedelta
    from django.utils import timezone
    from django.db.models import Sum
    import locale
    
    ahora = datetime.now()
    
    if not mes_seleccionado:
        mes_seleccionado = ahora.month
    if not año_seleccionado:
        año_seleccionado = ahora.year
    
    # Convertir a enteros
    try:
        mes_seleccionado = int(mes_seleccionado)
        año_seleccionado = int(año_seleccionado)
    except ValueError:
        mes_seleccionado = ahora.month
        año_seleccionado = ahora.year
    
    # Diccionario de meses en español
    MESES_EN_ESPAÑOL = {
        1: 'Ene', 2: 'Feb', 3: 'Mar', 4: 'Abr',
        5: 'May', 6: 'Jun', 7: 'Jul', 8: 'Ago',
        9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Dic'
    }
    
    # Generar TODOS los meses del año seleccionado
    meses_del_año = []
    for mes in range(1, 13):
        # Calcular horas programadas en ese mes (ahora con la función corregida)
        horas_mes = get_horas_mensuales_instructor(
            usuario_actual.id_usuario,
            mes=mes,
            año=año_seleccionado
        )
        
        meses_del_año.append({
            'numero': mes,
            'año': año_seleccionado,
            'nombre_corto': MESES_EN_ESPAÑOL[mes],
            'activo': (mes == mes_seleccionado),
            'horas': horas_mes,
            'tiene_programacion': horas_mes > 0
        })
    
    # Filtrar programaciones por mes/año seleccionado
    mi_programacion = ProgramacionSemanal.objects.filter(
        instructor=usuario_actual,
        fecha_inicio_semana__year=año_seleccionado,
        fecha_inicio_semana__month=mes_seleccionado
    ).select_related(
        'ficha__programa_formacion', 
        'ficha__horario',
        'ficha__municipio',
        'resultado__competencia_programa__competencia', 
        'ambiente'
    ).order_by('fecha_inicio_semana')
    
    # Calcular horas mensuales
    horas_mensuales = get_horas_mensuales_instructor(
        usuario_actual.id_usuario, 
        mes=mes_seleccionado, 
        año=año_seleccionado
    )
    
    # Calcular valores para control de horas
    meta_minima = 140
    meta_maxima = 180
    horas_faltantes_minima = max(0, meta_minima - horas_mensuales)
    horas_disponibles_maxima = max(0, meta_maxima - horas_mensuales)
    
    if horas_mensuales >= meta_maxima:
        estado_progreso = 'maxima_alcanzada'
    elif horas_mensuales >= meta_minima:
        estado_progreso = 'minima_cumplida'
    else:
        estado_progreso = 'debajo_minima'
    
    context = {
        'user': usuario_actual,
        'roles_flat': roles_flat,
        'multiple_roles': multiple_roles,
        'mi_programacion': mi_programacion,
        'horas_mensuales': horas_mensuales,
        'meta_minima': meta_minima,
        'meta_maxima': meta_maxima,
        'horas_faltantes_minima': horas_faltantes_minima,
        'horas_disponibles_maxima': horas_disponibles_maxima,
        'estado_progreso': estado_progreso,
        'meses_del_año': meses_del_año,
        'año_actual': año_seleccionado,
        'año_anterior': año_seleccionado - 1,
        'año_siguiente': año_seleccionado + 1,
        'mes_actual_numero': mes_seleccionado,
        'mes_actual_nombre': MESES_EN_ESPAÑOL[mes_seleccionado],
        'total_programaciones': mi_programacion.count(),
    }
    
    return render(request, 'mi_programacion.html', context)




def calcular_horas_por_jornada(hora_desde, hora_hasta):
    """
    Calcula las horas según la combinación de jornadas
    """
    if not hora_desde or not hora_hasta:
        return 0
    
    minutos_desde = hora_desde.hour * 60 + hora_desde.minute
    minutos_hasta = hora_hasta.hour * 60 + hora_hasta.minute
    diff_horas = (minutos_hasta - minutos_desde) / 60
    return round(diff_horas, 1)


def get_horas_mensuales_instructor(instructor_id, mes=None, año=None):
    """
    Calcula las horas programadas de un instructor en un mes específico
    Considera horas por día * cantidad de días programados
    """
    if mes is None:
        mes = timezone.now().month
    if año is None:
        año = timezone.now().year
    
    programaciones = ProgramacionSemanal.objects.filter(
        instructor_id=instructor_id,
        fecha_inicio_semana__year=año,
        fecha_inicio_semana__month=mes
    )
    
    total_horas = 0
    for prog in programaciones:
        if prog.hora_desde and prog.hora_hasta:
            horas_por_dia = calcular_horas_por_jornada(
                prog.hora_desde,
                prog.hora_hasta
            )
            
            if prog.dias_seleccionados:
                dias_programados = len(prog.get_dias_list())
            else:
                dias_programados = 1
            
            total_horas += horas_por_dia * dias_programados
        else:
            total_horas += prog.horas_programadas
    
    return total_horas

# ============= FUNCIONES PARA GESTIÓN DE FICHAS =============

def listar_fichas_view(request):
    """Vista para listar todas las fichas"""
    if 'usuario_id' not in request.session:
        messages.error(request, 'Debes iniciar sesión primero')
        return redirect('login')
    
    usuario_actual = Usuario.objects.get(id_usuario=request.session['usuario_id'])
    
    # Obtener todos los roles del usuario
    usuarios_mismo_email = Usuario.objects.filter(
        email=usuario_actual.email, 
        activo=True
    ).select_related('rol')
    
    roles_flat = [u.rol.nombre_rol for u in usuarios_mismo_email]
    
    # Verificar si el usuario TIENE rol de dinamizador
    tiene_rol_dinamizador = 'dinamizador' in roles_flat
    
    if not tiene_rol_dinamizador:
        messages.error(request, 'No tienes permiso para acceder a esta página')
        return redirect('dashboard')
    
    # Verificar si puede gestionar fichas (no es de Bilingüismo ni Transversal)
    puede_gestionar = puede_gestionar_fichas(usuario_actual)
    
    # Obtener fichas
    fichas = Ficha.objects.filter(activa=True).select_related(
        'programa_formacion', 'municipio', 'horario', 'ambiente', 'dinamizador'
    ).order_by('-id_ficha')
    
    context = {
        'user': usuario_actual,
        'fichas': fichas,
        'roles_flat': roles_flat,
        'puede_gestionar_fichas': puede_gestionar,
    }
    return render(request, 'listar_fichas.html', context)


def get_municipios_api(request):
    """Vista AJAX para obtener todos los municipios"""
    municipios = Municipio.objects.filter(activo=True).order_by('nombre_municipio')
    
    municipios_list = []
    for m in municipios:
        municipios_list.append({
            'id': m.id_municipio,
            'nombre': m.nombre_municipio,
            'zona': m.zona
        })
    
    return JsonResponse({
        'success': True,
        'municipios': municipios_list,
        'total': len(municipios_list)
    })


def get_fichas_programacion_api(request):
    """Vista AJAX para obtener fichas para el searchable select de programación"""
    fichas = Ficha.objects.filter(activa=True).select_related(
        'programa_formacion', 'municipio', 'horario', 'ambiente', 'dinamizador'
    )
    
    fichas_list = []
    for f in fichas:
        fichas_list.append({
            'id': f.id_ficha,
            'programa': f.programa_formacion.nombre_programa,
            'municipio': f.municipio.nombre_municipio if f.municipio else None,
            'horario': f.horario.jornada if f.horario else None,
            'horario_jornada': f.horario.jornada if f.horario else None,
            'horario_descripcion': f.horario.descripcion if f.horario else None,
            'horario_desde': f.horario.hora_inicio.strftime('%H:%M') if f.horario else None,
            'horario_hasta': f.horario.hora_fin.strftime('%H:%M') if f.horario else None,
            'ambiente_id': f.ambiente.id_ambiente if f.ambiente else None,
            'ambiente_nombre': f.ambiente.nombre_ambiente if f.ambiente else None,
            'lugar': f.lugar,
            'dinamizador': f.dinamizador.nombre if f.dinamizador else None,
            'vocero': f.nombre_vocero,
            'telefono': f.telefono_vocero,
            'fecha_inicio': f.fecha_inicio.strftime('%Y-%m-%d')
        })
    
    return JsonResponse({
        'success': True,
        'fichas': fichas_list,
        'total': len(fichas_list)
    })


def get_ambientes_api(request):
    """Vista AJAX para obtener todos los ambientes"""
    ambientes = Ambiente.objects.filter(activo=True).order_by('nombre_ambiente')
    
    ambientes_list = []
    for a in ambientes:
        ambientes_list.append({
            'id': a.id_ambiente,
            'nombre': a.nombre_ambiente
        })
    
    return JsonResponse({
        'success': True,
        'ambientes': ambientes_list,
        'total': len(ambientes_list)
    })


def crear_ficha_view(request):
    """Vista para crear una nueva ficha"""
    if 'usuario_id' not in request.session:
        messages.error(request, 'Debes iniciar sesión primero')
        return redirect('login')
    
    usuario_actual = Usuario.objects.get(id_usuario=request.session['usuario_id'])
    
    # Obtener roles_flat para el menú
    usuarios_mismo_email = Usuario.objects.filter(
        email=usuario_actual.email,
        activo=True
    ).select_related('rol')
    
    roles_flat = [u.rol.nombre_rol for u in usuarios_mismo_email]
    multiple_roles = len(usuarios_mismo_email) > 1
    
    # Verificar si puede gestionar fichas
    if not puede_gestionar_fichas(usuario_actual):
        messages.error(request, 'No tienes permiso para crear fichas.')
        return redirect('dashboard')
    
    # Obtener datos para los selects
    programas = ProgramaFormacion.objects.all()
    horarios = Horario.objects.filter(activo=True)
    municipios = Municipio.objects.filter(activo=True)
    ambientes = Ambiente.objects.filter(activo=True)
    
    if request.method == 'POST':
        try:
            # Obtener el código de ficha del formulario
            codigo_ficha = request.POST.get('codigo_ficha', '').strip()
            
            if not codigo_ficha:
                messages.error(request, 'El código de ficha es obligatorio')
                return redirect('crear_ficha')
            
            # Validar que sea un número
            try:
                codigo_ficha_int = int(codigo_ficha)
            except ValueError:
                messages.error(request, 'El código de ficha debe ser un número')
                return redirect('crear_ficha')
            
            # Verificar que el código no exista ya
            if Ficha.objects.filter(id_ficha=codigo_ficha_int).exists():
                messages.error(request, f'❌ La ficha con código {codigo_ficha} ya existe. No se puede crear otra ficha con el mismo código.')
                return redirect('crear_ficha')
            
            # Obtener el registro del usuario como dinamizador
            usuario_como_dinamizador = Usuario.objects.get(
                email=usuario_actual.email,
                rol__nombre_rol='dinamizador',
                activo=True
            )
            
            # Crear la ficha
            ficha = Ficha(
                id_ficha=codigo_ficha_int,
                programa_formacion_id=request.POST.get('programa_formacion'),
                fecha_inicio=request.POST.get('fecha_inicio'),
                fecha_fin=request.POST.get('fecha_fin') or None,
                horario_id=request.POST.get('horario') or None,
                lugar=request.POST.get('lugar'),
                municipio_id=request.POST.get('municipio') or None,
                dinamizador=usuario_como_dinamizador,
                ambiente_id=request.POST.get('ambiente') or None,
                nombre_vocero=request.POST.get('nombre_vocero'),
                telefono_vocero=request.POST.get('telefono_vocero'),
                activa=True
            )
            ficha.save()
            
            messages.success(request, f'✅ Ficha {codigo_ficha} creada exitosamente')
            return redirect('listar_fichas')
            
        except Exception as e:
            messages.error(request, f'Error al crear la ficha: {str(e)}')
    
    context = {
        'user': usuario_actual,
        'programas': programas,
        'horarios': horarios,
        'municipios': municipios,
        'ambientes': ambientes,
        'roles_flat': roles_flat,
        'multiple_roles': multiple_roles,
    }
    return render(request, 'crear_ficha.html', context)




@csrf_exempt
def crear_ambiente_api(request):
    """Vista AJAX para crear un nuevo ambiente"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    if 'usuario_id' not in request.session:
        return JsonResponse({'error': 'No autorizado'}, status=401)
    
    try:
        data = json.loads(request.body)
        nombre_ambiente = data.get('nombre_ambiente', '').strip()
        
        if not nombre_ambiente:
            return JsonResponse({'error': 'El nombre del ambiente es requerido'}, status=400)
        
        # Verificar si ya existe
        existe = Ambiente.objects.filter(nombre_ambiente__iexact=nombre_ambiente).exists()
        if existe:
            return JsonResponse({'error': 'Ya existe un ambiente con ese nombre'}, status=400)
        
        # Crear nuevo ambiente
        nuevo_ambiente = Ambiente.objects.create(
            nombre_ambiente=nombre_ambiente,
            activo=True
        )
        
        return JsonResponse({
            'success': True,
            'id': nuevo_ambiente.id_ambiente,
            'nombre': nuevo_ambiente.nombre_ambiente,
            'message': f'Ambiente "{nombre_ambiente}" creado exitosamente'
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def editar_ficha_view(request, ficha_id):
    """Vista para editar una ficha existente"""
    if 'usuario_id' not in request.session:
        messages.error(request, 'Debes iniciar sesión primero')
        return redirect('login')
    
    usuario_actual = Usuario.objects.get(id_usuario=request.session['usuario_id'])
    ficha = get_object_or_404(Ficha, id_ficha=ficha_id)
    
    # Verificar si puede gestionar fichas
    if not puede_gestionar_fichas(usuario_actual):
        messages.error(request, 'No tienes permiso para editar fichas.')
        return redirect('dashboard')
    
    programas = ProgramaFormacion.objects.all()
    horarios = Horario.objects.filter(activo=True)
    municipios = Municipio.objects.filter(activo=True)
    ambientes = Ambiente.objects.filter(activo=True)
    
    if request.method == 'POST':
        try:
            ficha.programa_formacion_id = request.POST.get('programa_formacion')
            ficha.fecha_inicio = request.POST.get('fecha_inicio')
            ficha.fecha_fin = request.POST.get('fecha_fin') or None
            ficha.horario_id = request.POST.get('horario') or None
            ficha.lugar = request.POST.get('lugar')
            ficha.municipio_id = request.POST.get('municipio') or None
            ficha.ambiente_id = request.POST.get('ambiente') or None
            ficha.nombre_vocero = request.POST.get('nombre_vocero')
            ficha.telefono_vocero = request.POST.get('telefono_vocero')
            ficha.save()
            
            messages.success(request, f'✅ Ficha {ficha_id} actualizada exitosamente')
            return redirect('listar_fichas')
            
        except Exception as e:
            messages.error(request, f'Error al actualizar la ficha: {str(e)}')
    
    context = {
        'user': usuario_actual,
        'ficha': ficha,
        'programas': programas,
        'horarios': horarios,
        'municipios': municipios,
        'ambientes': ambientes,
    }
    return render(request, 'editar_ficha.html', context)


def obtener_coordenadas_desde_api(municipio_nombre, departamento='Cauca', pais='Colombia'):
    """
    Obtiene coordenadas (latitud, longitud) desde OpenStreetMap Nominatim API
    """
    try:
        # Construir query
        query = f"{municipio_nombre}, {departamento}, {pais}"
        url = "https://nominatim.openstreetmap.org/search"
        
        params = {
            'q': query,
            'format': 'json',
            'limit': 1,
            'countrycodes': 'co'
        }
        
        headers = {
            'User-Agent': 'SENA-Agropecuario/1.0'
        }
        
        query_params = urllib.parse.urlencode(params)
        request_url = f"{url}?{query_params}"
        request_obj = urllib.request.Request(request_url, headers=headers)
        
        with urllib.request.urlopen(request_obj, timeout=10) as response:
            if response.status == 200:
                raw = response.read().decode('utf-8')
                data = json.loads(raw)
                if data:
                    lat = float(data[0]['lat'])
                    lon = float(data[0]['lon'])
                    return {'latitud': lat, 'longitud': lon}
        
        return None
        
    except Exception as e:
        print(f"Error al obtener coordenadas de {municipio_nombre}: {e}")
        return None


def verificar_ficha_api(request, codigo_ficha):
    """Vista AJAX para verificar si una ficha ya existe por su código"""
    try:
        existe = Ficha.objects.filter(id_ficha=codigo_ficha).exists()
        return JsonResponse({
            'exists': existe,
            'codigo': codigo_ficha
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    
def verificar_distancia_api(request):
    """
    Vista AJAX mejorada para verificar distancia y conflictos de horario
    """
    ficha_id = request.GET.get('ficha_id')
    instructor_id = request.GET.get('instructor_id')
    fecha_inicio = request.GET.get('fecha_inicio')
    hora_desde = request.GET.get('hora_desde')
    hora_hasta = request.GET.get('hora_hasta')
    dias_seleccionados = request.GET.get('dias_seleccionados', '')
    
    # ========== LOGS DE DEPURACIÓN ==========
    print("=" * 70)
    print("🔍 VERIFICACIÓN DE DISTANCIA API")
    print(f"📌 Ficha ID: {ficha_id}")
    print(f"📌 Instructor ID: {instructor_id}")
    print(f"📌 Fecha inicio: {fecha_inicio}")
    print(f"📌 Hora desde: {hora_desde}")
    print(f"📌 Hora hasta: {hora_hasta}")
    print(f"📌 Días seleccionados: '{dias_seleccionados}'")
    print("=" * 70)
    
    if not ficha_id or not instructor_id:
        return JsonResponse({'error': 'Faltan parámetros'}, status=400)
    
    try:
        ficha = Ficha.objects.select_related('municipio').get(id_ficha=ficha_id)
        
        print(f"📍 Municipio de la ficha: {ficha.municipio.nombre_municipio if ficha.municipio else 'None'}")
        
        if not ficha.municipio or not ficha.municipio.get_coordenadas():
            print("❌ La ficha no tiene coordenadas")
            return JsonResponse({
                'success': True,
                'distancia': None,
                'mensaje': 'La ficha no tiene coordenadas registradas',
                'tipo': 'warning'
            })
        
        coords_ficha = ficha.municipio.get_coordenadas()
        print(f"📍 Coordenadas ficha: {coords_ficha}")
        
        fecha_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d').date() if fecha_inicio else None
        hora_desde_obj = datetime.strptime(hora_desde, '%H:%M').time() if hora_desde else None
        hora_hasta_obj = datetime.strptime(hora_hasta, '%H:%M').time() if hora_hasta else None
        
        print(f"⏰ Hora desde objeto: {hora_desde_obj}")
        print(f"⏰ Hora hasta objeto: {hora_hasta_obj}")
        
        conflictos = []
        
        # Buscar TODAS las programaciones del instructor
        todas_programaciones = ProgramacionSemanal.objects.filter(
            instructor_id=instructor_id
        ).select_related('ficha__municipio')
        
        print(f"📊 Total programaciones del instructor: {todas_programaciones.count()}")
        
        if fecha_obj and hora_desde_obj and hora_hasta_obj and dias_seleccionados:
            dias_map = {'LUN': 0, 'MAR': 1, 'MIE': 2, 'JUE': 3, 'VIE': 4, 'SAB': 5}
            dias_lista = dias_seleccionados.split(',')
            
            print(f"📅 Días a verificar: {dias_lista}")
            
            for dia in dias_lista:
                offset = dias_map.get(dia, 0)
                fecha_dia = fecha_obj + timedelta(days=offset)
                
                print(f"\n  🔎 Verificando {dia} - Fecha: {fecha_dia}")
                
                for prog in todas_programaciones:
                    if prog.dias_seleccionados:
                        dias_prog = [d.strip() for d in prog.dias_seleccionados.split(',')]
                        if dia in dias_prog:
                            print(f"     ✓ Programación ID {prog.id_programacion} incluye {dia}")
                            
                            if prog.ficha and prog.ficha.municipio:
                                print(f"       - Municipio existente: {prog.ficha.municipio.nombre_municipio}")
                                print(f"       - Horario existente: {prog.hora_desde} - {prog.hora_hasta}")
                                
                                if prog.ficha.municipio.id_municipio != ficha.municipio.id_municipio:
                                    coords_existente = prog.ficha.municipio.get_coordenadas()
                                    
                                    if coords_existente:
                                        distancia = calcular_distancia_haversine(
                                            coords_ficha[0], coords_ficha[1],
                                            coords_existente[0], coords_existente[1]
                                        )
                                        
                                        print(f"       - Distancia calculada: {distancia:.1f} km")
                                        
                                        if distancia > 20:  # Umbral para considerar conflicto
                                            tiempo_viaje = distancia / 35  # 35 km/h promedio vías Cauca
                                            print(f"       - Tiempo viaje estimado: {tiempo_viaje:.1f} horas")
                                            
                                            # Verificar solapamiento de horarios
                                            if prog.hora_desde and prog.hora_hasta:
                                                minutos_exist_desde = prog.hora_desde.hour * 60 + prog.hora_desde.minute
                                                minutos_exist_hasta = prog.hora_hasta.hour * 60 + prog.hora_hasta.minute
                                                minutos_nueva_desde = hora_desde_obj.hour * 60 + hora_desde_obj.minute
                                                minutos_nueva_hasta = hora_hasta_obj.hour * 60 + hora_hasta_obj.minute
                                                
                                                # Caso 1: Solapamiento directo
                                                if not (minutos_nueva_hasta <= minutos_exist_desde or minutos_nueva_desde >= minutos_exist_hasta):
                                                    print(f"       ⚠️ SOLAPAMIENTO DIRECTO DETECTADO!")
                                                    conflictos.append({
                                                        'dia': dia,
                                                        'distancia': round(distancia, 1),
                                                        'tiempo_viaje': round(tiempo_viaje, 1),
                                                        'tipo': 'solapamiento'
                                                    })
                                                
                                                # Caso 2: Nueva después de existente
                                                elif minutos_nueva_desde >= minutos_exist_hasta:
                                                    tiempo_disponible = (minutos_nueva_desde - minutos_exist_hasta) / 60
                                                    print(f"       - Nueva después: disponible={tiempo_disponible:.1f}h, necesario={tiempo_viaje:.1f}h")
                                                    if tiempo_disponible < tiempo_viaje:
                                                        conflictos.append({
                                                            'dia': dia,
                                                            'distancia': round(distancia, 1),
                                                            'tiempo_viaje': round(tiempo_viaje, 1),
                                                            'tiempo_disponible': round(tiempo_disponible, 1),
                                                            'tipo': 'tiempo_insuficiente'
                                                        })
                                                
                                                # Caso 3: Nueva antes de existente
                                                elif minutos_nueva_hasta <= minutos_exist_desde:
                                                    tiempo_disponible = (minutos_exist_desde - minutos_nueva_hasta) / 60
                                                    print(f"       - Nueva antes: disponible={tiempo_disponible:.1f}h, necesario={tiempo_viaje:.1f}h")
                                                    if tiempo_disponible < tiempo_viaje:
                                                        conflictos.append({
                                                            'dia': dia,
                                                            'distancia': round(distancia, 1),
                                                            'tiempo_viaje': round(tiempo_viaje, 1),
                                                            'tiempo_disponible': round(tiempo_disponible, 1),
                                                            'tipo': 'tiempo_insuficiente'
                                                        })
        
        print(f"\n✅ Conflictos encontrados: {len(conflictos)}")
        print("=" * 70)
        
        if conflictos:
            return JsonResponse({
                'success': True,
                'conflicto': True,
                'mensaje': f'❌ CONFLICTO: El instructor no puede estar en dos lugares el día {conflictos[0]["dia"]}. Distancia {conflictos[0]["distancia"]} km requiere {conflictos[0]["tiempo_viaje"]}h de viaje.',
                'tipo': 'danger',
            })
        
        # Si no hay conflicto, calcular distancia normal para mostrar alerta
        ultima_programacion = ProgramacionSemanal.objects.filter(
            instructor_id=instructor_id
        ).exclude(ficha__municipio__isnull=True).select_related('ficha__municipio').first()
        
        if ultima_programacion and ultima_programacion.ficha and ultima_programacion.ficha.municipio:
            coords_instructor = ultima_programacion.ficha.municipio.get_coordenadas()
            distancia = calcular_distancia_haversine(
                coords_ficha[0], coords_ficha[1],
                coords_instructor[0], coords_instructor[1]
            )
            
            if distancia <= 30:
                tipo, mensaje = 'success', f'✅ Distancia aceptable: {distancia} km'
            elif distancia <= 60:
                tipo, mensaje = 'warning', f'⚠️ Distancia considerable: {distancia} km'
            else:
                tipo, mensaje = 'danger', f'❌ Distancia crítica: {distancia} km'
            
            return JsonResponse({
                'success': True,
                'distancia': distancia,
                'municipio_ficha': ficha.municipio.nombre_municipio,
                'municipio_instructor': ultima_programacion.ficha.municipio.nombre_municipio,
                'mensaje': mensaje,
                'tipo': tipo,
                'conflicto': False
            })
        
        return JsonResponse({
            'success': True,
            'distancia': None,
            'mensaje': 'No hay suficiente información para verificar distancia',
            'tipo': 'info'
        })
        
    except Exception as e:
        print(f"❌ ERROR en verificar_distancia_api: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'error': str(e)}, status=500)

def verificar_distancia_instructor(request):
    """Vista simple para verificar distancia entre ficha e instructor"""
    ficha_id = request.GET.get('ficha_id')
    instructor_id = request.GET.get('instructor_id')
    
    if not ficha_id or not instructor_id:
        return JsonResponse({'error': 'Faltan parámetros'}, status=400)
    
    try:
        ficha = Ficha.objects.select_related('municipio').get(id_ficha=ficha_id)
        
        # SIMULACIÓN: Por ahora usamos una distancia aleatoria para demostración
        # En producción, aquí calcularías la distancia real entre coordenadas
        import random
        distancia = random.randint(5, 150)
        
        return JsonResponse({
            'success': True,
            'distancia': distancia,
            'municipio_ficha': ficha.municipio.nombre_municipio if ficha.municipio else 'No definido'
        })
        
    except Ficha.DoesNotExist:
        return JsonResponse({'error': 'Ficha no encontrada'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def actualizar_coordenadas_municipios(request):
    """Vista para actualizar coordenadas de todos los municipios (dinamizadores y coordinadores)"""
    if 'usuario_id' not in request.session:
        return JsonResponse({'error': 'No autorizado'}, status=401)
    
    usuario_actual = Usuario.objects.get(id_usuario=request.session['usuario_id'])
    
    # Obtener todos los roles del usuario
    usuarios_mismo_email = Usuario.objects.filter(
        email=usuario_actual.email, 
        activo=True
    ).select_related('rol')
    
    roles_flat = [u.rol.nombre_rol for u in usuarios_mismo_email]
    
    # Permitir a dinamizadores y coordinadores
    if 'dinamizador' not in roles_flat and 'coordinador' not in roles_flat:
        return JsonResponse({'error': 'No tienes permiso para realizar esta acción'}, status=403)
    
    municipios = Municipio.objects.filter(activo=True)
    actualizados = 0
    errores = []
    
    for municipio in municipios:
        if not municipio.latitud or not municipio.longitud:
            coords = obtener_coordenadas_desde_api(municipio.nombre_municipio)
            if coords:
                municipio.latitud = coords['latitud']
                municipio.longitud = coords['longitud']
                municipio.save()
                actualizados += 1
            else:
                errores.append(municipio.nombre_municipio)
            
            time.sleep(1)
    
    return JsonResponse({
        'success': True,
        'actualizados': actualizados,
        'errores': errores,
        'total': municipios.count()
    })


def get_programas_formacion_api(request):
    """Vista AJAX para obtener todos los programas de formación"""
    programas = ProgramaFormacion.objects.all().order_by('codigo_programa')
    
    programas_list = []
    for prog in programas:
        programas_list.append({
            'id': prog.id_programa,
            'codigo': prog.codigo_programa,
            'nombre': prog.nombre_programa,
            'tipo': prog.tipo,
            'horas_lectivas': prog.total_horas
        })
    
    return JsonResponse({
        'success': True,
        'programas': programas_list,
        'total': len(programas_list)
    })

def actualizar_coordenadas_template(request):
    """Template para actualizar coordenadas (dinamizadores y coordinadores)"""
    if 'usuario_id' not in request.session:
        return redirect('login')
    
    usuario_actual = Usuario.objects.get(id_usuario=request.session['usuario_id'])
    
    # Obtener todos los roles del usuario
    usuarios_mismo_email = Usuario.objects.filter(
        email=usuario_actual.email, 
        activo=True
    ).select_related('rol')
    
    roles_flat = [u.rol.nombre_rol for u in usuarios_mismo_email]
    
    # Permitir a dinamizadores y coordinadores
    if 'dinamizador' not in roles_flat and 'coordinador' not in roles_flat:
        messages.error(request, 'No tienes permiso para acceder a esta página')
        return redirect('dashboard')
    
    return render(request, 'herramientas/actualizar_coordenadas.html', {'user': usuario_actual})

def listar_municipios_api(request):
    """Vista AJAX para listar municipios con su estado de coordenadas"""
    municipios = Municipio.objects.filter(activo=True).values('nombre_municipio', 'latitud', 'longitud')
    
    municipios_list = []
    for m in municipios:
        municipios_list.append({
            'nombre': m['nombre_municipio'],
            'latitud': str(m['latitud']) if m['latitud'] else None,
            'longitud': str(m['longitud']) if m['longitud'] else None,
        })
    
    return JsonResponse({
        'success': True,
        'municipios': municipios_list,
        'total': len(municipios_list)
    })





def calcular_distancia_haversine(lat1, lon1, lat2, lon2):
    """
    Calcula la distancia en kilómetros entre dos puntos geográficos
    usando la fórmula de Haversine
    """
    if not all([lat1, lon1, lat2, lon2]):
        return None
    
    R = 6371  # Radio de la Tierra en km
    
    lat1_rad = math.radians(float(lat1))
    lon1_rad = math.radians(float(lon1))
    lat2_rad = math.radians(float(lat2))
    lon2_rad = math.radians(float(lon2))
    
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
    c = 2 * math.asin(math.sqrt(a))
    
    distancia = R * c
    return round(distancia, 2)


def eliminar_ficha_view(request, ficha_id):
    """Vista para eliminar una ficha (cambiar estado a inactiva)"""
    if 'usuario_id' not in request.session:
        messages.error(request, 'Debes iniciar sesión primero')
        return redirect('login')
    
    usuario_actual = Usuario.objects.get(id_usuario=request.session['usuario_id'])
    
    if not puede_gestionar_fichas(usuario_actual):
        messages.error(request, 'No tienes permiso para eliminar fichas.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        ficha = get_object_or_404(Ficha, id_ficha=ficha_id)
        ficha.activa = False
        ficha.save()
        messages.success(request, f'✅ Ficha {ficha_id} eliminada exitosamente')
    
    return redirect('listar_fichas')

def listar_programaciones_view(request):
    if 'usuario_id' not in request.session:
        messages.error(request, 'Debes iniciar sesión primero')
        return redirect('login')
    
    usuario_actual = Usuario.objects.get(id_usuario=request.session['usuario_id'])
    
    # Verificar si el usuario tiene ROL DE DINAMIZADOR
    tiene_rol_dinamizador = Usuario.objects.filter(
        email=usuario_actual.email,
        rol__nombre_rol='dinamizador',
        activo=True
    ).exists()
    
    if not tiene_rol_dinamizador:
        messages.error(request, 'No tienes permiso para acceder a esta página')
        return redirect('dashboard')
    
    # Obtener el registro del usuario como dinamizador
    usuario_como_dinamizador = Usuario.objects.get(
        email=usuario_actual.email,
        rol__nombre_rol='dinamizador',
        activo=True
    )
    
    # Obtener roles_flat para el menú
    usuarios_mismo_email = Usuario.objects.filter(
        email=usuario_actual.email,
        activo=True
    ).select_related('rol')
    
    roles_flat = [u.rol.nombre_rol for u in usuarios_mismo_email]
    multiple_roles = len(usuarios_mismo_email) > 1
    
    # ===========================================
    # FILTRO POR NÚMERO DE FICHA
    # ===========================================
    buscar_ficha = request.GET.get('buscar_ficha', '').strip()
    
    # IDs de equipos transversales
    EQUIPOS_TRANSVERSALES = [2, 3]
    
    # Obtener IDs de instructores a cargo
    instructores_a_cargo_ids = list(Usuario.objects.filter(
        dinamizador=usuario_como_dinamizador,
        rol__nombre_rol='instructor',
        activo=True
    ).values_list('id_usuario', flat=True))
    
    # Obtener IDs de fichas del dinamizador
    fichas_del_dinamizador_ids = list(Ficha.objects.filter(
        dinamizador=usuario_como_dinamizador,
        activa=True
    ).values_list('id_ficha', flat=True))
    
    # Obtener IDs de dinamizadores transversales
    dinamizadores_transversales_ids = list(Usuario.objects.filter(
        equipo_id__in=EQUIPOS_TRANSVERSALES,
        rol__nombre_rol='dinamizador',
        activo=True
    ).values_list('id_usuario', flat=True))
    
    # Construir query base
    query = Q()
    
    if instructores_a_cargo_ids:
        query |= Q(instructor_id__in=instructores_a_cargo_ids)
    
    query |= Q(creado_por=usuario_como_dinamizador)
    
    if fichas_del_dinamizador_ids:
        query |= Q(ficha_id__in=fichas_del_dinamizador_ids)
    
    if instructores_a_cargo_ids and dinamizadores_transversales_ids:
        query |= Q(
            creado_por_id__in=dinamizadores_transversales_ids,
            instructor_id__in=instructores_a_cargo_ids
        )
    
    if fichas_del_dinamizador_ids and dinamizadores_transversales_ids:
        query |= Q(
            creado_por_id__in=dinamizadores_transversales_ids,
            ficha_id__in=fichas_del_dinamizador_ids
        )
    
    # 🔴 APLICAR FILTRO POR NÚMERO DE FICHA
    programaciones = ProgramacionSemanal.objects.filter(query)
    
    if buscar_ficha:
        # Buscar por número de ficha
        try:
            numero_ficha = int(buscar_ficha)
            programaciones = programaciones.filter(ficha_id=numero_ficha)
        except ValueError:
            # Si no es un número, buscar por texto en el programa
            programaciones = programaciones.filter(
                Q(ficha__programa_formacion__nombre_programa__icontains=buscar_ficha) |
                Q(ficha__codigo_ficha__icontains=buscar_ficha) |
                Q(ficha__id_ficha__icontains=buscar_ficha)
            )
    
    programaciones = programaciones.select_related(
        'ficha', 'instructor', 'resultado', 'ambiente', 'creado_por',
        'ficha__programa_formacion', 'ficha__municipio', 'ficha__dinamizador',
        'instructor__equipo', 'instructor__dinamizador',
        'resultado__competencia_programa__competencia'
    ).order_by('-fecha_inicio_semana').distinct()
    
    # Calcular horas restantes
    for prog in programaciones:
        prog.horas_restantes_info = get_horas_restantes_resultado(
            prog.resultado_id, 
            prog.ficha_id
        )
        
        creador_es_transversal = prog.creado_por.equipo_id in EQUIPOS_TRANSVERSALES if prog.creado_por and prog.creado_por.equipo_id else False
        prog.creado_por_transversal = creador_es_transversal
        prog.es_creador_actual = prog.creado_por.id_usuario == usuario_como_dinamizador.id_usuario if prog.creado_por else False
    
    context = {
        'user': usuario_actual,
        'user_como_dinamizador': usuario_como_dinamizador,
        'programaciones': programaciones,
        'roles_flat': roles_flat,
        'multiple_roles': multiple_roles,
        'buscar_ficha': buscar_ficha,  # Para mantener el valor en el input
        'es_transversal': usuario_como_dinamizador.equipo_id in EQUIPOS_TRANSVERSALES if usuario_como_dinamizador.equipo_id else False,
    }
    
    return render(request, 'listar_programaciones.html', context)
    

def crear_programacion_view(request):
    if 'usuario_id' not in request.session:
        messages.error(request, 'Debes iniciar sesión primero')
        return redirect('login')
    
    usuario_actual = Usuario.objects.get(id_usuario=request.session['usuario_id'])
    
    # Verificar si el usuario tiene ROL DE DINAMIZADOR
    tiene_rol_dinamizador = Usuario.objects.filter(
        email=usuario_actual.email,
        rol__nombre_rol='dinamizador',
        activo=True
    ).exists()
    
    if not tiene_rol_dinamizador:
        messages.error(request, 'No tienes permiso para acceder a esta página')
        return redirect('dashboard')
    
    # Obtener el registro del usuario como dinamizador
    usuario_como_dinamizador = Usuario.objects.get(
        email=usuario_actual.email,
        rol__nombre_rol='dinamizador',
        activo=True
    )
    
    # ===== IMPORTANTE: Obtener roles_flat para el menú =====
    usuarios_mismo_email = Usuario.objects.filter(
        email=usuario_actual.email,
        activo=True
    ).select_related('rol')
    
    roles_flat = [u.rol.nombre_rol for u in usuarios_mismo_email]
    multiple_roles = len(usuarios_mismo_email) > 1
    
    # IDs de equipos transversales (siempre visibles para cualquier dinamizador)
    EQUIPOS_TRANSVERSALES = [2, 3]  # TRANSVERSAL y Bilingüismo

    # Instructores propios del dinamizador
    instructores_propios = Usuario.objects.filter(
        dinamizador=usuario_como_dinamizador,
        rol__nombre_rol='instructor',
        activo=True
    ).select_related('equipo')

    # Instructores transversales (equipos 2 y 3, independiente del dinamizador)
    instructores_transversales = Usuario.objects.filter(
        equipo_id__in=EQUIPOS_TRANSVERSALES,
        rol__nombre_rol='instructor',
        activo=True
    ).select_related('equipo')

    # Unir ambos querysets (sin duplicados)
    instructores = (instructores_propios | instructores_transversales).distinct()

    # Equipos propios del dinamizador
    equipos_propios_ids = instructores_propios.exclude(
        equipo__isnull=True
    ).values_list('equipo_id', flat=True).distinct()

    # Mostrar equipos propios + transversales siempre
    todos_equipos_ids = list(equipos_propios_ids) + EQUIPOS_TRANSVERSALES

    equipos_ejecutores = EquipoEjecutor.objects.filter(
        id_equipo__in=todos_equipos_ids,
        activo=True
    )
    
    # Obtener fichas activas
    fichas = Ficha.objects.filter(activa=True).select_related(
        'programa_formacion', 
        'municipio', 
        'horario', 
        'dinamizador'
    )
    
    # Obtener resultados de aprendizaje
    resultados = ResultadoAprendizaje.objects.all().select_related(
        'competencia_programa__competencia'
    )
    
    # Obtener ambientes activos
    ambientes = Ambiente.objects.filter(activo=True)
    
    if request.method == 'POST':
        # Recoger datos del formulario
        id_ficha = request.POST.get('ficha')
        id_instructor = request.POST.get('instructor')
        id_resultado = request.POST.get('resultado')
        id_ambiente = request.POST.get('ambiente')
        fecha_inicio = request.POST.get('fecha_inicio')
        hora_desde = request.POST.get('hora_desde')
        hora_hasta = request.POST.get('hora_hasta')
        horas = request.POST.get('horas')
        dias_seleccionados = request.POST.get('dias_seleccionados', '')

        # ===========================================
        # VALIDACIÓN 0: CAMPOS OBLIGATORIOS
        # ===========================================
        if not all([id_ficha, id_instructor, id_resultado, id_ambiente, fecha_inicio, hora_desde, hora_hasta, horas]):
            messages.error(request, 'Todos los campos son obligatorios')
            return redirect('crear_programacion')
        
        # ===========================================
        # VALIDACIÓN 1: INSTRUCTOR PERTENECE AL DINAMIZADOR
        # ===========================================
        instructor_valido = instructores.filter(id_usuario=id_instructor).exists()
        if not instructor_valido:
            messages.error(request, 'El instructor seleccionado no está a tu cargo')
            return redirect('crear_programacion')
        
        # ===========================================
        # VALIDACIÓN 2: EXISTENCIA DE FICHA Y RESULTADO
        # ===========================================
        try:
            ficha = Ficha.objects.select_related('programa_formacion', 'municipio').get(id_ficha=id_ficha)
        except Ficha.DoesNotExist:
            messages.error(request, 'La ficha seleccionada no existe')
            return redirect('crear_programacion')
        
        try:
            resultado = ResultadoAprendizaje.objects.select_related(
                'competencia_programa__programa'
            ).get(id_resultado=id_resultado)
        except ResultadoAprendizaje.DoesNotExist:
            messages.error(request, 'El resultado seleccionado no existe')
            return redirect('crear_programacion')
        
        # ===========================================
        # VALIDACIÓN 3: CONSISTENCIA DEL RESULTADO CON LA FICHA
        # ===========================================
        if resultado.competencia_programa.programa_id != ficha.programa_formacion_id:
            messages.error(request, 'El resultado seleccionado no corresponde al programa de la ficha.')
            return redirect('crear_programacion')
        
        # ===========================================
        # VALIDACIÓN 4: HORAS DISPONIBLES DEL RESULTADO
        # ===========================================
        horas_programadas_resultado = ProgramacionSemanal.objects.filter(
            ficha_id=id_ficha,
            resultado_id=id_resultado
        ).aggregate(total=models.Sum('horas_programadas'))['total'] or 0

        horas_totales_resultado = resultado.horas_estimadas
        horas_por_dia = float(horas)
        
        dias_seleccionados_list = dias_seleccionados.split(',')
        total_dias = len(dias_seleccionados_list)
        horas_totales_programacion = horas_por_dia * total_dias

        if horas_programadas_resultado + horas_totales_programacion > horas_totales_resultado:
            messages.error(
                request, 
                f'⚠️ No hay suficientes horas disponibles.\n'
                f'• Horas ya programadas: {horas_programadas_resultado}\n'
                f'• Horas totales del resultado: {horas_totales_resultado}\n'
                f'• Horas por día: {horas_por_dia}h\n'
                f'• Días programados: {total_dias}\n'
                f'• Total a asignar: {horas_totales_programacion}h\n'
                f'• Horas restantes: {horas_totales_resultado - horas_programadas_resultado}'
            )
            return redirect('crear_programacion')
        
        # ===========================================
        # VALIDACIÓN 5: HORAS DISPONIBLES DE LA FICHA
        # ===========================================
        horas_programadas_ficha = ProgramacionSemanal.objects.filter(
            ficha_id=id_ficha
        ).aggregate(total=models.Sum('horas_programadas'))['total'] or 0
        
        horas_totales_programa = ficha.programa_formacion.total_horas
        
        if horas_programadas_ficha + horas_totales_programacion > horas_totales_programa:
            messages.error(request, f'⚠️ No se pueden asignar más horas a esta ficha. Quedan {horas_totales_programa - horas_programadas_ficha} horas.')
            return redirect('crear_programacion')
        
        # ===========================================
        # VALIDACIÓN 6: VALIDACIÓN DE FECHA (Cualquier día permitido)
        # ===========================================
        try:
            fecha_inicio_date = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
        except ValueError:
            messages.error(request, 'Formato de fecha inválido')
            return redirect('crear_programacion')

    

        # Opcional: Mostrar un mensaje informativo (no bloqueante)
        if fecha_inicio_date.weekday() != 0:
            messages.info(request, '💡 Nota: La semana de programación comenzará el día seleccionado como fecha de inicio.')
            
        
        # ===========================================
        # VALIDACIÓN 7: VALIDACIÓN DE HORAS (DESDE - HASTA)
        # ===========================================
        try:
            hora_desde_obj = datetime.strptime(hora_desde, '%H:%M').time()
            hora_hasta_obj = datetime.strptime(hora_hasta, '%H:%M').time()
            
            minutos_desde = hora_desde_obj.hour * 60 + hora_desde_obj.minute
            minutos_hasta = hora_hasta_obj.hour * 60 + hora_hasta_obj.minute
            
            if minutos_hasta <= minutos_desde:
                messages.error(request, 'La hora "Hasta" debe ser mayor que la hora "Desde"')
                return redirect('crear_programacion')
            
            if ficha.horario:
                hora_inicio_limite = ficha.horario.hora_inicio
                hora_fin_limite = ficha.horario.hora_fin
                jornada_nombre = ficha.horario.jornada
                
                if hora_desde_obj < hora_inicio_limite or hora_hasta_obj > hora_fin_limite:
                    messages.error(
                        request,
                        f'❌ La jornada de la ficha es {jornada_nombre}. '
                        f'Las horas deben estar entre {hora_inicio_limite.strftime("%H:%M")} y {hora_fin_limite.strftime("%H:%M")}. '
                        f'Seleccionaste {hora_desde_obj.strftime("%H:%M")} - {hora_hasta_obj.strftime("%H:%M")}.'
                    )
                    return redirect('crear_programacion')
            else:
                messages.warning(request, '⚠️ La ficha no tiene horario asignado. No se puede validar la jornada.')
            
            if minutos_desde < 7*60 or minutos_hasta > 22*60:
                messages.warning(request, 'Las horas están fuera del rango normal (7:00 - 22:00)')
                
        except ValueError:
            messages.error(request, 'Formato de hora inválido')
            return redirect('crear_programacion')
        
        # ===========================================
        # VALIDACIÓN 8: DÍAS SELECCIONADOS
        # ===========================================
        if not dias_seleccionados:
            messages.error(request, 'Debe seleccionar al menos un día de programación')
            return redirect('crear_programacion')
        
        dias_map = {'LUN': 0, 'MAR': 1, 'MIE': 2, 'JUE': 3, 'VIE': 4, 'SAB': 5}
        dias_list = dias_seleccionados.split(',')
        
        ultimo_dia = max([dias_map.get(d, 0) for d in dias_list])
        fecha_fin_date = fecha_inicio_date + timedelta(days=ultimo_dia)
        
        # ===========================================
        # VALIDACIÓN 9: CONFLICTO DE HORARIO DEL INSTRUCTOR
        # ===========================================
        conflictos_instructor = []
        
        for dia in dias_list:
            offset = dias_map.get(dia, 0)
            fecha_dia = fecha_inicio_date + timedelta(days=offset)
            
            conflictos = ProgramacionSemanal.objects.filter(
                instructor_id=id_instructor,
                fecha_inicio_semana=fecha_inicio_date,
                dias_seleccionados__contains=dia,
            )
            
            for prog in conflictos:
                if prog.hora_desde and prog.hora_hasta:
                    if (hora_desde_obj < prog.hora_hasta and hora_hasta_obj > prog.hora_desde):
                        conflictos_instructor.append({
                            'dia': dia,
                            'fecha': fecha_dia,
                            'jornada': f"{prog.hora_desde.strftime('%H:%M')} - {prog.hora_hasta.strftime('%H:%M')}"
                        })
                else:
                    conflictos_instructor.append({
                        'dia': dia,
                        'fecha': fecha_dia,
                        'jornada': 'Horario no especificado'
                    })
        
        if conflictos_instructor:
            mensaje = "❌ El instructor ya tiene programación en los siguientes días y horarios:\n"
            for c in conflictos_instructor:
                mensaje += f"• {c['dia']} ({c['fecha'].strftime('%d/%m/%Y')}): {c['jornada']}\n"
            messages.error(request, mensaje)
            return redirect('crear_programacion')
        
        # ===========================================
        # VALIDACIÓN 10: CONFLICTO DE AMBIENTE
        # ===========================================
        conflictos_ambiente = []
        
        for dia in dias_list:
            offset = dias_map.get(dia, 0)
            fecha_dia = fecha_inicio_date + timedelta(days=offset)
            
            conflictos = ProgramacionSemanal.objects.filter(
                ambiente_id=id_ambiente,
                fecha_inicio_semana=fecha_inicio_date,
                dias_seleccionados__contains=dia,
            )
            
            for prog in conflictos:
                if prog.hora_desde and prog.hora_hasta:
                    if (hora_desde_obj < prog.hora_hasta and hora_hasta_obj > prog.hora_desde):
                        conflictos_ambiente.append({
                            'dia': dia,
                            'fecha': fecha_dia,
                            'jornada': f"{prog.hora_desde.strftime('%H:%M')} - {prog.hora_hasta.strftime('%H:%M')}"
                        })
                else:
                    conflictos_ambiente.append({
                        'dia': dia,
                        'fecha': fecha_dia,
                        'jornada': 'Horario no especificado'
                    })
        
        if conflictos_ambiente:
            mensaje = "❌ El ambiente ya está ocupado en los siguientes días y horarios:\n"
            for c in conflictos_ambiente:
                mensaje += f"• {c['dia']} ({c['fecha'].strftime('%d/%m/%Y')}): {c['jornada']}\n"
            messages.error(request, mensaje)
            return redirect('crear_programacion')

        # ===========================================
        # VALIDACIÓN 11: CONFLICTO GEOGRÁFICO (CORREGIDA)
        # ===========================================
        if ficha.municipio and ficha.municipio.latitud and ficha.municipio.longitud:
            VELOCIDAD_PROMEDIO_KMH = 35
            
            # Recorrer cada día seleccionado para la NUEVA programación
            for dia in dias_list:
                offset = dias_map.get(dia, 0)
                fecha_nueva = fecha_inicio_date + timedelta(days=offset)
                
                # Buscar todas las programaciones existentes del instructor
                programaciones_existentes = ProgramacionSemanal.objects.filter(
                    instructor_id=id_instructor
                ).select_related('ficha__municipio')
                
                for prog_existente in programaciones_existentes:
                    if not prog_existente.dias_seleccionados:
                        continue
                    
                    # Para cada día de la programación existente, calcular su fecha real
                    for dia_existente in prog_existente.get_dias_list():
                        if dia_existente not in dias_map:
                            continue
                        
                        offset_existente = dias_map.get(dia_existente, 0)
                        fecha_existente = prog_existente.fecha_inicio_semana + timedelta(days=offset_existente)
                        
                        # 🔴 CRUCIAL: Solo verificar si es el MISMO DÍA
                        if fecha_nueva != fecha_existente:
                            continue  # Días diferentes, no hay conflicto
                        
                        # Verificar que tengan municipio y coordenadas
                        if not (prog_existente.ficha and prog_existente.ficha.municipio and 
                                prog_existente.ficha.municipio.latitud and prog_existente.ficha.municipio.longitud):
                            continue
                        
                        # Si es el mismo municipio, no hay conflicto geográfico
                        if prog_existente.ficha.municipio.id_municipio == ficha.municipio.id_municipio:
                            continue
                        
                        # Calcular distancia
                        distancia = calcular_distancia_haversine(
                            float(ficha.municipio.latitud), float(ficha.municipio.longitud),
                            float(prog_existente.ficha.municipio.latitud), float(prog_existente.ficha.municipio.longitud)
                        )
                        
                        if distancia is None:
                            continue
                        
                        hora_exist_desde = prog_existente.hora_desde
                        hora_exist_hasta = prog_existente.hora_hasta
                        
                        if not hora_exist_desde or not hora_exist_hasta:
                            continue
                        
                        min_nueva_desde = hora_desde_obj.hour * 60 + hora_desde_obj.minute
                        min_nueva_hasta = hora_hasta_obj.hour * 60 + hora_hasta_obj.minute
                        min_exist_desde = hora_exist_desde.hour * 60 + hora_exist_desde.minute
                        min_exist_hasta = hora_exist_hasta.hour * 60 + hora_exist_hasta.minute
                        
                        tiempo_viaje_min = (distancia / VELOCIDAD_PROMEDIO_KMH) * 60
                        
                        # CASO 1: Nueva clase es DESPUÉS de la existente
                        if min_nueva_desde >= min_exist_hasta:
                            tiempo_disponible = min_nueva_desde - min_exist_hasta
                            if tiempo_disponible < tiempo_viaje_min:
                                messages.error(
                                    request,
                                    f'❌ CONFLICTO GEOGRÁFICO en {dia} {fecha_nueva.strftime("%d/%m/%Y")}:\n'
                                    f'• Clase existente: {hora_exist_desde.strftime("%H:%M")} - {hora_exist_hasta.strftime("%H:%M")} '
                                    f'en {prog_existente.ficha.municipio.nombre_municipio}\n'
                                    f'• Nueva clase: {hora_desde_obj.strftime("%H:%M")} - {hora_hasta_obj.strftime("%H:%M")} '
                                    f'en {ficha.municipio.nombre_municipio}\n'
                                    f'• Distancia: {distancia:.1f} km → viaje estimado: {tiempo_viaje_min:.0f} min\n'
                                    f'• Tiempo disponible: {tiempo_disponible} min\n'
                                    f'⚠️ No hay tiempo suficiente para desplazarse.'
                                )
                                return redirect('crear_programacion')
                        
                        # CASO 2: Nueva clase es ANTES de la existente
                        elif min_nueva_hasta <= min_exist_desde:
                            tiempo_disponible = min_exist_desde - min_nueva_hasta
                            if tiempo_disponible < tiempo_viaje_min:
                                messages.error(
                                    request,
                                    f'❌ CONFLICTO GEOGRÁFICO en {dia} {fecha_nueva.strftime("%d/%m/%Y")}:\n'
                                    f'• Nueva clase: {hora_desde_obj.strftime("%H:%M")} - {hora_hasta_obj.strftime("%H:%M")} '
                                    f'en {ficha.municipio.nombre_municipio}\n'
                                    f'• Clase existente: {hora_exist_desde.strftime("%H:%M")} - {hora_exist_hasta.strftime("%H:%M")} '
                                    f'en {prog_existente.ficha.municipio.nombre_municipio}\n'
                                    f'• Distancia: {distancia:.1f} km → viaje estimado: {tiempo_viaje_min:.0f} min\n'
                                    f'• Tiempo disponible: {tiempo_disponible} min\n'
                                    f'⚠️ No hay tiempo suficiente para desplazarse.'
                                )
                                return redirect('crear_programacion')
                        
                        # CASO 3: Horarios se solapan
                        else:
                            messages.error(
                                request,
                                f'❌ CONFLICTO GEOGRÁFICO en {dia} {fecha_nueva.strftime("%d/%m/%Y")} (horarios solapados):\n'
                                f'• Clase existente: {hora_exist_desde.strftime("%H:%M")} - {hora_exist_hasta.strftime("%H:%M")}\n'
                                f'• Nueva clase: {hora_desde_obj.strftime("%H:%M")} - {hora_hasta_obj.strftime("%H:%M")}\n'
                                f'⚠️ Los horarios se solapan en municipios diferentes.'
                            )
                            return redirect('crear_programacion')
        
        # ===========================================
        # VERIFICAR QUE EL RESULTADO NO ESTÉ COMPLETADO
        # ===========================================
        if horas_programadas_resultado >= horas_totales_resultado:
            messages.error(request, f'✅ Este resultado ya está completado. Se han programado todas las {horas_totales_resultado} horas.')
            return redirect('crear_programacion')
        
        # ===========================================
        # CREAR LA PROGRAMACIÓN
        # ===========================================
        try:
            programacion = ProgramacionSemanal(
                ficha_id=id_ficha,
                instructor_id=id_instructor,
                resultado_id=id_resultado,
                ambiente_id=id_ambiente,
                año=fecha_inicio_date.year,
                fecha_inicio_semana=fecha_inicio_date,
                fecha_fin_semana=fecha_fin_date,
                horas_programadas=horas_totales_programacion,
                hora_desde=hora_desde_obj,
                hora_hasta=hora_hasta_obj,
                dias_seleccionados=dias_seleccionados,
                creado_por=usuario_como_dinamizador,
            )
            programacion.save()
            
            horas_restantes_resultado = horas_totales_resultado - (horas_programadas_resultado + horas_totales_programacion)
            
            mensaje = f'✅ Programación creada exitosamente.\n'
            mensaje += f'📊 Horas asignadas: {horas_totales_programacion}h ({horas_por_dia}h/día × {total_dias} días)\n'
            mensaje += f'📚 Horas restantes del resultado: {horas_restantes_resultado}h de {horas_totales_resultado}h\n'
            
            if horas_restantes_resultado <= 0:
                mensaje += '🎉 ¡El resultado de aprendizaje está COMPLETADO!'
            
            messages.success(request, mensaje)
            
            return redirect('listar_programaciones')
            
        except Exception as e:
            messages.error(request, f'Error al crear programación: {str(e)}')
            return redirect('crear_programacion')
    
    context = {
        'user': usuario_actual,
        'user_como_dinamizador': usuario_como_dinamizador,
        'user_equipo': usuario_como_dinamizador.equipo,
        'instructores': instructores,
        'equipos_ejecutores': equipos_ejecutores,
        'fichas': fichas,
        'resultados': resultados,
        'ambientes': ambientes,
        'roles_flat': roles_flat,
        'multiple_roles': multiple_roles,
    }
    
    return render(request, 'crear_programacion.html', context)

def get_instructores_por_equipo(request):
    """Vista AJAX para obtener instructores según el equipo seleccionado"""
    equipo_id = request.GET.get('equipo_id')
    dinamizador_id = request.GET.get('dinamizador_id')

    # Equipos transversales: visibles para TODOS los dinamizadores
    EQUIPOS_TRANSVERSALES = [2, 3]  # TRANSVERSAL y Bilingüismo

    if not dinamizador_id:
        return JsonResponse({'error': 'No se proporcionó dinamizador'}, status=400)

    if equipo_id and equipo_id != '':
        try:
            equipo_id_int = int(equipo_id)
            if equipo_id_int in EQUIPOS_TRANSVERSALES:
                # Equipo transversal: todos los instructores de ese equipo
                instructores = Usuario.objects.filter(
                    equipo_id=equipo_id_int,
                    rol__nombre_rol='instructor',
                    activo=True
                ).select_related('equipo')
            else:
                # Equipo propio: solo los instructores asignados a este dinamizador
                instructores = Usuario.objects.filter(
                    dinamizador_id=dinamizador_id,
                    equipo_id=equipo_id_int,
                    rol__nombre_rol='instructor',
                    activo=True
                ).select_related('equipo')
        except ValueError:
            instructores = Usuario.objects.none()
    else:
        # Sin filtro: propios del dinamizador + todos los transversales
        propios = Usuario.objects.filter(
            dinamizador_id=dinamizador_id,
            rol__nombre_rol='instructor',
            activo=True
        )
        transversales = Usuario.objects.filter(
            equipo_id__in=EQUIPOS_TRANSVERSALES,
            rol__nombre_rol='instructor',
            activo=True
        )
        instructores = (propios | transversales).distinct().select_related('equipo')
    
    instructores_list = []
    for instructor in instructores:
        instructores_list.append({
            'id': instructor.id_usuario,
            'nombre': instructor.nombre,
            'email': instructor.email,
            'equipo': instructor.equipo.nombre_equipo if instructor.equipo else 'Sin equipo',
            'equipo_id': instructor.equipo.id_equipo if instructor.equipo else None
        })
    
    print(f"Enviando {len(instructores_list)} instructores")
    return JsonResponse({
        'success': True,
        'instructores': instructores_list,
        'total': len(instructores_list)
    })


def get_ficha_completa_api(request):
    """Vista AJAX para obtener datos completos de una ficha"""
    ficha_id = request.GET.get('ficha_id')
    
    if not ficha_id:
        return JsonResponse({'error': 'No se proporcionó ficha'}, status=400)
    
    try:
        ficha = Ficha.objects.select_related('horario', 'municipio', 'programa_formacion').get(id_ficha=ficha_id)
        
        return JsonResponse({
            'success': True,
            'fecha_inicio': ficha.fecha_inicio.strftime('%Y-%m-%d'),
            'fecha_fin': ficha.fecha_fin.strftime('%Y-%m-%d') if ficha.fecha_fin else None,
            'horario_jornada': ficha.horario.jornada if ficha.horario else None,
            'horario_descripcion': ficha.horario.descripcion if ficha.horario else None,
            'horario_desde': ficha.horario.hora_inicio.strftime('%H:%M') if ficha.horario else None,
            'horario_hasta': ficha.horario.hora_fin.strftime('%H:%M') if ficha.horario else None,
            'municipio_nombre': ficha.municipio.nombre_municipio if ficha.municipio else None,
            'programa_nombre': ficha.programa_formacion.nombre_programa,
        })
    except Ficha.DoesNotExist:
        return JsonResponse({'error': 'Ficha no encontrada'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def get_fechas_programadas(self):
    """Retorna las fechas concretas de cada día programado"""
    from datetime import timedelta
    fechas = []
    dias_map = {
        'LUN': 0, 'MAR': 1, 'MIE': 2, 'JUE': 3, 'VIE': 4, 'SAB': 5
    }
    for dia in self.get_dias_list():
        if dia in dias_map:
            fecha = self.fecha_inicio_semana + timedelta(days=dias_map[dia])
            fechas.append(fecha)
    return fechas


def get_resultados_con_horas(request):
    """Vista AJAX que devuelve resultados con sus horas restantes para una ficha"""
    ficha_id = request.GET.get('ficha_id')
    
    if not ficha_id:
        return JsonResponse({'error': 'No se proporcionó ficha'}, status=400)
    
    try:
        ficha = Ficha.objects.get(id_ficha=ficha_id)
        programa = ficha.programa_formacion
        
        # Obtener resultados del programa
        resultados = ResultadoAprendizaje.objects.filter(
            competencia_programa__programa=programa
        ).select_related('competencia_programa__competencia').order_by(
            'competencia_programa__competencia__codigo_competencia', 'orden'
        )
        
        resultados_list = []
        for res in resultados:
            horas_info = get_horas_restantes_resultado(res.id_resultado, ficha_id)
            
            if horas_info and horas_info['restantes'] > 0:  # Solo mostrar si quedan horas
                resultados_list.append({
                    'id': res.id_resultado,
                    'nombre': res.nombre_resultado,
                    'competencia': res.competencia_programa.competencia.codigo_competencia,
                    'competencia_nombre': res.competencia_programa.competencia.nombre_competencia[:50],
                    'horas_totales': horas_info['totales'],
                    'horas_restantes': horas_info['restantes'],
                    'horas_programadas': horas_info['programadas'],
                    'porcentaje': horas_info['porcentaje'],
                    'orden': res.orden
                })
        
        return JsonResponse({
            'success': True,
            'resultados': resultados_list,
            'programa': programa.nombre_programa,
            'total_resultados': len(resultados_list)
        })
        
    except Ficha.DoesNotExist:
        return JsonResponse({'error': 'Ficha no encontrada'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def get_competencias_por_ficha(request):
    ficha_id = request.GET.get('ficha_id')
    if not ficha_id:
        return JsonResponse({'error': 'No se proporcionó ficha'}, status=400)
    
    try:
        ficha = Ficha.objects.get(id_ficha=ficha_id)
        programa = ficha.programa_formacion

        # Buscar competencias_por_programa para este programa
        competencias_programa = CompetenciaPorPrograma.objects.filter(
            programa=programa
        ).select_related('competencia')

        competencias_list = []
        for cp in competencias_programa:
            competencias_list.append({
                'id': cp.id,           # ← este es el id_competencia_programa
                'competencia_id': cp.competencia.id_competencia,
                'codigo': cp.competencia.codigo_competencia,
                'nombre': cp.competencia.nombre_competencia[:80],
                'horas_totales': cp.horas_totales
            })

        return JsonResponse({
            'success': True,
            'competencias': competencias_list,
            'programa': programa.nombre_programa
        })
    except Ficha.DoesNotExist:
        return JsonResponse({'error': 'Ficha no encontrada'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def get_resultados_por_ficha(request):
    """Vista AJAX que devuelve TODOS los resultados de aprendizaje de una ficha"""
    ficha_id = request.GET.get('ficha_id')
    instructor_id = request.GET.get('instructor_id')
    
    if not ficha_id:
        return JsonResponse({'error': 'No se proporcionó ficha'}, status=400)
    
    try:
        ficha = Ficha.objects.get(id_ficha=ficha_id)
        programa = ficha.programa_formacion
        
        # Obtener todos los resultados del programa
        resultados = ResultadoAprendizaje.objects.filter(
            competencia_programa__programa=programa
        ).select_related('competencia_programa__competencia').order_by(
            'competencia_programa__competencia__codigo_competencia', 'orden'
        )
        
        resultados_list = []
        for res in resultados:
            # Calcular horas restantes
            query_prog = ProgramacionSemanal.objects.filter(
                resultado_id=res.id_resultado,
                ficha_id=ficha_id
            )
            if instructor_id:
                query_prog = query_prog.filter(instructor_id=instructor_id)
            
            horas_programadas = query_prog.aggregate(total=Sum('horas_programadas'))['total'] or 0
            horas_restantes = res.horas_estimadas - horas_programadas
            completado = horas_restantes <= 0
            
            resultados_list.append({
                'id': res.id_resultado,
                'nombre': res.nombre_resultado,
                'horas': res.horas_estimadas,
                'horas_programadas': horas_programadas,
                'horas_restantes': horas_restantes,
                'completado': completado,
                'orden': res.orden,
                'competencia_programa_id': res.competencia_programa_id,
                'competencia_nombre': res.competencia_programa.competencia.nombre_competencia[:80],
                'competencia_codigo': res.competencia_programa.competencia.codigo_competencia
            })
        
        return JsonResponse({
            'success': True,
            'resultados': resultados_list,
            'programa': programa.nombre_programa,
            'total_resultados': len(resultados_list)
        })
        
    except Ficha.DoesNotExist:
        return JsonResponse({'error': 'Ficha no encontrada'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    

def get_resultados_por_competencia(request):
    competencia_programa_id = request.GET.get('competencia_programa_id')
    instructor_id = request.GET.get('instructor_id')
    ficha_id = request.GET.get('ficha_id')

    if not competencia_programa_id:
        return JsonResponse({'error': 'No se proporcionó competencia'}, status=400)

    try:
        resultados = ResultadoAprendizaje.objects.filter(
            competencia_programa_id=competencia_programa_id
        ).order_by('orden')

        resultados_list = []
        for res in resultados:
            horas_totales = res.horas_estimadas

            # Calcular horas ya programadas para este resultado
            query_prog = ProgramacionSemanal.objects.filter(resultado_id=res.id_resultado)
            if instructor_id:
                query_prog = query_prog.filter(instructor_id=instructor_id)
            if ficha_id:
                query_prog = query_prog.filter(ficha_id=ficha_id)

            horas_programadas = query_prog.aggregate(total=Sum('horas_programadas'))['total'] or 0
            horas_restantes = horas_totales - horas_programadas
            completado = horas_restantes <= 0

            resultados_list.append({
                'id': res.id_resultado,
                'nombre': res.nombre_resultado,
                'horas': horas_totales,
                'horas_programadas': horas_programadas,
                'horas_restantes': horas_restantes,
                'completado': completado,
                'orden': res.orden
            })

        return JsonResponse({
            'success': True,
            'resultados': resultados_list
        })

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def editar_programacion_view(request, programacion_id):
    if 'usuario_id' not in request.session:
        messages.error(request, 'Debes iniciar sesión primero')
        return redirect('login')
    
    usuario_actual = Usuario.objects.get(id_usuario=request.session['usuario_id'])
    
    # Verificar si tiene rol dinamizador
    tiene_rol_dinamizador = Usuario.objects.filter(
        email=usuario_actual.email,
        rol__nombre_rol='dinamizador',
        activo=True
    ).exists()
    
    if not tiene_rol_dinamizador:
        messages.error(request, 'No tienes permiso para acceder a esta página')
        return redirect('dashboard')
    
    usuario_como_dinamizador = Usuario.objects.get(
        email=usuario_actual.email,
        rol__nombre_rol='dinamizador',
        activo=True
    )
    
    programacion = get_object_or_404(ProgramacionSemanal, id_programacion=programacion_id)
    
    
    # Verificar permiso (que haya sido creado por él o que el instructor esté a su cargo)
    if programacion.creado_por != usuario_como_dinamizador and programacion.instructor.dinamizador != usuario_como_dinamizador:
        messages.error(request, 'No tienes permiso para editar esta programación')
        return redirect('listar_programaciones')
    
    # Obtener instructores a cargo
    instructores = Usuario.objects.filter(
        dinamizador=usuario_como_dinamizador,
        rol__nombre_rol='instructor',
        activo=True
    )
    
    # Obtener fichas activas
    fichas = Ficha.objects.filter(activa=True).select_related('programa_formacion', 'horario', 'municipio')
    
    # CORREGIDO: Obtener resultados con la relación correcta
    resultados = ResultadoAprendizaje.objects.all().select_related(
        'competencia_programa__competencia'  # Acceso correcto a través de competencia_programa
    )
    
    ambientes = Ambiente.objects.filter(activo=True)
    
    if request.method == 'POST':
        # Recoger datos del formulario
        programacion.ficha_id = request.POST.get('ficha')
        programacion.instructor_id = request.POST.get('instructor')
        programacion.resultado_id = request.POST.get('resultado')
        programacion.ambiente_id = request.POST.get('ambiente')
        programacion.horas_programadas = request.POST.get('horas')
        
        # Validar que el instructor pertenezca al dinamizador
        if programacion.instructor_id:
            instructor_valido = instructores.filter(id_usuario=programacion.instructor_id).exists()
            if not instructor_valido:
                messages.error(request, 'El instructor seleccionado no está a tu cargo')
                return redirect('editar_programacion', programacion_id=programacion_id)
        
        # ===========================================
        # VALIDACIONES ADICIONALES (opcional)
        # ===========================================
        try:
            # Validar que el resultado corresponda al programa de la ficha
            ficha = Ficha.objects.get(id_ficha=programacion.ficha_id)
            resultado = ResultadoAprendizaje.objects.get(id_resultado=programacion.resultado_id)
            
            if resultado.competencia_programa.programa_id != ficha.programa_formacion_id:
                messages.error(request, 'El resultado seleccionado no corresponde al programa de la ficha')
                return redirect('editar_programacion', programacion_id=programacion_id)
            
            programacion.save()
            messages.success(request, 'Programación actualizada exitosamente')
            return redirect('listar_programaciones')
            
        except Ficha.DoesNotExist:
            messages.error(request, 'La ficha seleccionada no existe')
        except ResultadoAprendizaje.DoesNotExist:
            messages.error(request, 'El resultado seleccionado no existe')
        except Exception as e:
            messages.error(request, f'Error al actualizar: {str(e)}')
    
    context = {
        'user': usuario_actual,
        'prog': programacion,
        'instructores': instructores,
        'fichas': fichas,
        'resultados': resultados,
        'ambientes': ambientes,
    }
    
    return render(request, 'editar_programacion.html', context)


def get_horas_totales_instructor(instructor_id, mes=None, año=None):
    """
    Calcula las horas totales de un instructor en un mes específico:
    - Horas de programación (ProgramacionSemanal)
    - Horas de radicados aprobados (HoraRadicado)
    """
    if mes is None:
        mes = timezone.now().month
    if año is None:
        año = timezone.now().year
    
    # Horas de programación
    programaciones = ProgramacionSemanal.objects.filter(
        instructor_id=instructor_id,
        fecha_inicio_semana__year=año,
        fecha_inicio_semana__month=mes
    )
    
    horas_programacion = 0
    for prog in programaciones:
        if prog.hora_desde and prog.hora_hasta:
            horas_por_dia = calcular_horas_por_jornada(
                prog.hora_desde,
                prog.hora_hasta
            )
            if prog.dias_seleccionados:
                dias = len(prog.get_dias_list())
            else:
                dias = 1
            horas_programacion += horas_por_dia * dias
        else:
            horas_programacion += prog.horas_programadas
    
    # Horas de radicados
    horas_radicados = HoraRadicado.objects.filter(
        instructor_id=instructor_id,
        mes=mes,
        año=año
    ).aggregate(total=Sum('horas'))['total'] or 0
    
    total_horas = horas_programacion + horas_radicados
    
    return {
        'programacion': horas_programacion,
        'radicados': horas_radicados,
        'total': total_horas
    }



def get_horas_restantes_resultado(resultado_id, ficha_id=None):
    """
    Calcula las horas restantes de un resultado de aprendizaje.
    Considera las horas reales por día * días programados.
    """
    try:
        resultado = ResultadoAprendizaje.objects.get(id_resultado=resultado_id)
        horas_totales = resultado.horas_estimadas
        
        # Obtener todas las programaciones de este resultado
        query = ProgramacionSemanal.objects.filter(resultado_id=resultado_id)
        if ficha_id:
            query = query.filter(ficha_id=ficha_id)
        
        # Sumar horas reales (considerando días y horas por día)
        horas_programadas = 0
        for prog in query:
            # Usar horas_programadas si está disponible, o calcular
            if prog.hora_desde and prog.hora_hasta:
                # Calcular horas por día
                minutos_desde = prog.hora_desde.hour * 60 + prog.hora_desde.minute
                minutos_hasta = prog.hora_hasta.hour * 60 + prog.hora_hasta.minute
                horas_por_dia = (minutos_hasta - minutos_desde) / 60
                
                # Días programados
                dias = len(prog.get_dias_list()) if prog.dias_seleccionados else 1
                
                horas_programadas += horas_por_dia * dias
            else:
                horas_programadas += prog.horas_programadas
        
        horas_restantes = horas_totales - horas_programadas
        
        return {
            'totales': horas_totales,
            'programadas': horas_programadas,
            'restantes': horas_restantes,
            'porcentaje': round((horas_programadas / horas_totales * 100), 1) if horas_totales > 0 else 0,
            'completado': horas_restantes <= 0
        }
    except ResultadoAprendizaje.DoesNotExist:
        return None



def eliminar_programacion_view(request, programacion_id):
    if 'usuario_id' not in request.session:
        messages.error(request, 'Debes iniciar sesión primero')
        return redirect('login')
    
    usuario_actual = Usuario.objects.get(id_usuario=request.session['usuario_id'])
    
    tiene_rol_dinamizador = Usuario.objects.filter(
        email=usuario_actual.email,
        rol__nombre_rol='dinamizador',
        activo=True
    ).exists()
    
    if not tiene_rol_dinamizador:
        messages.error(request, 'No tienes permiso para acceder a esta página')
        return redirect('dashboard')
    
    usuario_como_dinamizador = Usuario.objects.get(
        email=usuario_actual.email,
        rol__nombre_rol='dinamizador',
        activo=True
    )
    
    if request.method == 'POST':
        programacion = get_object_or_404(ProgramacionSemanal, id_programacion=programacion_id)
        
        if programacion.creado_por == usuario_como_dinamizador:
            programacion.delete()
            messages.success(request, 'Programación eliminada exitosamente')
        else:
            messages.error(request, 'No tienes permiso para eliminar esta programación')
    
    return redirect('listar_programaciones')

def get_progreso_ficha(ficha_id):
    """Calcula el progreso de una ficha"""
    programaciones = ProgramacionSemanal.objects.filter(ficha_id=ficha_id)
    horas_programadas = programaciones.aggregate(total=Sum('horas_programadas'))['total'] or 0
    
    ficha = Ficha.objects.get(id_ficha=ficha_id)
    horas_totales = ficha.programa_formacion.total_horas
    
    porcentaje = (horas_programadas / horas_totales * 100) if horas_totales > 0 else 0
    
    return {
        'programadas': horas_programadas,
        'totales': horas_totales,
        'porcentaje': round(porcentaje, 2),
        'restantes': horas_totales - horas_programadas
    }


def get_progreso_resultado(resultado_id, ficha_id=None):
    """Calcula el progreso de un resultado de aprendizaje"""
    query = ProgramacionSemanal.objects.filter(resultado_id=resultado_id)
    if ficha_id:
        query = query.filter(ficha_id=ficha_id)
    
    horas_programadas = query.aggregate(total=Sum('horas_programadas'))['total'] or 0
    
    resultado = ResultadoAprendizaje.objects.get(id_resultado=resultado_id)
    horas_totales = resultado.horas_estimadas
    
    return {
        'programadas': horas_programadas,
        'totales': horas_totales,
        'porcentaje': round((horas_programadas / horas_totales * 100), 2) if horas_totales > 0 else 0,
        'restantes': horas_totales - horas_programadas
    }