// Auto-cerrar alertas después de 5 segundos
document.addEventListener('DOMContentLoaded', function() {
    setTimeout(function() {
        document.querySelectorAll('.alert').forEach(function(alert) {
            alert.classList.remove('show');
            setTimeout(() => alert.remove(), 300);
        });
    }, 5000);

    // Marcar enlace activo en el nav lateral
    document.querySelectorAll('.nav-lateral a').forEach(link => {
        if (link.getAttribute('href') === window.location.pathname) {
            link.parentElement.classList.add('activo');
        }
    });
});