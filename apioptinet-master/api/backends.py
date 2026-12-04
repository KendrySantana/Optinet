from urllib.parse import urlparse
import logging

from django.conf import settings
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model

logger = logging.getLogger(__name__)
Usuario = get_user_model()

# LDAP es opcional — en modo local se salta completamente
try:
    from ldap3 import Connection, Server, SUBTREE
    from ldap3.core.exceptions import LDAPException
    from ldap3.utils.conv import escape_filter_chars
    LDAP_AVAILABLE = True
except ImportError:
    LDAP_AVAILABLE = False
    logger.info("ldap3 no instalado — autenticación LDAP deshabilitada")

class LDAPJWTAuthBackend(ModelBackend):
    """
    Backend adaptado para JWT. En modo local (LOCAL_DEV=True o sin ldap3)
    solo usa autenticación local contra base de datos.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        if not username or not password:
            return None

        username = username.strip()
        logger.info(f"[AUTH] Intento de login para: {username}")

        # 1. Verificar si el usuario existe en la BD
        try:
            user = Usuario.objects.get(username=username)
            if not user.is_active:
                logger.warning(f"Usuario inactivo: {username}")
                return None
        except Usuario.DoesNotExist:
            logger.warning(f"Usuario NO existe en BD: {username}")
            return None

        # 2. Modo local o LDAP no disponible → solo autenticación local
        if getattr(settings, 'LOCAL_DEV', False) or not LDAP_AVAILABLE:
            if user.check_password(password):
                logger.info(f"Autenticacion local exitosa para: {username}")
                return user
            logger.warning(f"Autenticacion local fallida para: {username}")
            return None

        # 3. Autenticacion LDAP (solo si LDAP está disponible y LOCAL_DEV=False)
        ldap_result = self._ldap_authenticate(username, password)

        if ldap_result["authenticated"]:
            self._update_user_from_ldap(user, ldap_result.get("attrs"))
            if not user.check_password(password):
                user.set_password(password)
                user.save()
            return user

        logger.warning(f"LDAP fallo: {ldap_result.get('error')}")

        # 4. Fallback a autenticacion local
        if user.check_password(password):
            logger.info(f"Autenticacion local exitosa para: {username}")
            return user

        logger.warning(f"Ambas autenticaciones fallaron para: {username}")
        return None

    # ── métodos LDAP solo se definen si ldap3 está disponible ──
    if LDAP_AVAILABLE:
        def _ldap_authenticate(self, username, password):
            admin_conn = None
            user_conn = None

            try:
                if not self._has_required_settings():
                    return {"authenticated": False, "error": "Configuracion LDAP incompleta"}

                admin_conn = self._ldap_connect(
                    settings.AUTH_LDAP_BIND_DN,
                    settings.AUTH_LDAP_BIND_PASSWORD,
                )
                if not self._bind(admin_conn):
                    return {
                        "authenticated": False,
                        "error": f"Error LDAP: {self._format_ldap_error_result(admin_conn)}",
                    }

                base_dn = settings.AUTH_LDAP_USER_SEARCH.base_dn
                search_filter = settings.AUTH_LDAP_USER_SEARCH.filterstr % {
                    "user": escape_filter_chars(username)
                }

                result = self._search_user(admin_conn, base_dn, search_filter)

                if not result:
                    return {"authenticated": False, "error": "Usuario no existe en LDAP"}

                user_dn = result["dn"]
                user_attrs = result["attrs"]

                user_conn = self._ldap_connect(user_dn, password)
                if not self._bind(user_conn):
                    error_msg = self._parse_ldap_error(
                        self._format_ldap_error_result(user_conn)
                    )
                    return {"authenticated": False, "error": error_msg}

                return {
                    "authenticated": True,
                    "error": None,
                    "attrs": user_attrs,
                    "dn": user_dn,
                }

            except LDAPException as e:
                return {"authenticated": False, "error": f"Error LDAP: {str(e)}"}
            except Exception as e:
                return {"authenticated": False, "error": f"Error: {str(e)}"}
            finally:
                for conn in [admin_conn, user_conn]:
                    if conn:
                        try:
                            conn.unbind()
                        except Exception:
                            pass

        def _has_required_settings(self):
            return (
                hasattr(settings, "AUTH_LDAP_SERVER_URI")
                and hasattr(settings, "AUTH_LDAP_BIND_DN")
                and hasattr(settings, "AUTH_LDAP_BIND_PASSWORD")
            )

        def _ldap_connect(self, user, password):
            server = self._build_server(settings.AUTH_LDAP_SERVER_URI)
            return Connection(
                server, user=user, password=password,
                auto_referrals=False, raise_exceptions=False,
            )

        def _build_server(self, server_uri):
            parsed = urlparse(server_uri)
            if parsed.scheme in ("ldap", "ldaps"):
                use_ssl = parsed.scheme == "ldaps"
                host = parsed.hostname or server_uri
                port = parsed.port or (636 if use_ssl else 389)
                return Server(host, port=port, use_ssl=use_ssl)
            return Server(server_uri)

        def _bind(self, conn):
            return conn.bind()

        def _search_user(self, conn, base_dn, search_filter):
            conn.search(
                search_base=base_dn,
                search_filter=search_filter,
                search_scope=SUBTREE,
                attributes=["*"],
            )
            entries = [
                entry for entry in conn.response
                if entry.get("type") == "searchResEntry" and entry.get("dn")
            ]
            if not entries:
                return None
            entry = entries[0]
            return {
                "dn": entry["dn"],
                "attrs": entry.get("raw_attributes") or self._normalize_ldap_attrs(
                    entry.get("attributes", {})
                ),
            }

        def _normalize_ldap_attrs(self, attrs):
            normalized = {}
            for key, value in attrs.items():
                if value is None:
                    normalized[key] = []
                elif isinstance(value, list):
                    normalized[key] = value
                else:
                    normalized[key] = [value]
            return normalized

        def _format_ldap_error_result(self, conn):
            result = conn.result or {}
            return " ".join(
                part for part in [
                    result.get("description") or "",
                    result.get("message") or "",
                    result.get("diagnosticMessage") or "",
                ] if part
            )

        def _parse_ldap_error(self, error_str):
            error_mapping = {
                "data 525": "Usuario no encontrado en LDAP",
                "data 52e": "Usuario/password incorrectos",
                "data 530": "No puede iniciar sesion en esta hora",
                "data 531": "No puede iniciar sesion desde esta estacion",
                "data 532": "Password expirada",
                "data 533": "Cuenta deshabilitada",
                "data 701": "Cuenta expirada",
                "data 773": "Debe cambiar la password",
                "data 775": "Cuenta bloqueada",
            }
            for code, message in error_mapping.items():
                if code in error_str:
                    return message
            return "Error de autenticacion LDAP"

        def _update_user_from_ldap(self, user, ldap_attrs):
            if not ldap_attrs:
                return
            try:
                updated = False
                attr_map = getattr(settings, "AUTH_LDAP_USER_ATTR_MAP", {
                    "first_name": "givenName",
                    "last_name": "sn",
                    "email": "mail",
                })
                for user_field, ldap_field in attr_map.items():
                    if ldap_field in ldap_attrs and ldap_attrs[ldap_field]:
                        current_value = getattr(user, user_field)
                        if not current_value:
                            value = ldap_attrs[ldap_field][0]
                            if isinstance(value, bytes):
                                value = value.decode("utf-8")
                            if value and value.strip():
                                setattr(user, user_field, value.strip())
                                updated = True
                if updated:
                    user.save()
            except Exception as e:
                logger.error(f"Error actualizando usuario desde LDAP: {str(e)}")

        def get_ldap_user_data(self, username):
            admin_conn = None
            try:
                if not self._has_required_settings():
                    return {"exists": False, "email": "", "first_name": "", "last_name": ""}
                admin_conn = self._ldap_connect(
                    settings.AUTH_LDAP_BIND_DN, settings.AUTH_LDAP_BIND_PASSWORD,
                )
                if not self._bind(admin_conn):
                    return {"exists": False, "email": "", "first_name": "", "last_name": ""}
                base_dn = settings.AUTH_LDAP_USER_SEARCH.base_dn
                search_filter = settings.AUTH_LDAP_USER_SEARCH.filterstr % {
                    "user": escape_filter_chars(username)
                }
                result = self._search_user(admin_conn, base_dn, search_filter)
                if not result:
                    return {"exists": False, "email": "", "first_name": "", "last_name": ""}
                user_attrs = result["attrs"]
                attr_map = getattr(settings, "AUTH_LDAP_USER_ATTR_MAP", {
                    "first_name": "givenName", "last_name": "sn", "email": "mail",
                })
                data = {"exists": True, "email": "", "first_name": "", "last_name": ""}
                for field, ldap_field in attr_map.items():
                    if ldap_field in user_attrs and user_attrs[ldap_field]:
                        value = user_attrs[ldap_field][0]
                        if isinstance(value, bytes):
                            value = value.decode("utf-8")
                        data[field] = value
                return data
            except Exception as e:
                logger.error(f"Error buscando en LDAP: {str(e)}")
                return {"exists": False, "email": "", "first_name": "", "last_name": ""}
            finally:
                if admin_conn:
                    try:
                        admin_conn.unbind()
                    except Exception:
                        pass
