from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
from django.db.models import Q
from .models import Usuario, Rol, EquipoEjecutor, ProgramaFormacion, Competencia, ResultadoAprendizaje, Ficha, Ambiente, ProgramacionSemanal
from django.utils import timezone
from datetime import datetime, timedelta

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
    
    context = {
        'roles': roles,
        'equipos': equipos_con_info,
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

# ============= FUNCIONES DE DASHBOARD =============

def dashboard_view(request):
    if 'usuario_id' not in request.session:
        messages.error(request, 'Debes iniciar sesión primero')
        return redirect('login')
    
    usuario_actual = Usuario.objects.select_related('rol', 'equipo', 'coordinador', 'dinamizador').get(
        id_usuario=request.session['usuario_id']
    )
    
    # Obtener TODOS los usuarios con el mismo email
    usuarios_mismo_email = Usuario.objects.filter(
        email=usuario_actual.email, 
        activo=True
    ).select_related('rol', 'equipo')
    
    multiple_roles = usuarios_mismo_email.count() > 1
    roles_flat = [u.rol.nombre_rol for u in usuarios_mismo_email]
    
    context = {
        'user': usuario_actual,
        'multiple_roles': multiple_roles,
        'roles_flat': roles_flat,
    }
    
    # Datos específicos según el rol ACTIVO
    if usuario_actual.rol.nombre_rol == 'coordinador':
        context['dinamizadores'] = Usuario.objects.filter(
            coordinador=usuario_actual,
            rol__nombre_rol='dinamizador',
            activo=True
        ).select_related('equipo')
    
    elif usuario_actual.rol.nombre_rol == 'dinamizador':
        context['instructores'] = Usuario.objects.filter(
            dinamizador=usuario_actual,
            rol__nombre_rol='instructor',
            activo=True
        ).select_related('equipo', 'coordinador')
    
    elif usuario_actual.rol.nombre_rol == 'instructor':
        context['mi_programacion'] = ProgramacionSemanal.objects.filter(
            instructor=usuario_actual
        ).select_related('ficha', 'resultado', 'ambiente')[:10]
        context['mi_dinamizador'] = usuario_actual.dinamizador
    
    return render(request, 'dashboard.html', context)

# ============= FUNCIONES DE PROGRAMACIÓN =============

def listar_programaciones_view(request):
    if 'usuario_id' not in request.session:
        messages.error(request, 'Debes iniciar sesión primero')
        return redirect('login')
    
    usuario_actual = Usuario.objects.get(id_usuario=request.session['usuario_id'])
    
    # Verificar si el usuario tiene ROL DE DINAMIZADOR (aunque no sea el activo)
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
    
    # Obtener instructores a cargo de este dinamizador
    instructores = Usuario.objects.filter(
        dinamizador=usuario_como_dinamizador,
        rol__nombre_rol='instructor',
        activo=True
    )
    
    # Obtener programaciones de esos instructores
    programaciones = ProgramacionSemanal.objects.filter(
        instructor__in=instructores
    ).select_related('ficha', 'instructor', 'resultado', 'ambiente').order_by('-fecha_inicio_semana')
    
    context = {
        'user': usuario_actual,  # Mantenemos el usuario actual (instructor)
        'user_como_dinamizador': usuario_como_dinamizador,
        'programaciones': programaciones,
        'instructores': instructores,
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
    
    # Obtener instructores a cargo
    instructores = Usuario.objects.filter(
        dinamizador=usuario_como_dinamizador,
        rol__nombre_rol='instructor',
        activo=True
    ).select_related('equipo')
    
    # Obtener fichas activas
    fichas = Ficha.objects.filter(activa=True).select_related('programa_formacion')
    
    # CORREGIDO: Obtener resultados de aprendizaje con la relación correcta
    resultados = ResultadoAprendizaje.objects.all().select_related(
        'competencia_programa__competencia'  # Accedemos a competencia a través de competencia_programa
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
        horas = request.POST.get('horas')
        observaciones = request.POST.get('observaciones', '')
        
        # Validar que el instructor pertenezca al dinamizador
        instructor_valido = instructores.filter(id_usuario=id_instructor).exists()
        if not instructor_valido:
            messages.error(request, 'El instructor seleccionado no está a tu cargo')
            return redirect('crear_programacion')
        
        # Validar que la ficha exista
        try:
            ficha = Ficha.objects.get(id_ficha=id_ficha)
        except Ficha.DoesNotExist:
            messages.error(request, 'La ficha seleccionada no existe')
            return redirect('crear_programacion')
        
        # Validar que el resultado exista
        try:
            resultado = ResultadoAprendizaje.objects.get(id_resultado=id_resultado)
        except ResultadoAprendizaje.DoesNotExist:
            messages.error(request, 'El resultado seleccionado no existe')
            return redirect('crear_programacion')
        
        # Verificar que el resultado pertenezca al programa de la ficha
        if resultado.competencia_programa.programa_id != ficha.programa_formacion_id:
            messages.error(request, 'El resultado seleccionado no corresponde al programa de la ficha')
            return redirect('crear_programacion')
        
        # Calcular fecha fin
        try:
            fecha_inicio_date = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
        except ValueError:
            messages.error(request, 'Formato de fecha inválido')
            return redirect('crear_programacion')
            
        fecha_fin = fecha_inicio_date + timedelta(days=5)
        
        # Crear programación
        try:
            programacion = ProgramacionSemanal(
                ficha_id=id_ficha,
                instructor_id=id_instructor,
                resultado_id=id_resultado,
                ambiente_id=id_ambiente,
                año=fecha_inicio_date.year,
                fecha_inicio_semana=fecha_inicio_date,
                fecha_fin_semana=fecha_fin,
                horas_programadas=horas,
                observaciones=observaciones,
                creado_por=usuario_como_dinamizador
            )
            programacion.save()
            messages.success(request, 'Programación creada exitosamente')
            return redirect('listar_programaciones')
        except Exception as e:
            messages.error(request, f'Error al crear programación: {str(e)}')
    
    context = {
        'user': usuario_actual,
        'user_como_dinamizador': usuario_como_dinamizador,
        'instructores': instructores,
        'fichas': fichas,
        'resultados': resultados,
        'ambientes': ambientes,
    }
    
    return render(request, 'crear_programacion.html', context)

def get_resultados_por_ficha(request):
    ficha_id = request.GET.get('ficha_id')
    
    if not ficha_id:
        return JsonResponse({'error': 'No se proporcionó ficha'}, status=400)
    
    try:
        ficha = Ficha.objects.get(id_ficha=ficha_id)
        programa = ficha.programa_formacion
        
        # Obtener resultados a través de competencia_programa
        resultados = ResultadoAprendizaje.objects.filter(
            competencia_programa__programa=programa
        ).select_related('competencia_programa__competencia').order_by(
            'competencia_programa__competencia__codigo_competencia', 'orden'
        )
        
        resultados_list = []
        for res in resultados:
            resultados_list.append({
                'id': res.id_resultado,
                'nombre': res.nombre_resultado,
                'competencia': res.competencia_programa.competencia.codigo_competencia,
                'competencia_nombre': res.competencia_programa.competencia.nombre_competencia[:50],
                'horas': res.horas_estimadas,
                'orden': res.orden
            })
        
        return JsonResponse({
            'success': True,
            'resultados': resultados_list,
            'programa': programa.nombre_programa
        })
        
    except Ficha.DoesNotExist:
        return JsonResponse({'error': 'Ficha no encontrada'}, status=404)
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
    
    instructores = Usuario.objects.filter(
        dinamizador=usuario_como_dinamizador,
        rol__nombre_rol='instructor',
        activo=True
    )
    
    fichas = Ficha.objects.filter(activa=True)
    # Obtener resultados de aprendizaje
    resultados = ResultadoAprendizaje.objects.all().select_related('competencia')
    ambientes = Ambiente.objects.filter(activo=True)
    
    if request.method == 'POST':
        programacion.ficha_id = request.POST.get('ficha')
        programacion.instructor_id = request.POST.get('instructor')
        programacion.resultado_id = request.POST.get('resultado')
        programacion.ambiente_id = request.POST.get('ambiente')
        programacion.horas_programadas = request.POST.get('horas')
        programacion.observaciones = request.POST.get('observaciones', '')
        
        try:
            programacion.save()
            messages.success(request, 'Programación actualizada exitosamente')
            return redirect('listar_programaciones')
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