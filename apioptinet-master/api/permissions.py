from rest_framework.permissions import BasePermission
from .models import *

class IsAdminForWriteOnly(BasePermission):
    """
    Permite acceso de lectura a todos los autenticados,
    pero solo los administradores pueden escribir.
    """

    def has_permission(self, request, view):
        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return request.user.is_authenticated

        return UserRolOrganizacion.objects.filter(
            usuario=request.user,
            rol__name='administrador'
        ).exists()
