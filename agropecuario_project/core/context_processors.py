# core/context_processors.py
from .models import Usuario

def user_roles(request):
    """Context processor que añade los roles del usuario a todas las plantillas"""
    context = {}
    
    if request.user.is_authenticated and hasattr(request, 'session') and 'usuario_id' in request.session:
        try:
            usuario_actual = Usuario.objects.get(id_usuario=request.session['usuario_id'])
            
            # Obtener TODOS los usuarios con el mismo email
            usuarios_mismo_email = Usuario.objects.filter(
                email=usuario_actual.email, 
                activo=True
            ).select_related('rol')
            
            roles_flat = [u.rol.nombre_rol for u in usuarios_mismo_email]
            multiple_roles = len(usuarios_mismo_email) > 1
            
            context['roles_flat'] = roles_flat
            context['multiple_roles'] = multiple_roles
            
        except Usuario.DoesNotExist:
            pass
    
    return context

