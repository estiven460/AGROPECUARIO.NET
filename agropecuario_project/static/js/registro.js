document.addEventListener('DOMContentLoaded', function() {
    // Elementos del DOM
    const rolSelect           = document.getElementById('rol');
    const equipoField         = document.getElementById('equipo_field');
    const equipoSelect        = document.getElementById('equipo');
    const tipoVinculacionField = document.getElementById('tipo_vinculacion_field');
    const tipoVinculacionSelect = document.getElementById('tipo_vinculacion');
    const coordinadorField    = document.getElementById('coordinador_field');
    const dinamizadorField    = document.getElementById('dinamizador_field');
    const avisoRol            = document.getElementById('aviso_rol');
    const mensajeAviso        = document.getElementById('mensaje_aviso');
    const equipoInfo          = document.getElementById('equipo_info');
    const registroForm        = document.getElementById('registroForm');
    const submitBtn           = registroForm ? registroForm.querySelector('button[type="submit"]') : null;

    if (!rolSelect) return;

    // ─── Resetea el estado del botón y la info de equipo ───────────────
    function resetEquipoInfo() {
        if (equipoInfo) equipoInfo.textContent = '';
        if (submitBtn) { submitBtn.disabled = false; submitBtn.style.opacity = '1'; }
    }

    // ─── Muestra/oculta campos según el rol seleccionado ───────────────
    function actualizarCamposPorRol() {
        const rol = rolSelect.value;

        // Ocultar todo primero
        if (equipoField)          equipoField.style.display          = 'none';
        if (coordinadorField)     coordinadorField.style.display     = 'none';
        if (dinamizadorField)     dinamizadorField.style.display     = 'none';
        if (tipoVinculacionField) tipoVinculacionField.style.display = 'none';
        if (avisoRol)             avisoRol.style.display             = 'none';
        resetEquipoInfo();

        if (rol === '1' || rol === '2' || rol === '3') {
            if (equipoField) equipoField.style.display = 'block';

            if (rol === '1') { // Coordinador
                if (avisoRol && mensajeAviso) {
                    mensajeAviso.innerHTML = '⚠️ Solo puedes registrarte como coordinador en un equipo <strong>sin</strong> coordinador asignado.';
                    avisoRol.style.display = 'block';
                }
            } else if (rol === '2') { // Dinamizador
                if (avisoRol && mensajeAviso) {
                    mensajeAviso.innerHTML = '⚠️ Solo puedes registrarte como dinamizador en un equipo <strong>sin</strong> dinamizador asignado.';
                    avisoRol.style.display = 'block';
                }
            } else if (rol === '3') { // Instructor
                if (tipoVinculacionField) tipoVinculacionField.style.display = 'block';
            }
        }

        // Si ya había un equipo seleccionado, re-evaluar
        if (equipoSelect && equipoSelect.value) {
            equipoSelect.dispatchEvent(new Event('change'));
        }
    }

    // ─── Lógica al cambiar el equipo ────────────────────────────────────
    if (equipoSelect) {
        equipoSelect.addEventListener('change', function() {
            const opt = this.options[this.selectedIndex];
            const rol = rolSelect.value;

            resetEquipoInfo();

            if (!opt || !opt.value || !rol) return;

            const tieneCoordinador = opt.getAttribute('data-tiene-coordinador') === 'true';
            const tieneDinamizador = opt.getAttribute('data-tiene-dinamizador') === 'true';
            const dispCoord        = opt.getAttribute('data-disponible-coordinador') === 'true';
            const dispDina         = opt.getAttribute('data-disponible-dinamizador') === 'true';
            const coordNom         = opt.getAttribute('data-coordinador-nombre') || 'No asignado';
            const dinaNom          = opt.getAttribute('data-dinamizador-nombre') || 'No asignado';

            // ── COORDINADOR ────────────────────────────────────────────
            if (rol === '1') {
                if (dispCoord) {
                    equipoInfo.innerHTML = '✅ Este equipo está disponible para coordinador.';
                    equipoInfo.style.color = '#1b5e35';
                    submitBtn.disabled = false;
                    submitBtn.style.opacity = '1';
                } else {
                    equipoInfo.innerHTML = `❌ Este equipo ya tiene coordinador: <strong>${coordNom}</strong>. Elige otro equipo.`;
                    equipoInfo.style.color = '#c62828';
                    submitBtn.disabled = true;
                    submitBtn.style.opacity = '0.5';
                }
            }

            // ── DINAMIZADOR ────────────────────────────────────────────
            else if (rol === '2') {
                // Ocultar siempre el select manual — la asignación es automática
                if (coordinadorField) coordinadorField.style.display = 'none';

                if (!dispDina) {
                    // Equipo ya tiene dinamizador → bloquear
                    equipoInfo.innerHTML = `❌ Este equipo ya tiene dinamizador: <strong>${dinaNom}</strong>. Elige otro equipo.`;
                    equipoInfo.style.color = '#c62828';
                    submitBtn.disabled = true;
                    submitBtn.style.opacity = '0.5';
                } else if (tieneCoordinador) {
                    // Disponible, coordinador asignado → asignación automática
                    equipoInfo.innerHTML = `✅ Coordinador del equipo: <strong>${coordNom}</strong>. Se asignará automáticamente al registrarte.`;
                    equipoInfo.style.color = '#1b5e35';
                    submitBtn.disabled = false;
                    submitBtn.style.opacity = '1';
                } else {
                    // Disponible pero sin coordinador
                    equipoInfo.innerHTML = '⚠️ Este equipo aún no tiene coordinador asignado. Puedes continuar, pero contacta al administrador.';
                    equipoInfo.style.color = '#e65100';
                    submitBtn.disabled = false;
                    submitBtn.style.opacity = '1';
                }
            }

            // ── INSTRUCTOR ─────────────────────────────────────────────
            else if (rol === '3') {
                // Los selects manuales de coordinador/dinamizador no aplican para instructores
                if (coordinadorField) coordinadorField.style.display = 'none';
                if (dinamizadorField) dinamizadorField.style.display = 'none';

                if (tieneDinamizador) {
                    equipoInfo.innerHTML = `✅ Dinamizador del equipo: <strong>${dinaNom}</strong>. Se asignará automáticamente al registrarte.`;
                    equipoInfo.style.color = '#1b5e35';
                } else {
                    equipoInfo.innerHTML = '⚠️ Este equipo no tiene dinamizador asignado. Contacta al administrador antes de registrarte.';
                    equipoInfo.style.color = '#e65100';
                }
                submitBtn.disabled = false;
                submitBtn.style.opacity = '1';
            }
        });
    }

    // ─── Validación final antes de enviar ──────────────────────────────
    if (registroForm) {
        registroForm.addEventListener('submit', function(e) {
            const rol   = rolSelect.value;
            const equipo = equipoSelect ? equipoSelect.value : null;
            const opt    = equipoSelect ? equipoSelect.options[equipoSelect.selectedIndex] : null;

            if (!rol) {
                e.preventDefault();
                alert('Debes seleccionar un rol.');
                return;
            }

            if ((rol === '1' || rol === '2' || rol === '3') && !equipo) {
                e.preventDefault();
                alert('Debes seleccionar un equipo ejecutor.');
                return;
            }

            if (rol === '1' && equipo && opt) {
                if (opt.getAttribute('data-disponible-coordinador') !== 'true') {
                    e.preventDefault();
                    alert('❌ Este equipo ya tiene un coordinador asignado. No puedes registrarte aquí.');
                    return;
                }
            }

            if (rol === '2' && equipo && opt) {
                if (opt.getAttribute('data-disponible-dinamizador') !== 'true') {
                    e.preventDefault();
                    alert('❌ Este equipo ya tiene un dinamizador asignado. No puedes registrarte aquí.');
                    return;
                }
            }

            if (rol === '3') {
                if (tipoVinculacionSelect && !tipoVinculacionSelect.value) {
                    e.preventDefault();
                    alert('Debes seleccionar un tipo de vinculación (Contrato o Planta).');
                    return;
                }
            }
        });
    }

    // ─── Inicializar si hay valores preseleccionados ────────────────────
    rolSelect.addEventListener('change', actualizarCamposPorRol);

    if (rolSelect.value) {
        actualizarCamposPorRol();
    }
});