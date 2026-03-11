document.addEventListener('DOMContentLoaded', function() {
    const rolSelect = document.getElementById('rol');
    const equipoField = document.getElementById('equipo_field');
    const equipoSelect = document.getElementById('equipo');
    const avisoRol = document.getElementById('aviso_rol');
    const mensajeAviso = document.getElementById('mensaje_aviso');
    const equipoInfo = document.getElementById('equipo_info');
    const registroForm = document.getElementById('registroForm');

    if (!rolSelect) return;

    rolSelect.addEventListener('change', function() {
        const rol = this.value;
        equipoField.style.display = 'none';
        avisoRol.style.display = 'none';
        equipoInfo.textContent = '';

        if (rol === '1' || rol === '2' || rol === '3') {
            equipoField.style.display = 'block';
            if (rol === '1') {
                mensajeAviso.innerHTML = '⚠️ Solo puedes registrarte como coordinador en un equipo sin coordinador asignado.';
                avisoRol.style.display = 'block';
            } else if (rol === '2') {
                mensajeAviso.innerHTML = '⚠️ Solo puedes registrarte como dinamizador en un equipo sin dinamizador asignado.';
                avisoRol.style.display = 'block';
            }
        }
    });

    equipoSelect.addEventListener('change', function() {
        const opt = this.options[this.selectedIndex];
        const rol = rolSelect.value;
        if (!opt || !rol) return;

        const dispCoord = opt.getAttribute('data-disponible-coordinador') === 'true';
        const dispDina = opt.getAttribute('data-disponible-dinamizador') === 'true';
        const coordNom = opt.getAttribute('data-coordinador-nombre');
        const dinaNom = opt.getAttribute('data-dinamizador-nombre');

        if (rol === '1') {
            equipoInfo.textContent = dispCoord ? '✅ Disponible para coordinador.' : '❌ Este equipo ya tiene coordinador.';
            equipoInfo.style.color = dispCoord ? '#1b5e35' : '#c62828';
        } else if (rol === '2') {
            if (opt.getAttribute('data-tiene-coordinador') === 'true') {
                equipoInfo.textContent = `✅ Coordinador: ${coordNom}. Se te asignará automáticamente.`;
                equipoInfo.style.color = '#1b5e35';
            } else {
                equipoInfo.textContent = '⚠️ Este equipo no tiene coordinador asignado.';
                equipoInfo.style.color = '#e65100';
            }
        } else if (rol === '3') {
            if (opt.getAttribute('data-tiene-dinamizador') === 'true') {
                equipoInfo.textContent = `✅ Dinamizador: ${dinaNom}. Se te asignará automáticamente.`;
                equipoInfo.style.color = '#1b5e35';
            } else {
                equipoInfo.textContent = '⚠️ Este equipo no tiene dinamizador asignado.';
                equipoInfo.style.color = '#e65100';
            }
        }
    });

    registroForm.addEventListener('submit', function(e) {
        const rol = rolSelect.value;
        const equipo = equipoSelect.value;
        const opt = equipoSelect.options[equipoSelect.selectedIndex];

        if (!rol) { 
            e.preventDefault(); 
            alert('Debes seleccionar un rol.'); 
            return; 
        }

        if (rol === '1' && equipo) {
            if (opt.getAttribute('data-disponible-coordinador') !== 'true') {
                e.preventDefault(); 
                alert('❌ Este equipo ya tiene un coordinador asignado.'); 
                return;
            }
        }
        if (rol === '2' && equipo) {
            if (opt.getAttribute('data-disponible-dinamizador') !== 'true') {
                e.preventDefault(); 
                alert('❌ Este equipo ya tiene un dinamizador asignado.'); 
                return;
            }
        }
        if (rol === '3' && !equipo) {
            e.preventDefault(); 
            alert('Debes seleccionar un equipo ejecutor.'); 
            return;
        }
    });

    if (rolSelect.value) {
        rolSelect.dispatchEvent(new Event('change'));
    }
});