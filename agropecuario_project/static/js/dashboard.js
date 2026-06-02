document.addEventListener('DOMContentLoaded', function() {
    const btnCopiar = document.getElementById('btn-copiar-acta');
    if (!btnCopiar) return;

    btnCopiar.addEventListener('click', function() {
        // Construir el texto del acta línea a línea con los datos del template
        const lineas = [];

        lineas.push('SERVICIO NACIONAL DE APRENDIZAJE');
        lineas.push('CENTRO AGROPECUARIO');
        lineas.push('ACTA DE ACTIVIDADES DESARROLLADAS');
        lineas.push('');
        lineas.push('Instructor: {{ user.nombre }}');
        lineas.push('Documento: {{ user.numero_documento }}');
        lineas.push('Fecha de emisión: {% now "d/m/Y H:i" %}');
        lineas.push('');
        lineas.push('Desarrollé las actividades de formación profesional integral en los programas de formación Titulada o Complementaria de acuerdo con la programación asignada en la siguiente ficha de caracterización:');
        lineas.push('');

        {% for actividad in actividades_por_ficha %}
        lineas.push('a) Ficha No: {{ actividad.ficha.codigo_ficha|default:actividad.ficha.id_ficha }}');
        lineas.push('   Programa: {{ actividad.programa.nombre_programa }}');
        lineas.push('b) Fecha de inicio: {{ actividad.fecha_inicio|date:"d/m/Y" }} | Fecha fin: {{ actividad.fecha_fin|date:"d/m/Y"|default:"En curso" }}');
        lineas.push('c) Aprendices matriculados: {{ actividad.aprendices_matriculados|default:"-" }} | Aprendices en Formación: {{ actividad.aprendices_formacion|default:"-" }}');
        {% for competencia in actividad.competencias.values %}
        lineas.push('d) Competencias: {{ competencia.codigo }} - {{ competencia.nombre }}');
        lineas.push('e) Resultados de aprendizaje:');
        {% for resultado in competencia.resultados.values %}
        lineas.push('   • {{ resultado.nombre }}');
        {% endfor %}
        lineas.push('f) Horas ejecutadas: {{ competencia.horas }} horas');
        {% endfor %}
        lineas.push('Total horas ejecutadas en ficha {{ actividad.ficha.codigo_ficha|default:actividad.ficha.id_ficha }}: {{ actividad.total_horas }} horas');
        lineas.push('─────────────────────────────────────────');
        {% empty %}
        lineas.push('No hay actividades de formación registradas');
        {% endfor %}

        lineas.push('');
        lineas.push('Total horas ejecutadas (formación): {{ total_horas_formacion|default:0 }} horas');
        lineas.push('');

        {% if radicados_aprobados %}
        lineas.push('ACTIVIDADES ADICIONALES (Radicados):');
        {% for rad in radicados_aprobados %}
        lineas.push('  Actividad: {{ rad.nombre_radicado }}');
        lineas.push('  Ficha: {% if rad.ficha %}{{ rad.ficha.codigo_ficha|default:rad.ficha.id_ficha }}{% else %}No aplica{% endif %}');
        lineas.push('  Fechas: {{ rad.fecha_inicio|date:"d/m/Y" }} - {{ rad.fecha_fin|date:"d/m/Y" }}');
        lineas.push('  Horas: {{ rad.total_horas }} horas');
        lineas.push('');
        {% endfor %}
        lineas.push('Total horas actividades adicionales: {{ total_horas_radicados|default:0 }} horas');
        lineas.push('');
        {% endif %}

        lineas.push('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
        lineas.push('Total horas Formación:               {{ total_horas_formacion|default:0 }} horas');
        lineas.push('Total horas Actividades Adicionales: {{ total_horas_radicados|default:0 }} horas');
        lineas.push('TOTAL HORAS EJECUTADAS:              {{ total_horas_general|default:0 }} horas');
        lineas.push('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
        lineas.push('');
        lineas.push('📊 Resumen Anual {{ año_actual }}');
        lineas.push('   Meta anual: 1680 horas');

        lineas.push('   Horas acumuladas:  {{ horas_acumuladas_anio|default:0 }} horas ({{ porcentaje_anio|default:0 }}%)');
        lineas.push('');
        lineas.push('Generado el {% now "d/m/Y" %} a las {% now "H:i" %} | Sistema de Gestión Agropecuario SENA');

        const texto = lineas.join('\n');

        navigator.clipboard.writeText(texto).then(function() {
            const original = btnCopiar.innerHTML;
            btnCopiar.innerHTML = '<i class="fas fa-check me-1"></i>¡Copiado!';
            btnCopiar.classList.replace('btn-light', 'btn-success');
            setTimeout(function() {
                btnCopiar.innerHTML = original;
                btnCopiar.classList.replace('btn-success', 'btn-light');
            }, 2500);
        }).catch(function() {
            alert('No se pudo copiar. Intenta con Ctrl+A y Ctrl+C sobre el acta.');
        });
    });
});