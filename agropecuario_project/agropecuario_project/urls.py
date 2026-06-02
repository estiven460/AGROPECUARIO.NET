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
    path('mi-programacion/', views.mi_programacion_view, name='mi_programacion'),
    
    # URLs para fichas
    path('fichas/', views.listar_fichas_view, name='listar_fichas'),
    path('fichas/crear/', views.crear_ficha_view, name='crear_ficha'),
    path('fichas/editar/<int:ficha_id>/', views.editar_ficha_view, name='editar_ficha'),
    path('fichas/eliminar/<int:ficha_id>/', views.eliminar_ficha_view, name='eliminar_ficha'),
    
    # URLs de radicados
    path('radicados/', views.listar_radicados_view, name='listar_radicados'),
    path('radicados/crear/', views.crear_radicado_view, name='crear_radicado'),
    path('radicados/aprobar/<int:radicado_id>/', views.aprobar_radicado_view, name='aprobar_radicado'),
    path('radicados/cargar/<int:radicado_id>/', views.cargar_archivo_radicado_view, name='cargar_archivo_radicado'),
    
    # APIs
    path('api/get-competencias-por-ficha/', views.get_competencias_por_ficha, name='get_competencias'),
    path('api/get-resultados-por-competencia/', views.get_resultados_por_competencia, name='get_resultados'),
    path('api/get-resultados-con-horas/', views.get_resultados_con_horas, name='get_resultados_con_horas'),
    path('api/get-instructores-por-equipo/', views.get_instructores_por_equipo, name='get_instructores_equipo'),
    path('api/actualizar-coordenadas/', views.actualizar_coordenadas_municipios, name='actualizar_coordenadas'),
    path('api/verificar-distancia/', views.verificar_distancia_instructor, name='verificar_distancia'),
    path('api/listar-municipios/', views.listar_municipios_api, name='listar_municipios_api'),
    path('herramientas/actualizar-coordenadas/', views.actualizar_coordenadas_template, name='actualizar_coordenadas_template'),
    path('api/verificar-distancia/', views.verificar_distancia_api, name='verificar_distancia_api'),
    
    # APIs para fichas
    path('api/get-ficha-completa/', views.get_ficha_completa_api, name='get_ficha_completa_api'),
    path('api/crear-ambiente/', views.crear_ambiente_api, name='crear_ambiente_api'),
    path('api/get-resultados-por-ficha/', views.get_resultados_por_ficha, name='get_resultados_por_ficha'),
    
    # API para programas de formación (searchable select)
    path('api/programas-formacion/', views.get_programas_formacion_api, name='get_programas_formacion'),
    path('api/verificar-ficha/<int:codigo_ficha>/', views.verificar_ficha_api, name='verificar_ficha_api'),
    path('api/municipios/', views.get_municipios_api, name='get_municipios'),
    path('api/ambientes/', views.get_ambientes_api, name='get_ambientes'),
    path('api/fichas-programacion/', views.get_fichas_programacion_api, name='get_fichas_programacion'),


]