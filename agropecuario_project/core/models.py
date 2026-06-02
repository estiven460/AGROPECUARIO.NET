from django.db import models
from datetime import timedelta
from django.utils import timezone  # <-- ESTO ES LO CORRECTO

# roles
class Rol(models.Model):
    id_rol = models.AutoField(primary_key=True, db_column='id_rol')
    nombre_rol = models.CharField(max_length=50, unique=True)
    
    class Meta:
        db_table = 'roles'
        managed = False
    
    def __str__(self):
        return self.nombre_rol 
    

# equipo ejecutor
class EquipoEjecutor(models.Model):
    id_equipo = models.AutoField(primary_key=True, db_column='id_equipo')
    nombre_equipo = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    activo = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'equipos_ejecutores'
        managed = False
    
    def __str__(self):
        return self.nombre_equipo

# programa de formacion
class ProgramaFormacion(models.Model):
    TIPO_CHOICES = [
        ('Técnico', 'Técnico'),
        ('Tecnólogo', 'Tecnólogo'),
        ('Complementario', 'Complementario'),
    ]
    
    id_programa = models.AutoField(primary_key=True, db_column='id_programa')
    codigo_programa = models.CharField(max_length=20, unique=True)
    nombre_programa = models.CharField(max_length=200)
    version = models.CharField(max_length=10)
    tipo = models.CharField(max_length=15, choices=TIPO_CHOICES)
    total_horas = models.IntegerField()
    
    class Meta:
        db_table = 'programas_formacion'
        managed = False
    
    def __str__(self):
        return f"{self.codigo_programa} - {self.nombre_programa}"

# COMPETENCIAS
class Competencia(models.Model):
    TIPO_CHOICES = [
        ('Técnico', 'Técnico'),
        ('Transversal', 'Transversal'),
    ]
    
    id_competencia = models.AutoField(primary_key=True, db_column='id_competencia')
    codigo_competencia = models.CharField(max_length=20)
    nombre_competencia = models.CharField(max_length=300)
    tipo = models.CharField(max_length=15, choices=TIPO_CHOICES)
    activa = models.BooleanField(default=True)
    programa = models.ForeignKey('ProgramaFormacion', on_delete=models.PROTECT,
                                  db_column='id_programa', null=True, blank=True)
    
    
    class Meta:
        db_table = 'competencias'
        managed = False
    
    def __str__(self):
        return f"{self.codigo_competencia} - {self.nombre_competencia[:50]}"

# Tabla intermedia: Competencias por Programa
class CompetenciaPorPrograma(models.Model):
    id = models.AutoField(primary_key=True, db_column='id')
    programa = models.ForeignKey('ProgramaFormacion', on_delete=models.PROTECT, 
                                 db_column='id_programa')
    competencia = models.ForeignKey('Competencia', on_delete=models.PROTECT,
                                   db_column='id_competencia')
    horas_totales = models.IntegerField()
    

    
    class Meta:
        db_table = 'competencias_por_programa'
        managed = False
        unique_together = ['programa', 'competencia']
    
    def __str__(self):
        return f"{self.programa.nombre_programa} - {self.competencia.codigo_competencia}"

# RESULTADOS DE APRENDIZAJE
class ResultadoAprendizaje(models.Model):
    id_resultado = models.AutoField(primary_key=True, db_column='id_resultado')
    competencia_programa = models.ForeignKey('CompetenciaPorPrograma', on_delete=models.CASCADE,
                                           db_column='id_competencia_programa', 
                                           related_name='resultados')
    nombre_resultado = models.CharField(max_length=400)
    horas_estimadas = models.IntegerField()
    orden = models.IntegerField(default=1)
    
    class Meta:
        db_table = 'resultados_aprendizaje'
        managed = False
        ordering = ['orden']
    
    def __str__(self):
        return f"{self.nombre_resultado[:50]}"

# MUNICIPIOS DEL CAUCA
# En models.py - Asegúrate que Municipio tenga latitud y longitud

class Municipio(models.Model):
    ZONA_CHOICES = [
        ('Norte', 'Norte'),
        ('Centro', 'Centro'),
        ('Sur', 'Sur'),
        ('Oriente', 'Oriente'),
        ('Occidente', 'Occidente'),
    ]
    
    id_municipio = models.AutoField(primary_key=True, db_column='id_municipio')
    nombre_municipio = models.CharField(max_length=100)
    latitud = models.DecimalField(max_digits=10, decimal_places=8, blank=True, null=True)
    longitud = models.DecimalField(max_digits=11, decimal_places=8, blank=True, null=True)
    zona = models.CharField(max_length=10, choices=ZONA_CHOICES, blank=True, null=True)
    activo = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'municipios'
        managed = False
        ordering = ['nombre_municipio']
    
    def __str__(self):
        return self.nombre_municipio
    
    def get_coordenadas(self):
        """Retorna tupla (latitud, longitud)"""
        if self.latitud and self.longitud:
            return (float(self.latitud), float(self.longitud))
        return None


class Radicado(models.Model):
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('aprobado_dinamizador', 'Aprobado por Dinamizador'),
        ('aprobado_coordinador', 'Aprobado por Coordinador'),
        ('rechazado', 'Rechazado'),
    ]
    
    id_radicado = models.AutoField(primary_key=True, db_column='id_radicado')
    numero_radicado = models.CharField(max_length=50)
    nombre_radicado = models.CharField(max_length=200)
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    empresa = models.CharField(max_length=200, blank=True, null=True)
    representante_empresa = models.CharField(max_length=200, blank=True, null=True, db_column='representante_empresa')
    telefono_empresa = models.CharField(max_length=20, blank=True, null=True, db_column='telefono_empresa')
    tema_asesoria = models.TextField(blank=True, null=True)
    lugar = models.CharField(max_length=200, blank=True, null=True)
    horario_desde = models.TimeField()
    horario_hasta = models.TimeField()
    horas_por_dia = models.IntegerField()
    dias_seleccionados = models.CharField(max_length=50, blank=True, null=True)
    total_dias = models.IntegerField()
    total_horas = models.IntegerField()
    
    # Relaciones
    instructor = models.ForeignKey('Usuario', on_delete=models.PROTECT, 
                                   db_column='id_instructor', 
                                   related_name='radicados_instructor')
    ficha = models.ForeignKey('Ficha', on_delete=models.SET_NULL, 
                              blank=True, null=True, db_column='id_ficha')
    
    
    # Estados y aprobaciones
    estado = models.CharField(max_length=25, choices=ESTADO_CHOICES, default='pendiente')
    aprobado_por = models.ForeignKey('Usuario', on_delete=models.SET_NULL,
                                     blank=True, null=True, db_column='aprobado_por',
                                     related_name='radicados_aprobados')
    fecha_aprobacion = models.DateTimeField(blank=True, null=True)
    
    # Archivo soporte
    archivo_pdf = models.CharField(max_length=255, blank=True, null=True)
    fecha_carga_archivo = models.DateTimeField(blank=True, null=True)
    
    # Auditoría
    creado_por = models.ForeignKey('Usuario', on_delete=models.PROTECT,
                                   db_column='creado_por', 
                                   related_name='radicados_creados_por')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'radicados'
        managed = False
    
    def __str__(self):
        return f"{self.numero_radicado} - {self.nombre_radicado}"
    
    def puede_aprobar_dinamizador(self, usuario):
        """Verifica si el dinamizador puede aprobar este radicado"""
        if not self.instructor.dinamizador:
            return False
        return (self.estado == 'pendiente' and 
                usuario.rol.nombre_rol == 'dinamizador' and
                usuario.id_usuario == self.instructor.dinamizador.id_usuario)
    
    def puede_aprobar_coordinador(self, usuario):
        """Verifica si el coordinador puede aprobar este radicado"""
        if not self.instructor.dinamizador or not self.instructor.dinamizador.coordinador:
            return False
        return (self.estado == 'pendiente' and 
                usuario.rol.nombre_rol == 'coordinador' and
                usuario.id_usuario == self.instructor.dinamizador.coordinador.id_usuario)
    
    def aprobar(self, usuario):
        """Aprueba el radicado (dinamizador o coordinador)"""
        if usuario.rol.nombre_rol == 'dinamizador':
            self.estado = 'aprobado_dinamizador'
        elif usuario.rol.nombre_rol == 'coordinador':
            self.estado = 'aprobado_coordinador'
        self.aprobado_por = usuario
        self.fecha_aprobacion = timezone.now()
        self.save()
    
    def puede_ver_pdf(self, usuario):
        """Verifica si el usuario puede ver el PDF del radicado"""
        # El instructor siempre puede ver su propio PDF
        if usuario.id_usuario == self.instructor.id_usuario:
            return True
        
        # El dinamizador puede ver si él aprobó
        if usuario.rol.nombre_rol == 'dinamizador':
            return (self.estado == 'aprobado_dinamizador' and 
                    usuario.id_usuario == self.aprobado_por.id_usuario)
        
        # El coordinador puede ver si él aprobó
        if usuario.rol.nombre_rol == 'coordinador':
            return (self.estado == 'aprobado_coordinador' and 
                    usuario.id_usuario == self.aprobado_por.id_usuario)
        
        return False


# ===========================================
# HORA RADICADO - Después de Radicado
# ===========================================
class HoraRadicado(models.Model):
    id_hora = models.AutoField(primary_key=True, db_column='id_hora')
    instructor = models.ForeignKey('Usuario', on_delete=models.PROTECT, db_column='id_instructor')
    radicado = models.ForeignKey('Radicado', on_delete=models.PROTECT, db_column='id_radicado')
    horas = models.IntegerField()
    mes = models.IntegerField()
    año = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'horas_radicados'
        managed = False
    
    def __str__(self):
        return f"{self.instructor.nombre} - {self.horas}h ({self.mes}/{self.año})"


class HoraRadicado(models.Model):
    id_hora = models.AutoField(primary_key=True, db_column='id_hora')
    instructor = models.ForeignKey('Usuario', on_delete=models.PROTECT, db_column='id_instructor')
    radicado = models.ForeignKey('Radicado', on_delete=models.PROTECT, db_column='id_radicado')
    horas = models.IntegerField()
    mes = models.IntegerField()
    año = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'horas_radicados'
        managed = False
    
    def __str__(self):
        return f"{self.instructor.nombre} - {self.horas}h ({self.mes}/{self.año})"

        
# HORARIOS
class Horario(models.Model):
    JORNADA_CHOICES = [
        ('Mañana', 'Mañana'),
        ('Tarde', 'Tarde'),
        ('Noche', 'Noche'),
    ]
    
    id_horario = models.AutoField(primary_key=True, db_column='id_horario')
    jornada = models.CharField(max_length=10, choices=JORNADA_CHOICES)
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    descripcion = models.CharField(max_length=50, blank=True, null=True)
    activo = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'horarios'
        managed = False
        ordering = ['hora_inicio']
    
    def __str__(self):
        return f"{self.jornada} - {self.descripcion or f'{self.hora_inicio.strftime('%H:%M')} a {self.hora_fin.strftime('%H:%M')}'}"

# FICHAS - VERSIÓN ACTUALIZADA COMPLETA
class Ficha(models.Model):
    id_ficha = models.IntegerField(primary_key=True, db_column='id_ficha')
    programa_formacion = models.ForeignKey('ProgramaFormacion', on_delete=models.PROTECT,
                                          db_column='id_programa_formacion')
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField(blank=True, null=True)
    
    # NUEVO: Relación con horario (reemplaza a jornada)
    horario = models.ForeignKey('Horario', on_delete=models.SET_NULL,
                               blank=True, null=True, db_column='id_horario',
                               related_name='fichas_horario')
    
    # CAMPOS DE UBICACIÓN
    lugar = models.CharField(max_length=200, blank=True, null=True, 
                             help_text="Lugar específico (dirección, salón, etc.)")
    municipio = models.ForeignKey('Municipio', on_delete=models.SET_NULL,
                                 blank=True, null=True, db_column='id_municipio',
                                 related_name='fichas_municipio')
    
    # OTROS CAMPOS
    dinamizador = models.ForeignKey('Usuario', on_delete=models.SET_NULL,
                                   blank=True, null=True, db_column='id_dinamizador',
                                   related_name='fichas_a_cargo',
                                   limit_choices_to={'rol__nombre_rol': 'dinamizador'})
    ambiente = models.ForeignKey('Ambiente', on_delete=models.SET_NULL,
                                blank=True, null=True, db_column='id_ambiente')
    nombre_vocero = models.CharField(max_length=100, blank=True, null=True,
                                    help_text="Nombre del vocero de la ficha")
    telefono_vocero = models.CharField(max_length=20, blank=True, null=True,
                                      help_text="Teléfono del vocero de la ficha")
    
    activa = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'fichas'
        managed = False
        indexes = [
            models.Index(fields=['horario'], name='idx_ficha_horario'),
            models.Index(fields=['municipio'], name='idx_ficha_municipio'),
            models.Index(fields=['programa_formacion'], name='idx_ficha_programa'),
            models.Index(fields=['dinamizador'], name='idx_ficha_dinamizador'),
        ]
    
    def __str__(self):
        ubicacion = f" - {self.municipio.nombre_municipio}" if self.municipio else ""
        horario_info = f" - {self.horario.jornada}" if self.horario else ""
        codigo = self.codigo_ficha or str(self.id_ficha)
        return f"Ficha {codigo}{ubicacion}{horario_info}"
    
    def get_horario_completo(self):
        """Devuelve el horario completo como string"""
        if self.horario:
            return f"{self.horario.jornada} ({self.horario.descripcion})"
        return "Sin horario"


# AMBIENTES
class Ambiente(models.Model):
    TIPO_CHOICES = [
        ('Aula', 'Aula'),
        ('Laboratorio', 'Laboratorio'),
        ('Campo', 'Campo'),
        ('Virtual', 'Virtual'),
    ]
    
    id_ambiente = models.AutoField(primary_key=True, db_column='id_ambiente')
    nombre_ambiente = models.CharField(max_length=100)
    activo = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'ambientes'
        managed = False
    
    def __str__(self):
        return self.nombre_ambiente

# USUARIOS
class Usuario(models.Model):
    TIPO_VINCULACION_CHOICES = [
        ('Contrato', 'Contrato'),
        ('Planta', 'Planta'),
    ]
    
    id_usuario = models.AutoField(primary_key=True, db_column='id_usuario')
    nombre = models.CharField(max_length=100)
    numero_documento = models.CharField(max_length=20)
    email = models.EmailField(max_length=150, unique=True)
    password_hash = models.CharField(max_length=255)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    
    rol = models.ForeignKey('Rol', on_delete=models.PROTECT, db_column='id_rol')
    tipo_vinculacion = models.CharField(max_length=10, choices=TIPO_VINCULACION_CHOICES, default='Contrato', blank=True, null=True)
    equipo = models.ForeignKey('EquipoEjecutor', on_delete=models.SET_NULL, 
                              blank=True, null=True, db_column='id_equipo')
    
    coordinador = models.ForeignKey('self', on_delete=models.SET_NULL, 
                                   blank=True, null=True, db_column='id_coordinador',
                                   related_name='instructores_coordinados')
    dinamizador = models.ForeignKey('self', on_delete=models.SET_NULL,
                                   blank=True, null=True, db_column='id_dinamizador',
                                   related_name='instructores_a_cargo')
    
    activo = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'usuarios'
        managed = False
    
    def __str__(self):
        return f"{self.nombre} ({self.email})"
    
    def get_meta_horas(self):
        """Retorna la meta de horas según el tipo de vinculación"""
        if self.tipo_vinculacion == 'Planta':
            return {'minima': 100, 'maxima': 120}  # Planta: 100-120 horas
        else:
            return {'minima': 140, 'maxima': 180}  # Contrato: 140-180 horas



        
# PROGRAMACIÓN SEMANAL
class ProgramacionSemanal(models.Model):
    DIAS_CHOICES = [
        ('LUN', 'Lunes'),
        ('MAR', 'Martes'),
        ('MIE', 'Miércoles'),
        ('JUE', 'Jueves'),
        ('VIE', 'Viernes'),
        ('SAB', 'Sábado'),
    ]
    
    id_programacion = models.AutoField(primary_key=True, db_column='id_programacion')
    ficha = models.ForeignKey('Ficha', on_delete=models.PROTECT, db_column='id_ficha')
    instructor = models.ForeignKey('Usuario', on_delete=models.PROTECT, 
                                  db_column='id_instructor', related_name='programaciones')
    resultado = models.ForeignKey('ResultadoAprendizaje', on_delete=models.PROTECT,
                                 db_column='id_resultado')
    ambiente = models.ForeignKey('Ambiente', on_delete=models.PROTECT, db_column='id_ambiente')
    
    año = models.IntegerField(db_column='año')
    fecha_inicio_semana = models.DateField(help_text="Lunes de la semana de referencia")
    fecha_fin_semana = models.DateField(help_text="Día final de la programación")
    
    # NUEVO: Almacenar los días seleccionados como texto separado por comas
    dias_seleccionados = models.CharField(max_length=50, blank=True, 
                                         help_text="Días seleccionados: LUN,MAR,MIE,JUE,VIE,SAB")
    
    horas_programadas = models.IntegerField()
    hora_desde = models.TimeField(blank=True, null=True, help_text="Hora de inicio de la jornada")
    hora_hasta = models.TimeField(blank=True, null=True, help_text="Hora de fin de la jornada")
    
    
    creado_por = models.ForeignKey('Usuario', on_delete=models.PROTECT,
                                  db_column='creado_por', related_name='programaciones_creadas')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'programacion_semanal'
        managed = False
        indexes = [
            models.Index(fields=['ficha', 'año'], name='idx_ps_ficha_año'),
            models.Index(fields=['instructor'], name='idx_ps_instructor'),
            models.Index(fields=['ambiente', 'año'], name='idx_ps_ambiente_año'),
        ]
    
    def __str__(self):
        return f"Ficha {self.ficha_id} - Semana {self.fecha_inicio_semana}"
    
    def get_dias_list(self):
        """Retorna lista de días seleccionados"""
        if not self.dias_seleccionados:
            return []
        return self.dias_seleccionados.split(',')
    
    def get_dias_nombres(self):
        """Retorna nombres completos de los días seleccionados"""
        dias_map = dict(self.DIAS_CHOICES)
        return [dias_map.get(d, d) for d in self.get_dias_list()]
    
    def get_fechas_programadas(self):
        """Retorna las fechas concretas de cada día programado"""
        from datetime import timedelta
        
        if not self.dias_seleccionados:
            return []
        
        dias_map = {
            'LUN': 0, 'MAR': 1, 'MIE': 2, 'JUE': 3, 'VIE': 4, 'SAB': 5, 'DOM': 6
        }
        
        fechas = []
        dias_list = self.get_dias_list()
        
        fecha_base = self.fecha_inicio_semana
        dia_semana_base = fecha_base.weekday()
        
        print(f"🔍 Debug: fecha_base={fecha_base}, dia_semana_base={dia_semana_base}, dias_list={dias_list}")
        
        for dia in dias_list:
            if dia in dias_map:
                offset_deseado = dias_map[dia]
                offset_relativo = (offset_deseado - dia_semana_base + 7) % 7
                fecha = fecha_base + timedelta(days=offset_relativo)
                fechas.append(fecha)
                print(f"   - {dia} → offset_relativo={offset_relativo} → fecha={fecha}")
        
        return sorted(fechas)

    def es_creada_por_transversal(self):
        if not self.creado_por:
            return False
        equipos_transversales = [2, 3]  # TRANSVERSAL y Bilingüismo
        return self.creado_por.equipo_id in equipos_transversales if self.creado_por.equipo_id else False


    def get_rango_fechas(self):
        """Retorna el rango de fechas como string"""
        fechas = self.get_fechas_programadas()
        if not fechas:
            return f"Semana del {self.fecha_inicio_semana.strftime('%d/%m/%Y')}"
        if len(fechas) == 1:
            return fechas[0].strftime('%d/%m/%Y')
        return f"{fechas[0].strftime('%d/%m/%Y')} al {fechas[-1].strftime('%d/%m/%Y')}"


    def get_horas_totales_programadas(self):
        """Calcula horas totales = horas_por_dia * cantidad_dias"""
        if not self.hora_desde or not self.hora_hasta:
            return self.horas_programadas
        
        # Calcular horas por día
        minutos_desde = self.hora_desde.hour * 60 + self.hora_desde.minute
        minutos_hasta = self.hora_hasta.hour * 60 + self.hora_hasta.minute
        horas_por_dia = (minutos_hasta - minutos_desde) / 60
        
        # Calcular cantidad de días
        dias = len(self.get_dias_list()) if self.dias_seleccionados else 1
        
        return horas_por_dia * dias


    
    def get_horas_por_dia(self):
        """Calcula las horas por día según la jornada"""
        if not self.hora_desde or not self.hora_hasta:
            return self.horas_programadas
        
        # Usar la función de utilidad
        from .views import calcular_horas_por_jornada
        return calcular_horas_por_jornada(
            self.ficha.horario.jornada if self.ficha and self.ficha.horario else None,
            self.hora_desde,
            self.hora_hasta
        )
    
    def get_horas_totales(self):
        """Calcula horas totales de la programación (horas por día * días)"""
        horas_por_dia = self.get_horas_por_dia()
        dias = len(self.get_dias_list()) if self.dias_seleccionados else 1
        return horas_por_dia * dias