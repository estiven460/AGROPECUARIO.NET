document.addEventListener('DOMContentLoaded', function() {
    // ===========================================
    // ELEMENTOS DEL DOM
    // ===========================================
    const fichaSelect = document.getElementById('ficha-select');
    const competenciaSelect = document.getElementById('competencia-select');
    const resultadoSelect = document.getElementById('resultado-select');
    const instructorSelect = document.getElementById('instructor-select');
    const fechaInicio = document.getElementById('fecha-inicio');
    const fechaFin = document.getElementById('fecha-fin');
    const horaDesde = document.getElementById('hora-desde');
    const horaHasta = document.getElementById('hora-hasta');
    const totalHoras = document.getElementById('total-horas');
    const rangoHoras = document.getElementById('rango-horas');
    const rangoTexto = document.getElementById('rango-texto');
    const horasHidden = document.getElementById('horas-hidden');
    const lunesAviso = document.getElementById('lunes-aviso');
    const semanaInfo = document.getElementById('semana-texto');
    const semanaVisual = document.getElementById('semana-visual');
    const semanaDias = document.getElementById('semana-dias');
    const fichaDetalle = document.getElementById('ficha-detalle');
    
    // Elementos de detalle de ficha
    const detalleMunicipio = document.getElementById('detalle-municipio');
    const detalleHorario = document.getElementById('detalle-horario');
    const detalleLugar = document.getElementById('detalle-lugar');
    const detalleDinamizador = document.getElementById('detalle-dinamizador');
    const detalleVocero = document.getElementById('detalle-vocero');
    const detalleTelefono = document.getElementById('detalle-telefono');

    // ===========================================
    // MANEJO DE DÍAS SELECCIONADOS Y CÁLCULO DE FECHAS
    // ===========================================
    const diasCheckboxes = document.querySelectorAll('#dias-semana input[type="checkbox"]');
    const diasInfo = document.getElementById('dias-seleccionados-info');
    const diasTexto = document.getElementById('dias-seleccionados-texto');
    const diasHidden = document.getElementById('dias-seleccionados-hidden');
    const resumenFechas = document.getElementById('resumen-fechas');
    const resumenTexto = document.getElementById('resumen-fechas-texto');

    const diasCheckboxMap = {
        'LUN': document.getElementById('dia-lun'),
        'MAR': document.getElementById('dia-mar'),
        'MIE': document.getElementById('dia-mie'),
        'JUE': document.getElementById('dia-jue'),
        'VIE': document.getElementById('dia-vie'),
        'SAB': document.getElementById('dia-sab')
    };

    const diaSemanaMap = {
        1: 'LUN',
        2: 'MAR',
        3: 'MIE',
        4: 'JUE',
        5: 'VIE',
        6: 'SAB'
    };

    const ordenDias = ['LUN', 'MAR', 'MIE', 'JUE', 'VIE', 'SAB'];

    function limpiarCheckboxesDias() {
        Object.values(diasCheckboxMap).forEach(checkbox => {
            if (checkbox) {
                checkbox.checked = false;
                checkbox.disabled = false;
                const label = checkbox.nextElementSibling;
                if (label) {
                    label.style.opacity = '1';
                    label.style.cursor = 'pointer';
                }
            }
        });
    }

    function actualizarHabilitacionDias(diaSeleccionado) {
        if (!diaSeleccionado) {
            Object.values(diasCheckboxMap).forEach(checkbox => {
                if (checkbox) {
                    checkbox.disabled = false;
                    const label = checkbox.nextElementSibling;
                    if (label) {
                        label.style.opacity = '1';
                        label.style.cursor = 'pointer';
                    }
                }
            });
            return;
        }

        const indiceSeleccionado = ordenDias.indexOf(diaSeleccionado);

        ordenDias.forEach((dia, indice) => {
            const checkbox = diasCheckboxMap[dia];
            if (checkbox) {
                const label = checkbox.nextElementSibling;
                if (indice < indiceSeleccionado) {
                    checkbox.disabled = true;
                    checkbox.checked = false;
                    if (label) {
                        label.style.opacity = '0.5';
                        label.style.cursor = 'not-allowed';
                    }
                } else {
                    checkbox.disabled = false;
                    if (label) {
                        label.style.opacity = '1';
                        label.style.cursor = 'pointer';
                    }
                }
            }
        });
    }

    function obtenerDiaSemana(fecha) {
        const diaNumero = fecha.getDay();
        return diaSemanaMap[diaNumero];
    }

    function mostrarAlertaAutocompletado(diaSeleccionado) {
        const nombresDiasCompletos = {
            'LUN': 'Lunes',
            'MAR': 'Martes',
            'MIE': 'Miércoles',
            'JUE': 'Jueves',
            'VIE': 'Viernes',
            'SAB': 'Sábado'
        };

        let alerta = document.getElementById('autocompletado-alerta');
        if (!alerta) {
            alerta = document.createElement('div');
            alerta.id = 'autocompletado-alerta';
            alerta.className = 'alert alert-success mt-2 py-2 small';
            if (resumenFechas && resumenFechas.parentNode) {
                resumenFechas.parentNode.insertBefore(alerta, resumenFechas.nextSibling);
            } else {
                document.body.appendChild(alerta);
            }
        }

        alerta.innerHTML = `<i class="fas fa-magic me-2"></i> ✨ Autocompletado: se ha marcado automáticamente ${nombresDiasCompletos[diaSeleccionado]} y los días anteriores han sido bloqueados.`;
        alerta.style.display = 'block';
        alerta.style.animation = 'fadeOut 3s forwards';

        setTimeout(() => {
            if (alerta) alerta.style.display = 'none';
        }, 3000);
    }

    function autocompletarDiasDesdeFecha() {
        const fechaValue = fechaInicio?.value;

        if (!fechaValue) {
            limpiarCheckboxesDias();
            actualizarHabilitacionDias(null);
            actualizarFechasProgramacion();
            if (semanaInfo) semanaInfo.innerHTML = 'Seleccione una fecha de inicio';
            return;
        }

        const fecha = new Date(fechaValue + 'T12:00:00');
        const diaSeleccionado = obtenerDiaSemana(fecha);

        if (!diaSeleccionado) {
            limpiarCheckboxesDias();
            actualizarHabilitacionDias(null);
            actualizarFechasProgramacion();
            if (semanaInfo) {
                semanaInfo.innerHTML = '<i class="fas fa-exclamation-triangle me-2"></i>⚠️ La fecha seleccionada es domingo. Por favor, selecciona un día diferente (lunes a sábado).';
            }
            return;
        }

        limpiarCheckboxesDias();

        const checkboxSeleccionado = diasCheckboxMap[diaSeleccionado];
        if (checkboxSeleccionado) {
            checkboxSeleccionado.checked = true;
            const label = checkboxSeleccionado.nextElementSibling;
            if (label) {
                label.classList.add('autocompletado');
                setTimeout(() => {
                    label.classList.remove('autocompletado');
                }, 500);
            }
        }

        actualizarHabilitacionDias(diaSeleccionado);
        actualizarFechasProgramacion();

        if (semanaInfo) {
            const nombresDias = {
                'LUN': 'lunes',
                'MAR': 'martes',
                'MIE': 'miércoles',
                'JUE': 'jueves',
                'VIE': 'viernes',
                'SAB': 'sábado'
            };
            semanaInfo.innerHTML = `<i class="fas fa-info-circle me-2"></i> 📅 La fecha inicio seleccionada es ${nombresDias[diaSeleccionado]}. Se ha marcado automáticamente y los días anteriores han sido bloqueados.`;
        }

        mostrarAlertaAutocompletado(diaSeleccionado);
    }

    const autocompletadoStyle = document.createElement('style');
    autocompletadoStyle.textContent = `
        .autocompletado {
            animation: autocompletarPulso 0.5s ease;
        }
        @keyframes autocompletarPulso {
            0% { transform: scale(1); background-color: transparent; }
            50% { transform: scale(1.05); background-color: #28a745; color: white; }
            100% { transform: scale(1); background-color: transparent; }
        }
        @keyframes fadeOut {
            0% { opacity: 1; }
            70% { opacity: 1; }
            100% { opacity: 0; display: none; }
        }
    `;
    document.head.appendChild(autocompletadoStyle);

    // Mapa de días a offset (basado en lunes como día 0)
    const diasOffset = {
        'LUN': 0, 'MAR': 1, 'MIE': 2, 'JUE': 3, 'VIE': 4, 'SAB': 5
    };
    
    // Nombres completos de días
    const diasNombres = {
        'LUN': 'Lunes', 'MAR': 'Martes', 'MIE': 'Miércoles',
        'JUE': 'Jueves', 'VIE': 'Viernes', 'SAB': 'Sábado'
    };
    
    function actualizarFechasProgramacion() {
        // ===========================================
        // PRIMERO: Guardar días seleccionados
        // ===========================================
        const seleccionados = [];
        diasCheckboxes.forEach(cb => {
            if (cb.checked) seleccionados.push(cb.value);
        });
        
        if (diasHidden) {
            diasHidden.value = seleccionados.join(',');
            console.log('📅 Días guardados en hidden:', diasHidden.value);
        }
        
        // Actualizar texto informativo
        if (seleccionados.length > 0 && diasInfo && diasTexto) {
            const nombresSel = seleccionados.map(d => diasNombres[d]).join(', ');
            diasTexto.textContent = `Días seleccionados: ${nombresSel}`;
            diasInfo.style.display = 'block';
        } else if (diasInfo) {
            diasInfo.style.display = 'none';
        }
        
        // ===========================================
        // SEGUNDO: Verificar si hay fecha de inicio
        // ===========================================
        const fechaInicioValor = fechaInicio?.value;
        
        if (!fechaInicioValor) {
            if (fechaFin) fechaFin.value = '';
            if (resumenFechas) resumenFechas.style.display = 'none';
            return;
        }
        
        if (seleccionados.length === 0) {
            if (fechaFin) fechaFin.value = '';
            if (resumenFechas) resumenFechas.style.display = 'none';
            return;
        }
        
        // ===========================================
        // TERCERO: Calcular las fechas reales según el día de inicio
        // ===========================================
        const fechaBase = new Date(fechaInicioValor + 'T12:00:00');
        const diaSemanaBase = fechaBase.getDay(); // 0=Domingo, 1=Lunes, 2=Martes...
        
        // Calcular los offsets relativos a la fecha de inicio
        const offsets = {
            'LUN': (1 - diaSemanaBase + 7) % 7,
            'MAR': (2 - diaSemanaBase + 7) % 7,
            'MIE': (3 - diaSemanaBase + 7) % 7,
            'JUE': (4 - diaSemanaBase + 7) % 7,
            'VIE': (5 - diaSemanaBase + 7) % 7,
            'SAB': (6 - diaSemanaBase + 7) % 7,
            'DOM': (0 - diaSemanaBase + 7) % 7
        };
        
        // Ordenar los días seleccionados según su offset
        const diasConOffset = seleccionados.map(dia => ({
            dia: dia,
            offset: offsets[dia]
        })).filter(item => item.offset !== undefined).sort((a, b) => a.offset - b.offset);
        
        // Generar las fechas reales
        const fechas = [];
        diasConOffset.forEach(item => {
            const fecha = new Date(fechaBase);
            fecha.setDate(fechaBase.getDate() + item.offset);
            fechas.push(fecha);
        });
        
        // Calcular fecha fin (última fecha programada)
        if (fechas.length > 0) {
            const ultimaFecha = fechas[fechas.length - 1];
            const añoFin = ultimaFecha.getFullYear();
            const mesFin = String(ultimaFecha.getMonth() + 1).padStart(2, '0');
            const diaFin = String(ultimaFecha.getDate()).padStart(2, '0');
            if (fechaFin) fechaFin.value = `${añoFin}-${mesFin}-${diaFin}`;
        }
        
        // Mostrar resumen de fechas
        if (resumenFechas && resumenTexto && fechas.length > 0) {
            if (fechas.length === 1) {
                const fechaStr = fechas[0].toLocaleDateString();
                const diaNombre = diasNombres[seleccionados[0]];
                resumenTexto.textContent = `${diaNombre} ${fechaStr}`;
            } else {
                const primeraFechaStr = fechas[0].toLocaleDateString();
                const ultimaFechaStr = fechas[fechas.length - 1].toLocaleDateString();
                const diasNombresSel = diasConOffset.map(d => diasNombres[d.dia]).join(', ');
                resumenTexto.textContent = `${diasNombresSel} (${primeraFechaStr} - ${ultimaFechaStr})`;
            }
            resumenFechas.style.display = 'block';
        }
        
        // Verificar si la fecha de inicio está entre los días seleccionados
        const diasSemana = ['DOM', 'LUN', 'MAR', 'MIE', 'JUE', 'VIE', 'SAB'];
        const diaSemanaBaseNombre = diasSemana[diaSemanaBase];
        const fechaInicioSeleccionada = seleccionados.includes(diaSemanaBaseNombre);
        
        // Mostrar o quitar advertencia
        const existingWarning = document.getElementById('fecha-inicio-advertencia');
        if (!fechaInicioSeleccionada && seleccionados.length > 0) {
            if (!existingWarning) {
                const warning = document.createElement('div');
                warning.id = 'fecha-inicio-advertencia';
                warning.className = 'alert alert-warning mt-2 py-1 small';
                warning.innerHTML = `<i class="fas fa-exclamation-triangle me-1"></i>
                    La fecha de inicio (${fechaBase.toLocaleDateString()}) es un día que no está seleccionado.
                    Los días seleccionados comenzarán a partir de esta fecha según el calendario.`;
                fechaInicio.parentNode.appendChild(warning);
            }
        } else if (existingWarning) {
            existingWarning.remove();
        }
    }

    // Evento de cambio en checkboxes
    diasCheckboxes.forEach(cb => {
        cb.addEventListener('change', function() {
            actualizarFechasProgramacion();
            if (fechaInicio?.value) {
                mostrarSemana(fechaInicio.value);
            }
        });
    });

    // ===========================================
    // SEARCHABLE SELECT — FICHA
    // ===========================================
    const fichaContainer = document.getElementById('ss-ficha');
    const fichaTrigger = document.getElementById('ss-ficha-trigger');
    const fichaList = document.getElementById('ss-ficha-body');
    const fichaSearch = document.getElementById('ss-ficha-search');
    const fichaHidden = document.getElementById('ficha-select-hidden');
    const fichaError = document.getElementById('ficha-error');
    let todasFichas = [];

    function cargarFichas(callback) {
        fichaList.innerHTML = '<div class="ss-loading"><span class="ss-spinner"></span> Cargando fichas...</div>';
        
        fetch('/api/fichas-programacion/')
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    todasFichas = data.fichas.map(f => ({
                        value: f.id,
                        label: `Ficha ${f.id} - ${f.programa}`,
                        searchText: `${f.id} ${f.programa} ${f.municipio}`,
                        programa: f.programa,
                        municipio: f.municipio,
                        horario: f.horario,
                        horario_jornada: f.horario_jornada,
                        horario_descripcion: f.horario_descripcion,
                        horario_desde: f.horario_desde,
                        horario_hasta: f.horario_hasta,
                        ambiente_id: f.ambiente_id,
                        ambiente_nombre: f.ambiente_nombre,
                        lugar: f.lugar,
                        dinamizador: f.dinamizador,
                        vocero: f.vocero,
                        telefono: f.telefono,
                        fecha_inicio: f.fecha_inicio
                    }));
                    renderFichas(todasFichas);
                    if (callback) callback();
                } else {
                    fichaList.innerHTML = '<p class="ss-empty">Error cargando fichas</p>';
                }
            })
            .catch(err => {
                console.error('Error:', err);
                fichaList.innerHTML = '<p class="ss-empty">Error de conexión</p>';
            });
    }

    function renderFichas(items) {
        if (!items || items.length === 0) {
            fichaList.innerHTML = '<p class="ss-empty">No se encontraron fichas</p>';
            return;
        }
        
        const ul = document.createElement('ul');
        ul.className = 'ss-list';
        
        items.forEach(ficha => {
            const li = document.createElement('li');
            li.innerHTML = `<strong>Ficha ${ficha.value}</strong><br>
                            <small class="text-muted">${ficha.programa || ''}</small>`;
            li.dataset.id = ficha.value;
            li.dataset.programa = ficha.programa;
            li.dataset.fechaInicio = ficha.fecha_inicio;
            li.dataset.horarioJornada = ficha.horario_jornada;
            li.dataset.horarioDescripcion = ficha.horario_descripcion;
            li.dataset.horarioDesde = ficha.horario_desde;
            li.dataset.horarioHasta = ficha.horario_hasta;
            li.dataset.ambienteId = ficha.ambiente_id;
            li.dataset.ambienteNombre = ficha.ambiente_nombre;
            li.dataset.municipioNombre = ficha.municipio;
            li.dataset.lugar = ficha.lugar;
            li.dataset.dinamizador = ficha.dinamizador;
            li.dataset.vocero = ficha.vocero;
            li.dataset.telefono = ficha.telefono;
            
            li.addEventListener('click', () => seleccionarFicha(ficha));
            ul.appendChild(li);
        });
        
        fichaList.innerHTML = '';
        fichaList.appendChild(ul);
    }

    function seleccionarFicha(ficha) {
        fichaHidden.value = ficha.value;
        fichaTrigger.querySelector('.ss-placeholder').textContent = `Ficha ${ficha.value} - ${ficha.programa}`;
        fichaTrigger.querySelector('.ss-placeholder').classList.add('selected-value');
        fichaError.style.display = 'none';
        fichaContainer.classList.remove('open');
        
        // Disparar eventos para cargar competencias y actualizar UI
        mostrarDetalleFichaConDatos(ficha);
        cargarCompetencias(ficha.value);
        setTimeout(autocompletarFechaYHorarioSegunFicha, 100);
        setTimeout(autocompletarAmbiente, 150);
    }

    function mostrarDetalleFichaConDatos(ficha) {
        if (!fichaDetalle) return;
        
        const municipio = ficha.municipio || 'No especificado';
        const horarioJornada = ficha.horario_jornada || '';
        const horarioDesc = ficha.horario_descripcion || '';
        const lugar = ficha.lugar || 'No especificado';
        const dinamizador = ficha.dinamizador || 'No asignado';
        const vocero = ficha.vocero || 'No asignado';
        const telefono = ficha.telefono || 'No registrado';
        
        if (detalleMunicipio) detalleMunicipio.textContent = municipio;
        if (detalleHorario) detalleHorario.textContent = horarioJornada ? `${horarioJornada} (${horarioDesc})` : 'No especificado';
        if (detalleLugar) detalleLugar.textContent = lugar;
        if (detalleDinamizador) detalleDinamizador.textContent = dinamizador;
        if (detalleVocero) detalleVocero.textContent = vocero;
        if (detalleTelefono) detalleTelefono.textContent = telefono;
        
        fichaDetalle.style.display = 'block';
        
        const horarioInfo = document.getElementById('horario-info');
        if (horarioInfo && horarioJornada) {
            horarioInfo.innerHTML = `
                <i class="fas fa-clock me-1"></i>
                <strong>Horario permitido:</strong> ${horarioJornada} (${horarioDesc})
            `;
            horarioInfo.style.display = 'block';
            actualizarOpcionesHoras(horarioJornada);
        } else if (horarioInfo) {
            horarioInfo.innerHTML = `<i class="fas fa-exclamation-triangle"></i> Esta ficha no tiene horario asignado.`;
            horarioInfo.style.display = 'block';
        }
    }

    function filtrarFichas() {
        const query = fichaSearch.value.trim().toLowerCase();
        if (!query) {
            renderFichas(todasFichas);
            return;
        }
        const filtered = todasFichas.filter(f => 
            String(f.value).includes(query) || 
            (f.programa && f.programa.toLowerCase().includes(query))
        );
        renderFichas(filtered);
    }

    if (fichaTrigger) {
        fichaTrigger.addEventListener('click', (e) => {
            e.stopPropagation();
            if (todasFichas.length === 0) cargarFichas();
            fichaContainer.classList.toggle('open');
            if (fichaContainer.classList.contains('open')) {
                setTimeout(() => fichaSearch.focus(), 50);
            }
        });
    }

    document.addEventListener('click', (e) => {
        if (fichaContainer && !fichaContainer.contains(e.target)) {
            fichaContainer.classList.remove('open');
        }
    });

    if (fichaSearch) {
        fichaSearch.addEventListener('input', filtrarFichas);
    }

    // ===========================================
    // FUNCIONES PARA CÁLCULO DE HORAS
    // ===========================================
    
    function calcularHoras() {
        if (!horaDesde?.value || !horaHasta?.value) {
            if (totalHoras) totalHoras.value = '0 horas';
            if (rangoHoras) rangoHoras.style.display = 'none';
            if (horasHidden) horasHidden.value = '';
            return;
        }
        
        const [hDesde, mDesde] = horaDesde.value.split(':').map(Number);
        const [hHasta, mHasta] = horaHasta.value.split(':').map(Number);
        
        const minutosDesde = hDesde * 60 + (mDesde || 0);
        const minutosHasta = hHasta * 60 + (mHasta || 0);
        
        if (minutosHasta <= minutosDesde) {
            if (totalHoras) totalHoras.value = 'Error: Hora hasta debe ser mayor';
            if (rangoHoras) rangoHoras.style.display = 'none';
            if (horasHidden) horasHidden.value = '';
            return;
        }
        
        const diffMinutos = minutosHasta - minutosDesde;
        const diffHoras = diffMinutos / 60;
        
        if (totalHoras) totalHoras.value = `${diffHoras.toFixed(1)} horas`;
        if (rangoTexto) rangoTexto.textContent = `${horaDesde.value} - ${horaHasta.value} (${diffHoras.toFixed(1)} h)`;
        if (rangoHoras) rangoHoras.style.display = 'block';
        if (horasHidden) horasHidden.value = diffHoras.toFixed(1);
    }
    
    if (horaDesde && horaHasta) {
        horaDesde.addEventListener('change', calcularHoras);
        horaHasta.addEventListener('change', calcularHoras);
    }
    
    // ===========================================
    // FUNCIONES PARA FECHAS
    // ===========================================
    
    function mostrarSemana(fechaInicioValor) {
        if (!fechaInicioValor || !semanaVisual || !semanaDias) {
            if (semanaVisual) semanaVisual.style.display = 'none';
            return;
        }
        
        const fechaBase = new Date(fechaInicioValor + 'T12:00:00');
        const nombresDias = ['Domingo', 'Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado'];
        const meses = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'];
        const codigosDias = ['DOM', 'LUN', 'MAR', 'MIE', 'JUE', 'VIE', 'SAB'];
        
        let html = '<div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap;">';
        
        for (let i = 0; i < 7; i++) {
            const fecha = new Date(fechaBase);
            fecha.setDate(fechaBase.getDate() + i);
            
            const diaMes = fecha.getDate();
            const mes = meses[fecha.getMonth()];
            const diaSemana = nombresDias[fecha.getDay()];
            const codigoDia = codigosDias[fecha.getDay()];
            
            const checkbox = document.getElementById(`dia-${codigoDia.toLowerCase()}`);
            const isSelected = checkbox ? checkbox.checked : false;
            
            let bgColor = '#f8f9fa';
            let textColor = '#333';
            let borderStyle = '';
            
            if (i === 0) {
                bgColor = '#28a745';
                textColor = 'white';
            } else if (isSelected) {
                bgColor = '#2e7d32';
                textColor = 'white';
                borderStyle = '2px solid #ffc107';
            } else if (i === 6) {
                bgColor = '#dc3545';
                textColor = 'white';
            }
            
            html += `
                <div style="text-align:center; flex:1; padding:8px; background:${bgColor}; color:${textColor}; border-radius:8px; margin:2px; ${borderStyle}">
                    <div style="font-weight:bold; font-size:0.85rem;">${diaSemana}</div>
                    <div style="font-size:0.75rem;">${diaMes} ${mes}</div>
                    ${i === 0 ? '<small style="font-size:0.6rem;">▼ Inicio</small>' : ''}
                    ${isSelected && i !== 0 ? '<small style="font-size:0.6rem;">✓ Prog.</small>' : ''}
                </div>
            `;
            
            if (i < 6) html += '<div style="color:#28a745; margin:0 2px;"><i class="fas fa-arrow-right"></i></div>';
        }
        
        html += '</div>';
        semanaDias.innerHTML = html;
        semanaVisual.style.display = 'block';
    }

    if (fechaInicio) {
        fechaInicio.addEventListener('change', function() {
            if (this.value) {
                autocompletarDiasDesdeFecha();
                const fecha = new Date(this.value + 'T12:00:00');
                mostrarSemana(this.value);
                if (semanaInfo) {
                    const dias = ['Domingo', 'Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado'];
                    const inicioNombre = dias[fecha.getDay()];
                    semanaInfo.innerHTML = `Programación que inicia el <strong>${fecha.toLocaleDateString()}</strong> (${inicioNombre})<br>
                                            <small class="text-muted">Selecciona los días de la semana que deseas programar</small>`;
                }
                actualizarFechasProgramacion();
            } else {
                limpiarCheckboxesDias();
                actualizarHabilitacionDias(null);
                if (fechaFin) fechaFin.value = '';
                if (semanaVisual) semanaVisual.style.display = 'none';
                if (semanaInfo) semanaInfo.innerHTML = 'Seleccione una fecha de inicio';
                if (resumenFechas) resumenFechas.style.display = 'none';
                if (diasInfo) diasInfo.style.display = 'none';
                if (diasHidden) diasHidden.value = '';
            }
        });
    }

    if (fechaInicio?.value) {
        autocompletarDiasDesdeFecha();
    }
    
    function actualizarOpcionesHoras(jornada) {
        const horaDesdeSelect = document.getElementById('hora-desde');
        const horaHastaSelect = document.getElementById('hora-hasta');
        
        if (!horaDesdeSelect || !horaHastaSelect) return;
        
        const rangos = {
            'Mañana': {
                opciones: ['07:00', '08:00', '09:00', '10:00', '11:00', '12:00', '13:00'],
                mensaje: 'La jornada de mañana permite horarios hasta las 13:00 (1:00 PM)'
            },
            'Tarde': {
                opciones: ['13:00', '14:00', '15:00', '16:00', '17:00', '18:00', '19:00'],
                mensaje: 'La jornada de tarde permite horarios desde las 13:00 hasta las 19:00'
            },
            'Noche': {
                opciones: ['19:00', '20:00', '21:00', '22:00'],
                mensaje: 'La jornada de noche permite horarios desde las 19:00 hasta las 22:00'
            }
        };
        
        const todasOpciones = ['07:00', '08:00', '09:00', '10:00', '11:00', '12:00', '13:00', '14:00', '15:00', '16:00', '17:00', '18:00', '19:00', '20:00', '21:00', '22:00'];
        
        todasOpciones.forEach(hora => {
            const optDesde = Array.from(horaDesdeSelect.options).find(opt => opt.value === hora);
            const optHasta = Array.from(horaHastaSelect.options).find(opt => opt.value === hora);
            if (optDesde) { optDesde.disabled = false; optDesde.title = ''; }
            if (optHasta) { optHasta.disabled = false; optHasta.title = ''; }
        });
        
        if (rangos[jornada]) {
            const opcionesPermitidas = rangos[jornada].opciones;
            
            todasOpciones.forEach(hora => {
                if (!opcionesPermitidas.includes(hora)) {
                    const optDesde = Array.from(horaDesdeSelect.options).find(opt => opt.value === hora);
                    const optHasta = Array.from(horaHastaSelect.options).find(opt => opt.value === hora);
                    if (optDesde) { optDesde.disabled = true; optDesde.title = `No permitido para jornada ${jornada}`; }
                    if (optHasta) { optHasta.disabled = true; optHasta.title = `No permitido para jornada ${jornada}`; }
                }
            });
            
            const rangoInfo = document.getElementById('rango-horas');
            if (rangoInfo) {
                const msgDiv = document.createElement('small');
                msgDiv.className = 'text-info d-block mt-1';
                msgDiv.innerHTML = `<i class="fas fa-info-circle"></i> ${rangos[jornada].mensaje}`;
                const oldMsg = rangoInfo.parentNode.querySelector('.text-info');
                if (oldMsg) oldMsg.remove();
                rangoInfo.parentNode.insertBefore(msgDiv, rangoInfo.nextSibling);
            }
            
            const horaDesdeActual = horaDesdeSelect.value;
            const horaHastaActual = horaHastaSelect.value;
            
            if (horaDesdeActual && !opcionesPermitidas.includes(horaDesdeActual)) {
                horaDesdeSelect.value = '';
                if (totalHoras) totalHoras.value = '0 horas';
                if (horasHidden) horasHidden.value = '';
            }
            if (horaHastaActual && !opcionesPermitidas.includes(horaHastaActual)) {
                horaHastaSelect.value = '';
                if (totalHoras) totalHoras.value = '0 horas';
                if (horasHidden) horasHidden.value = '';
            }
            calcularHoras();
        }
    }
    
    // ===========================================
    // VERIFICAR DISTANCIA ENTRE FICHA E INSTRUCTOR
    // ===========================================

    const alertaDistancia = document.getElementById('alerta-distancia');
    const distanciaMensaje = document.getElementById('distancia-mensaje');

    function verificarDistancia() {
        const fichaId = fichaHidden?.value;
        const instructorId = instructorSelect?.value;
        const fechaInicioVal = fechaInicio?.value;
        const horaDesdeVal = horaDesde?.value;
        const horaHastaVal = horaHasta?.value;
        const diasSeleccionados = diasHidden?.value || '';

        if (!fichaId || !instructorId) {
            if (alertaDistancia) alertaDistancia.style.display = 'none';
            const btnGuardar = document.querySelector('button[type="submit"]');
            if (btnGuardar) btnGuardar.disabled = false;
            return;
        }

        if (alertaDistancia) {
            distanciaMensaje.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i> Verificando distancia y disponibilidad...';
            alertaDistancia.style.display = 'block';
            alertaDistancia.className = 'mt-2 alert alert-info';
        }

        let url = `/api/verificar-distancia/?ficha_id=${fichaId}&instructor_id=${instructorId}`;
        if (fechaInicioVal) url += `&fecha_inicio=${fechaInicioVal}`;
        if (horaDesdeVal) url += `&hora_desde=${horaDesdeVal}`;
        if (horaHastaVal) url += `&hora_hasta=${horaHastaVal}`;
        if (diasSeleccionados) url += `&dias_seleccionados=${diasSeleccionados}`;

        fetch(url)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const btnGuardar = document.querySelector('button[type="submit"]');
                
                if (data.conflicto) {
                    alertaDistancia.className = 'mt-2 alert alert-danger';
                    distanciaMensaje.innerHTML = `<div>⛔ ${data.mensaje}</div>`;
                    alertaDistancia.style.display = 'block';
                    if (btnGuardar) {
                        btnGuardar.disabled = true;
                        btnGuardar.style.opacity = '0.5';
                    }
                } else if (data.distancia === null) {
                    alertaDistancia.style.display = 'none';
                    if (btnGuardar) btnGuardar.disabled = false;
                } else if (data.distancia > 60) {
                    alertaDistancia.className = 'mt-2 alert alert-danger';
                    distanciaMensaje.innerHTML = `<div>⚠️ DISTANCIA CRÍTICA: ${data.distancia} km</div>`;
                    alertaDistancia.style.display = 'block';
                    if (btnGuardar) btnGuardar.disabled = false;
                } else if (data.distancia <= 30) {
                    alertaDistancia.className = 'mt-2 alert alert-success';
                    distanciaMensaje.innerHTML = `<div>✅ Distancia aceptable: ${data.distancia} km</div>`;
                    alertaDistancia.style.display = 'block';
                    if (btnGuardar) btnGuardar.disabled = false;
                } else if (data.distancia <= 60) {
                    alertaDistancia.className = 'mt-2 alert alert-warning';
                    distanciaMensaje.innerHTML = `<div>⚠️ Distancia considerable: ${data.distancia} km</div>`;
                    alertaDistancia.style.display = 'block';
                    if (btnGuardar) btnGuardar.disabled = false;
                }
            }
        })
        .catch(error => {
            console.error("Error:", error);
            alertaDistancia.style.display = 'none';
            const btnGuardar = document.querySelector('button[type="submit"]');
            if (btnGuardar) btnGuardar.disabled = false;
        });
    }
   
    // ===========================================
    // FUNCIONES PARA FICHA Y COMPETENCIAS
    // ===========================================
    
    function mostrarDetalleFicha() {
        if (!fichaSelect || !fichaDetalle) return;
        
        const selectedOption = fichaSelect.options[fichaSelect.selectedIndex];
        
        if (!fichaSelect.value) {
            fichaDetalle.style.display = 'none';
            const horarioInfo = document.getElementById('horario-info');
            if (horarioInfo) horarioInfo.style.display = 'none';
            return;
        }
        
        const municipio = selectedOption?.dataset?.municipioNombre || 'No especificado';
        const horarioJornada = selectedOption?.dataset?.horarioJornada || '';
        const horarioDesc = selectedOption?.dataset?.horarioDescripcion || '';
        const lugar = selectedOption?.dataset?.lugar || 'No especificado';
        const dinamizador = selectedOption?.dataset?.dinamizador || 'No asignado';
        const vocero = selectedOption?.dataset?.vocero || 'No asignado';
        const telefono = selectedOption?.dataset?.telefono || 'No registrado';
        
        if (detalleMunicipio) detalleMunicipio.textContent = municipio;
        if (detalleHorario) detalleHorario.textContent = horarioJornada ? `${horarioJornada} (${horarioDesc})` : 'No especificado';
        if (detalleLugar) detalleLugar.textContent = lugar;
        if (detalleDinamizador) detalleDinamizador.textContent = dinamizador;
        if (detalleVocero) detalleVocero.textContent = vocero;
        if (detalleTelefono) detalleTelefono.textContent = telefono;
        
        fichaDetalle.style.display = 'block';
        
        const horarioInfo = document.getElementById('horario-info');
        if (horarioInfo && horarioJornada) {
            horarioInfo.innerHTML = `
                <i class="fas fa-clock me-1"></i>
                <strong>Horario permitido:</strong> ${horarioJornada} (${horarioDesc})
            `;
            horarioInfo.style.display = 'block';
            actualizarOpcionesHoras(horarioJornada);
        } else if (horarioInfo) {
            horarioInfo.innerHTML = `<i class="fas fa-exclamation-triangle"></i> Esta ficha no tiene horario asignado.`;
            horarioInfo.style.display = 'block';
        }
    }
    
    // SEARCHABLE SELECT para Competencia y Resultado
    function crearSS(ids) {
        const wrapper = document.getElementById(ids.wrapper);
        const trigger = document.getElementById(ids.trigger);
        const list = document.getElementById(ids.list);
        const search = document.getElementById(ids.search);
        const empty = document.getElementById(ids.empty);
        const hidden = document.getElementById(ids.hidden);
        
        if (!wrapper || !trigger || !list || !hidden) return null;
        
        let _items = [];
        let _selectedValue = '';
        
        trigger.addEventListener('click', function(e) {
            e.stopPropagation();
            if (wrapper.classList.contains('ss-disabled')) return;
            const abierto = wrapper.classList.toggle('open');
            if (abierto && search) { search.value = ''; search.focus(); _filtrar(''); }
        });
        
        document.addEventListener('click', function(e) {
            if (!wrapper.contains(e.target)) wrapper.classList.remove('open');
        });
        
        if (search) {
            search.addEventListener('input', function() { _filtrar(this.value); });
        }
        
        function _filtrar(q) {
            const txt = q.toLowerCase().trim();
            list.innerHTML = '';
            let count = 0;
            
            _items.forEach(function(item) {
                const haystack = (item.searchText || item.label).toLowerCase();
                if (txt && haystack.indexOf(txt) === -1) return;
                count++;
                
                const li = document.createElement('li');
                let html = item.label;
                if (txt) {
                    const labelLow = item.label.toLowerCase();
                    const i = labelLow.indexOf(txt);
                    if (i !== -1) {
                        html = item.label.slice(0, i) + '<mark>' + item.label.slice(i, i + txt.length) + '</mark>' + item.label.slice(i + txt.length);
                    }
                }
                if (item.horas) html += '<span class="ss-horas-badge">' + item.horas + 'h</span>';
                li.innerHTML = html;
                
                if (item.disabled) {
                    li.classList.add('disabled-opt');
                    li.title = 'Completado';
                } else {
                    li.style.cursor = 'pointer';
                    li.addEventListener('click', function() {
                        trigger.querySelector('.ss-placeholder').textContent = item.label;
                        trigger.querySelector('.ss-placeholder').style.color = 'var(--texto-oscuro)';
                        trigger.querySelector('.ss-placeholder').style.fontWeight = '500';
                        hidden.value = String(item.value);
                        _selectedValue = String(item.value);
                        if (typeof ids.onSelect === 'function') ids.onSelect(item.value, item);
                        wrapper.classList.remove('open');
                    });
                }
                
                if (String(item.value) === String(hidden.value)) li.classList.add('selected');
                list.appendChild(li);
            });
            
            if (empty) empty.style.display = count === 0 ? 'block' : 'none';
        }
        
        function cargar(items, placeholder) {
            _items = items;
            hidden.value = '';
            _selectedValue = '';
            trigger.querySelector('.ss-placeholder').textContent = placeholder;
            trigger.querySelector('.ss-placeholder').style.color = '#6c757d';
            trigger.querySelector('.ss-placeholder').style.fontWeight = '';
            if (search) search.value = '';
            wrapper.classList.remove('ss-disabled', 'open');
            _filtrar('');
        }
        
        function deshabilitar(msg) {
            _items = [];
            hidden.value = '';
            _selectedValue = '';
            trigger.querySelector('.ss-placeholder').textContent = msg;
            trigger.querySelector('.ss-placeholder').style.color = '#6c757d';
            trigger.querySelector('.ss-placeholder').style.fontWeight = '';
            wrapper.classList.add('ss-disabled');
            wrapper.classList.remove('open');
            list.innerHTML = '';
        }
        
        function isSelected() { return _selectedValue !== ''; }
        function getValue() { return _selectedValue; }
        function setValue(value) { _selectedValue = String(value); hidden.value = String(value); }
        return { cargar, deshabilitar, getValue, isSelected, setValue };
    }
    
    const ssCompetencia = crearSS({
        wrapper: 'ss-competencia',
        trigger: 'ss-competencia-trigger',
        list: 'ss-competencia-list',
        search: 'ss-competencia-search',
        empty: 'ss-competencia-empty',
        hidden: 'competencia-select',
        onSelect: function(value) { ssResultado?.deshabilitar('Cargando resultados...'); cargarResultados(value); }
    });
    
    const ssResultado = crearSS({
        wrapper: 'ss-resultado',
        trigger: 'ss-resultado-trigger',
        list: 'ss-resultado-list',
        search: 'ss-resultado-search',
        empty: 'ss-resultado-empty',
        hidden: 'resultado-select',
        onSelect: function(value, item) {
            if (item && item.competencia_programa_id && ssCompetencia) {
                const competenciaId = item.competencia_programa_id;
                const competenciaHidden = document.getElementById('competencia-select');
                if (competenciaHidden) competenciaHidden.value = String(competenciaId);

                if (ssCompetencia.setValue) {
                    ssCompetencia.setValue(competenciaId);
                }

                if (ssCompetencia._items) {
                    const compItem = ssCompetencia._items.find(i => i.value == competenciaId);
                    if (compItem) {
                        const trigger = document.getElementById('ss-competencia-trigger');
                        if (trigger) {
                            const placeholder = trigger.querySelector('.ss-placeholder');
                            if (placeholder) {
                                placeholder.textContent = compItem.label;
                                placeholder.style.color = 'var(--texto-oscuro)';
                                placeholder.style.fontWeight = '500';
                            }
                        }
                    }
                }

                const ssWrapper = document.getElementById('ss-competencia');
                if (ssWrapper && !ssWrapper.parentNode.querySelector('.autocomplete-badge-res')) {
                    const badge = document.createElement('small');
                    badge.className = 'text-success d-block mt-1 autocomplete-badge-res';
                    badge.innerHTML = '<i class="fas fa-magic me-1"></i>Competencia autoseleccionada desde resultado';
                    ssWrapper.parentNode.appendChild(badge);
                    setTimeout(() => badge.remove(), 3000);
                }
            }
        }
    });
    
    function cargarCompetencias(fichaId) {
        if (!ssCompetencia) return;
        ssCompetencia.deshabilitar('Cargando competencias...');
        ssResultado?.deshabilitar('Primero seleccione una competencia');

        document.querySelectorAll('.autocomplete-badge-comp, .autocomplete-badge-res').forEach(b => b.remove());
        
        const loading = document.getElementById('competencia-loading');
        if (loading) loading.style.display = 'block';
        
        fetch(`/api/get-competencias-por-ficha/?ficha_id=${fichaId}`)
            .then(r => r.json())
            .then(data => {
                if (loading) loading.style.display = 'none';
                if (data.success) {
                    if (data.competencias.length === 0) {
                        ssCompetencia.deshabilitar('No hay competencias para esta ficha');
                        return;
                    }
                    const items = data.competencias.map(comp => ({
                        value: comp.id,
                        label: comp.codigo + ' — ' + comp.nombre,
                        searchText: comp.codigo + ' ' + comp.nombre + ' ' + (comp.horas_totales || ''),
                        horas: comp.horas_totales || null,
                        disabled: false,
                        competencia_id: comp.competencia_id
                    }));
                    ssCompetencia.cargar(items, '— Seleccione una competencia —');
                    ssCompetencia._items = items;

                    if (items.length === 1) {
                        const compId = items[0].value;
                        const compLabel = items[0].label;

                        const hidden = document.getElementById('competencia-select');
                        if (hidden) hidden.value = String(compId);

                        const trigger = document.getElementById('ss-competencia-trigger');
                        if (trigger) {
                            const placeholder = trigger.querySelector('.ss-placeholder');
                            if (placeholder) {
                                placeholder.textContent = compLabel;
                                placeholder.style.color = 'var(--texto-oscuro)';
                                placeholder.style.fontWeight = '500';
                            }
                        }

                        cargarResultados(compId);
                    }
                } else {
                    ssCompetencia.deshabilitar('Error al cargar competencias');
                }
            })
            .catch(err => {
                if (loading) loading.style.display = 'none';
                ssCompetencia.deshabilitar('Error de conexión');
            });

        cargarTodosLosResultados(fichaId);
    }

    function cargarTodosLosResultados(fichaId) {
        if (!ssResultado) return;
        
        const loading = document.getElementById('resultado-loading');
        if (loading) loading.style.display = 'block';
        
        const instructorId = instructorSelect?.value || '';
        const url = '/api/get-resultados-por-ficha/?ficha_id=' + fichaId
                  + (instructorId ? '&instructor_id=' + instructorId : '');
        
        fetch(url)
            .then(r => r.json())
            .then(data => {
                if (loading) loading.style.display = 'none';
                if (data.success) {
                    if (!data.resultados || data.resultados.length === 0) {
                        ssResultado.deshabilitar('No hay resultados para esta ficha');
                        return;
                    }
                    
                    const items = data.resultados.map(res => ({
                        value: res.id,
                        label: res.nombre,
                        searchText: res.nombre + ' ' + (res.competencia_codigo || '') + ' ' + (res.competencia_nombre || ''),
                        horas: res.completado ? '✓ COMPLETADO' : `${res.horas_restantes}h disponibles / ${res.horas}h total`,
                        disabled: res.completado,
                        competencia_programa_id: res.competencia_programa_id,
                        competencia_nombre: res.competencia_nombre,
                        competencia_codigo: res.competencia_codigo
                    }));
                    
                    ssResultado.cargar(items, '🔍 Buscar resultado por nombre...');
                    
                    const disponibles = items.filter(i => !i.disabled);
                    const completados = items.filter(i => i.disabled).length;
                    const infoResultados = document.getElementById('resultado-info');
                    if (infoResultados) {
                        infoResultados.textContent = `${disponibles.length} resultados disponibles, ${completados} completados`;
                    }
                    
                    ssResultado._items = items;
                } else {
                    ssResultado.deshabilitar('Error al cargar resultados');
                }
            })
            .catch(err => {
                if (loading) loading.style.display = 'none';
                ssResultado.deshabilitar('Error de conexión');
                console.error('Error cargando resultados:', err);
            });
    }

    function cargarResultados(competenciaProgramaId) {
        if (!ssResultado) return;
        ssResultado.deshabilitar('Cargando resultados...');

        document.querySelectorAll('.autocomplete-badge-res').forEach(b => b.remove());

        const loading = document.getElementById('resultado-loading');
        if (loading) loading.style.display = 'block';

        const instructorId = instructorSelect?.value || '';
        const fichaId = fichaHidden?.value || '';
        const url = '/api/get-resultados-por-competencia/?competencia_programa_id=' + competenciaProgramaId
                + (instructorId ? '&instructor_id=' + instructorId : '')
                + (fichaId ? '&ficha_id=' + fichaId : '');

        fetch(url)
            .then(r => r.json())
            .then(data => {
                if (loading) loading.style.display = 'none';
                if (data.success) {
                    if (!data.resultados || data.resultados.length === 0) {
                        ssResultado.deshabilitar('No hay resultados para esta competencia');
                        return;
                    }
                    const items = data.resultados.map(res => ({
                        value: res.id,
                        label: res.nombre,
                        searchText: res.nombre + ' ' + (res.orden || ''),
                        horas: res.completado ? '✓ COMPLETADO' : `${res.horas_restantes}h disponibles / ${res.horas}h total`,
                        disabled: res.completado,
                    }));
                    ssResultado.cargar(items, '— Seleccione un resultado —');

                    const disponibles = items.filter(i => !i.disabled);
                    const completados = items.filter(i => i.disabled).length;
                    const infoResultados = document.getElementById('resultado-info');
                    if (infoResultados) infoResultados.textContent = `${disponibles.length} resultados disponibles, ${completados} completados`;

                    if (disponibles.length === 1) {
                        const resId = disponibles[0].value;
                        const resLabel = disponibles[0].label;

                        const hidden = document.getElementById('resultado-select');
                        if (hidden) hidden.value = String(resId);

                        const trigger = document.getElementById('ss-resultado-trigger');
                        if (trigger) {
                            const placeholder = trigger.querySelector('.ss-placeholder');
                            if (placeholder) {
                                placeholder.textContent = resLabel;
                                placeholder.style.color = 'var(--texto-oscuro)';
                                placeholder.style.fontWeight = '500';
                            }
                        }
                    }
                } else {
                    ssResultado.deshabilitar('Error al cargar resultados');
                }
            })
            .catch(err => {
                if (loading) loading.style.display = 'none';
                ssResultado.deshabilitar('Error de conexión');
            });
    }

    if (instructorSelect) {
        instructorSelect.addEventListener('change', function() {
            if (ssCompetencia && ssCompetencia.getValue()) cargarResultados(ssCompetencia.getValue());
        });
    }

    // ===========================================
    // FILTRO DE INSTRUCTORES POR EQUIPO EJECUTOR
    // ===========================================
    const equipoFiltro = document.getElementById('equipo-filtro');
    const instructorLoading = document.getElementById('instructor-loading');
    const instructorCount = document.getElementById('instructor-count');
    const dinamizadorId = document.getElementById('user-como-dinamizador-id')?.value;

    function cargarInstructoresPorEquipo() {
        if (!equipoFiltro || !instructorSelect) return;
        
        const equipoId = equipoFiltro.value;
        
        if (!equipoId || equipoId === '') {
            instructorSelect.innerHTML = '<option value="">-- Primero seleccione un equipo --</option>';
            instructorSelect.disabled = true;
            instructorSelect.style.opacity = '0.6';
            instructorSelect.style.cursor = 'not-allowed';
            if (instructorCount) instructorCount.textContent = '';
            if (instructorLoading) instructorLoading.style.display = 'none';
            return;
        }
        
        instructorSelect.innerHTML = '<option value="">Cargando instructores...</option>';
        instructorSelect.disabled = true;
        instructorSelect.style.opacity = '0.6';
        instructorSelect.style.cursor = 'wait';
        if (instructorLoading) instructorLoading.style.display = 'block';
        if (instructorCount) instructorCount.textContent = '';
        
        let url = `/api/get-instructores-por-equipo/?dinamizador_id=${dinamizadorId}`;
        if (equipoId) {
            url += `&equipo_id=${equipoId}`;
        }
        
        fetch(url)
            .then(r => r.json())
            .then(data => {
                if (instructorLoading) instructorLoading.style.display = 'none';
                
                if (data.success) {
                    instructorSelect.innerHTML = '<option value="">-- Seleccione un instructor --</option>';
                    
                    if (data.instructores.length === 0) {
                        instructorSelect.innerHTML += '<option value="" disabled>❌ No hay instructores en este equipo</option>';
                        if (instructorCount) instructorCount.textContent = '0 instructores disponibles';
                        instructorSelect.disabled = true;
                        instructorSelect.style.opacity = '0.6';
                    } else {
                        data.instructores.forEach(inst => {
                            const option = document.createElement('option');
                            option.value = inst.id;
                            let texto = `${inst.nombre}`;
                            if (inst.equipo) texto += ` - ${inst.equipo}`;
                            option.textContent = texto;
                            instructorSelect.appendChild(option);
                        });
                        if (instructorCount) instructorCount.textContent = `${data.instructores.length} instructores disponibles`;
                        instructorSelect.disabled = false;
                        instructorSelect.style.opacity = '1';
                        instructorSelect.style.cursor = 'pointer';
                    }
                } else {
                    instructorSelect.innerHTML = '<option value="">❌ Error al cargar instructores</option>';
                    instructorSelect.disabled = true;
                    instructorSelect.style.opacity = '0.6';
                    console.error("Error en respuesta:", data.error);
                }
            })
            .catch(err => {
                console.error("Error en fetch:", err);
                if (instructorLoading) instructorLoading.style.display = 'none';
                instructorSelect.innerHTML = '<option value="">❌ Error de conexión</option>';
                instructorSelect.disabled = true;
                instructorSelect.style.opacity = '0.6';
            });
    }

    if (instructorSelect) {
        instructorSelect.innerHTML = '<option value="">-- Primero seleccione un equipo --</option>';
        instructorSelect.disabled = true;
        instructorSelect.style.opacity = '0.6';
        instructorSelect.style.cursor = 'not-allowed';
    }

    if (equipoFiltro) {
        equipoFiltro.addEventListener('change', cargarInstructoresPorEquipo);
    }
    
    // ===========================================
    // VALIDACIÓN DEL FORMULARIO
    // ===========================================
    const selectCompetencia = document.getElementById('competencia-select');
    const selectResultado = document.getElementById('resultado-select');
    if (selectCompetencia) { selectCompetencia.removeAttribute('required'); selectCompetencia.removeAttribute('disabled'); }
    if (selectResultado) { selectResultado.removeAttribute('required'); selectResultado.removeAttribute('disabled'); }
    
    const form = document.getElementById('form-programacion');
    if (form) {
        form.setAttribute('novalidate', 'true');
        form.addEventListener('submit', function(e) {
            const ficha = fichaHidden?.value;
            const instructor = instructorSelect?.value;
            const competencia = document.getElementById('competencia-select')?.value;
            const resultado = document.getElementById('resultado-select')?.value;
            const compOk = ssCompetencia ? ssCompetencia.isSelected() : !!competencia;
            const resOk = ssResultado ? ssResultado.isSelected() : !!resultado;
            const ambiente = document.getElementById('ambiente-select')?.value;
            const fecha = fechaInicio?.value;
            const horas = horasHidden?.value;
            
            const diasSeleccionados = [];
            diasCheckboxes.forEach(cb => { if (cb.checked) diasSeleccionados.push(cb.value); });
            
            const errores = [];
            if (!ficha) errores.push('Debe seleccionar una ficha');
            if (!instructor) errores.push('Debe seleccionar un instructor');
            if (!compOk) errores.push('Debe seleccionar una competencia');
            if (!resOk) errores.push('Debe seleccionar un resultado de aprendizaje');
            if (!ambiente) errores.push('Debe seleccionar un ambiente');
            if (!fecha) errores.push('Debe seleccionar una fecha de inicio');
            if (diasSeleccionados.length === 0) errores.push('Debe seleccionar al menos un día de programación');
            if (!horas) errores.push('Debe seleccionar horas de inicio y fin');
            
            if (errores.length > 0) {
                e.preventDefault();
                alert('Por favor complete los siguientes campos:\n- ' + errores.join('\n- '));
            }
        });
    }
    
    // ===========================================
    // AUTOCOMPLETADO DE FECHA Y HORARIO SEGÚN FICHA
    // ===========================================

    function autocompletarFechaYHorarioSegunFicha() {
        if (!fichaHidden || !fichaHidden.value) return;
        
        const fichaSeleccionada = todasFichas.find(f => String(f.value) === String(fichaHidden.value));
        if (!fichaSeleccionada) return;
        
        let fechaInicioFicha = fichaSeleccionada.fecha_inicio;
        
        if (fechaInicioFicha && fechaInicio) {
            const fechaFicha = new Date(fechaInicioFicha + 'T12:00:00');
            const diaSemana = fechaFicha.getDay();
            
            let lunesSemana;
            if (diaSemana === 0) {
                lunesSemana = new Date(fechaFicha);
                lunesSemana.setDate(fechaFicha.getDate() + 1);
            } else if (diaSemana === 1) {
                lunesSemana = fechaFicha;
            } else {
                lunesSemana = new Date(fechaFicha);
                lunesSemana.setDate(fechaFicha.getDate() - (diaSemana - 1));
            }
            
            const año = lunesSemana.getFullYear();
            const mes = String(lunesSemana.getMonth() + 1).padStart(2, '0');
            const dia = String(lunesSemana.getDate()).padStart(2, '0');
            const fechaLunes = `${año}-${mes}-${dia}`;
            
            if (fechaInicio.value !== fechaLunes) {
                fechaInicio.value = fechaLunes;
                mostrarBadgeAutocompletado(fechaInicio.closest('.col-md-4'), 
                    'fecha-autocompletada', 
                    '📅 Fecha autoseleccionada según inicio de ficha');
                
                const changeEvent = new Event('change');
                fechaInicio.dispatchEvent(changeEvent);
            }
        }
        
        const horarioJornada = fichaSeleccionada.horario_jornada;
        const horarioDesde = fichaSeleccionada.horario_desde;
        const horarioHasta = fichaSeleccionada.horario_hasta;
        
        if (horarioDesde && horarioHasta && horaDesde && horaHasta) {
            let necesitaActualizar = false;
            
            if (horaDesde.value !== horarioDesde) {
                horaDesde.value = horarioDesde;
                necesitaActualizar = true;
            }
            if (horaHasta.value !== horarioHasta) {
                horaHasta.value = horarioHasta;
                necesitaActualizar = true;
            }
            
            if (necesitaActualizar) {
                const horasContainer = document.querySelector('.col-md-12.mb-3');
                if (horasContainer) {
                    mostrarBadgeAutocompletado(horasContainer, 
                        'horario-autocompletado', 
                        '⏰ Horario autoseleccionado según la ficha');
                }
                
                const changeEvent = new Event('change');
                horaDesde.dispatchEvent(changeEvent);
                horaHasta.dispatchEvent(changeEvent);
                
                if (horarioJornada) {
                    actualizarOpcionesHoras(horarioJornada);
                }
            }
        }
    }

    function mostrarBadgeAutocompletado(container, className, mensaje) {
        if (!container) return;
        
        const badgeExistente = container.querySelector(`.${className}`);
        if (badgeExistente) badgeExistente.remove();
        
        const badge = document.createElement('small');
        badge.className = `text-success d-block mt-1 ${className}`;
        badge.style.fontSize = '0.75rem';
        badge.innerHTML = `<i class="fas fa-magic me-1"></i>${mensaje}`;
        container.appendChild(badge);
        
        setTimeout(() => {
            if (badge.parentNode) badge.remove();
        }, 5000);
    }

    // ===========================================
    // AUTOCOMPLETADO DE AMBIENTE
    // ===========================================

    function autocompletarAmbiente() {
        if (!fichaHidden || !fichaHidden.value) return;
        
        const fichaSeleccionada = todasFichas.find(f => String(f.value) === String(fichaHidden.value));
        if (!fichaSeleccionada) return;
        
        const ambienteId = fichaSeleccionada.ambiente_id;
        const ambienteNombre = fichaSeleccionada.ambiente_nombre;
        const ambienteSelect = document.getElementById('ambiente-select');
        
        if (!ambienteSelect) return;
        
        if (ambienteId && ambienteId !== '') {
            let opcionEncontrada = null;
            for (let i = 0; i < ambienteSelect.options.length; i++) {
                if (String(ambienteSelect.options[i].value) === String(ambienteId)) {
                    opcionEncontrada = ambienteSelect.options[i];
                    break;
                }
            }
            
            if (opcionEncontrada) {
                if (String(ambienteSelect.value) !== String(ambienteId)) {
                    ambienteSelect.value = ambienteId;
                    
                    const ambienteContainer = ambienteSelect.closest('.col-md-6');
                    if (ambienteContainer) {
                        mostrarBadgeAutocompletado(ambienteContainer, 
                            'ambiente-autocompletado', 
                            '🏢 Ambiente autoseleccionado según la ficha');
                    }
                    
                    const changeEvent = new Event('change');
                    ambienteSelect.dispatchEvent(changeEvent);
                }
            } else if (ambienteNombre) {
                console.warn(`Ambiente "${ambienteNombre}" (ID: ${ambienteId}) no encontrado en la lista de ambientes disponibles`);
                const ambienteContainer = ambienteSelect.closest('.col-md-6');
                if (ambienteContainer) {
                    const badgeWarning = document.createElement('small');
                    badgeWarning.className = 'text-warning d-block mt-1 ambiente-no-encontrado';
                    badgeWarning.style.fontSize = '0.75rem';
                    badgeWarning.innerHTML = `<i class="fas fa-exclamation-triangle me-1"></i>⚠️ Ambiente "${ambienteNombre}" no está disponible en la lista actual`;
                    ambienteContainer.appendChild(badgeWarning);
                    
                    setTimeout(() => {
                        if (badgeWarning.parentNode) badgeWarning.remove();
                    }, 5000);
                }
            }
        }
    }

    // ===========================================
    // AUTOCOMPLETADO AUTOMÁTICO (Ficha única)
    // ===========================================

    function autocompletarFormulario() {
        if (fichaHidden?.value) {
            const fichaSeleccionada = todasFichas.find(f => String(f.value) === String(fichaHidden.value));
            if (fichaSeleccionada) {
                fichaTrigger.querySelector('.ss-placeholder').textContent = `Ficha ${fichaSeleccionada.value} - ${fichaSeleccionada.programa}`;
                fichaTrigger.querySelector('.ss-placeholder').classList.add('selected-value');
                
                mostrarDetalleFichaConDatos(fichaSeleccionada);
                cargarCompetencias(fichaHidden.value);
                setTimeout(autocompletarFechaYHorarioSegunFicha, 200);
                setTimeout(autocompletarAmbiente, 250);
            }
        } else if (todasFichas.length === 1) {
            const ficha = todasFichas[0];
            seleccionarFicha(ficha);
        }
    }

    // Inicializar
    cargarFichas(() => {
        setTimeout(autocompletarFormulario, 500);
    });

    // ============================================================
    // FIX: Forzar actualización del hidden de días al enviar
    // ============================================================
    const formProgramacionSubmit = document.getElementById('form-programacion');
    if (formProgramacionSubmit) {
        formProgramacionSubmit.addEventListener('submit', function(e) {
            const seleccionados = [];
            diasCheckboxes.forEach(cb => {
                if (cb.checked) seleccionados.push(cb.value);
            });
            if (diasHidden) {
                diasHidden.value = seleccionados.join(',');
                console.log('✅ Enviando formulario - Días:', diasHidden.value);
            }
            
            if (seleccionados.length === 0) {
                e.preventDefault();
                alert('❌ Debe seleccionar al menos un día de programación');
                return false;
            }
        });
    }
});