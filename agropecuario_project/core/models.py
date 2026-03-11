from django.db import models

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


# FICHAS - SIN numero_ficha
class Ficha(models.Model):
    JORNADA_CHOICES = [
        ('Mañana', 'Mañana'),
        ('Tarde', 'Tarde'),
        ('Noche', 'Noche'),
        ('Fines de semana', 'Fines de semana'),
    ]
    
    id_ficha = models.AutoField(primary_key=True, db_column='id_ficha')
    programa_formacion = models.ForeignKey('ProgramaFormacion', on_delete=models.PROTECT,
                                          db_column='id_programa_formacion')
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField(blank=True, null=True)
    jornada = models.CharField(max_length=15, choices=JORNADA_CHOICES)
    activa = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'fichas'
        managed = False
    
    def __str__(self):
        return f"Ficha {self.id_ficha}"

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
    tipo_ambiente = models.CharField(max_length=15, choices=TIPO_CHOICES)
    capacidad = models.IntegerField()
    activo = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'ambientes'
        managed = False
    
    def __str__(self):
        return self.nombre_ambiente

# USUARIOS
class Usuario(models.Model):
    id_usuario = models.AutoField(primary_key=True, db_column='id_usuario')
    nombre = models.CharField(max_length=100)
    numero_documento = models.CharField(max_length=20)
    email = models.EmailField(max_length=150, unique=True)  # Es UNIQUE en la BD
    password_hash = models.CharField(max_length=255)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    
    rol = models.ForeignKey('Rol', on_delete=models.PROTECT, db_column='id_rol')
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
        managed = False  # No modificar la tabla existente
        # NOTA: No podemos usar unique_together porque la BD tiene UNIQUE en email
    
    def __str__(self):
        return f"{self.nombre} ({self.email})"

# PROGRAMACIÓN SEMANAL
class ProgramacionSemanal(models.Model):
    id_programacion = models.AutoField(primary_key=True, db_column='id_programacion')
    ficha = models.ForeignKey('Ficha', on_delete=models.PROTECT, db_column='id_ficha')
    instructor = models.ForeignKey('Usuario', on_delete=models.PROTECT, 
                                  db_column='id_instructor', related_name='programaciones')
    resultado = models.ForeignKey('ResultadoAprendizaje', on_delete=models.PROTECT,
                                 db_column='id_resultado')
    ambiente = models.ForeignKey('Ambiente', on_delete=models.PROTECT, db_column='id_ambiente')
    
    año = models.IntegerField(db_column='año')
    fecha_inicio_semana = models.DateField()
    fecha_fin_semana = models.DateField()
    horas_programadas = models.IntegerField()
    observaciones = models.TextField(blank=True, null=True)
    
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