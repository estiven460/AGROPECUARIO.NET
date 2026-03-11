from django.contrib import admin
from django.urls import path
from core import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.login_view, name='login'),
    path('registro/', views.registro_view, name='registro'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('logout/', views.logout_view, name='logout'),
    path('cambiar-rol/', views.cambiar_rol_view, name='cambiar_rol'),
    
    # URLs de programación
    path('programaciones/', views.listar_programaciones_view, name='listar_programaciones'),
    path('programaciones/crear/', views.crear_programacion_view, name='crear_programacion'),
    path('programaciones/editar/<int:programacion_id>/', views.editar_programacion_view, name='editar_programacion'),
    path('programaciones/eliminar/<int:programacion_id>/', views.eliminar_programacion_view, name='eliminar_programacion'),
    path('api/get-resultados/', views.get_resultados_por_ficha, name='get_resultados'),
]