import logging
import time

logger = logging.getLogger('shop.audit')


class AuditMiddleware:
    """Registra cada request con usuario, IP, método, ruta y tiempo de respuesta."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        inicio = time.monotonic()

        response = self.get_response(request)

        duracion = (time.monotonic() - inicio) * 1000
        usuario = request.user.username if request.user.is_authenticated else 'anónimo'
        ip = request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR', '?'))

        logger.info(
            '[AUDIT] %s | %s | %s %s | %dms | %d',
            usuario, ip, request.method, request.path, duracion, response.status_code,
        )

        # Agrega header de seguridad adicional
        response['X-Content-Type-Options'] = 'nosniff'
        return response
