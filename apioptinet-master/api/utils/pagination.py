# pagination.py
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

class CustomPagination(PageNumberPagination):
    page_size_query_param = 'itemsPerPage'
    page_size = 10  # Agregar un tamaño de página por defecto
    max_page_size = 200

    def get_paginated_response(self, data):
        return Response({
            'items': data,
            '_meta': {
                'totalCount': self.page.paginator.count,
                'perPage': self.page_size,
                'page': self.page.number,
                'pageCount': self.page.paginator.num_pages,
            }
        })

class CuartoPagination(PageNumberPagination):
    page_size_query_param = 'itemsPerPage'

    def get_paginated_response(self, data):
        return Response({
            'items': data,
            '_meta': {
                'totalCount': self.page.paginator.count,
                'perPage': self.page_size,
                'page': self.page.number,
                'pageCount': self.page.paginator.num_pages,
            }
        })


class ActivoPagination(PageNumberPagination):
    page_size_query_param = 'perPage'
    max_page_size = 200

    def get_paginated_response(self, data):
        return Response({
            'items': data,
            '_meta': {
                'totalCount': self.page.paginator.count,
                'perPage': self.page_size,
                'page': self.page.number,
                'pageCount': self.page.paginator.num_pages,
            }
        })
        
class TipoActivoPagination(PageNumberPagination):
    page_size_query_param = 'itemsPerPage'
    page_size = 10
    max_page_size = 100

    def get_paginated_response(self, data):
        # Obtener el tamaño de página actual (no el valor por defecto)
        current_page_size = self.get_page_size(self.request)
        
        return Response({
            'items': data,
            '_meta': {
                'totalCount': self.page.paginator.count,
                'perPage': current_page_size,  # Usar el tamaño actual
                'page': self.page.number,
                'pageCount': self.page.paginator.num_pages,
            }
        })
    
class CablePagination(PageNumberPagination):
    page_size_query_param = 'itemsPerPage'

    def get_paginated_response(self, data):
        return Response({
            'items': data,
            '_meta': {
                'totalCount': self.page.paginator.count,
                'perPage': self.page_size,
                'page': self.page.number,
                'pageCount': self.page.paginator.num_pages,
            }
        })
        
class TipoCablePagination(PageNumberPagination):
    page_size_query_param = 'itemsPerPage'
    page_size = 10
    max_page_size = 100

    def get_paginated_response(self, data):
        # Obtener el tamaño de página actual
        current_page_size = self.get_page_size(self.request)
        
        return Response({
            'items': data,
            '_meta': {
                'totalCount': self.page.paginator.count,
                'perPage': current_page_size,
                'page': self.page.number,
                'pageCount': self.page.paginator.num_pages,
            }
        })

class ConexionCableOdfPagination(PageNumberPagination):
    page_size_query_param = 'itemsPerPage'
    page_size = 10  
    max_page_size = 100

    def get_paginated_response(self, data):
        # Obtener el tamaño de página actual (no el valor por defecto)
        current_page_size = self.get_page_size(self.request)
        
        return Response({
            'items': data,
            '_meta': {
                'totalCount': self.page.paginator.count,
                'perPage': current_page_size,  # Usar el tamaño actual
                'page': self.page.number,
                'pageCount': self.page.paginator.num_pages,
            }
        })

class EnlacePagination(PageNumberPagination):
    page_size_query_param = 'itemsPerPage'
    page_size = 10
    max_page_size = 200

    def get_paginated_response(self, data):
        # Obtener el tamaño de página actual
        current_page_size = self.get_page_size(self.request)
        
        return Response({
            'items': data,
            '_meta': {
                'totalCount': self.page.paginator.count,
                'perPage': current_page_size,
                'page': self.page.number,
                'pageCount': self.page.paginator.num_pages,
            }
        })

class HiloPagination(PageNumberPagination):
    page_size_query_param = 'itemsPerPage' 
    page_size = 10
    max_page_size = 1000

    def get_paginated_response(self, data):
        return Response({
            'items': data,
            '_meta': {
                'totalCount': self.page.paginator.count,
                'perPage': self.page_size,
                'page': self.page.number,
                'pageCount': self.page.paginator.num_pages,
            }
        })
    
class OdfPagination(PageNumberPagination):
    page_size_query_param = 'itemsPerPage'

    def get_paginated_response(self, data):
        return Response({
            'items': data,
            '_meta': {
                'totalCount': self.page.paginator.count,
                'perPage': self.page_size,
                'page': self.page.number,
                'pageCount': self.page.paginator.num_pages,
            }
        })


    
class ServicioPagination(PageNumberPagination):
    page_size_query_param = 'itemsPerPage'
    page_size = 10  # Agregar tamaño por defecto
    max_page_size = 100  # Agregar máximo

    def get_paginated_response(self, data):
        # Usar el tamaño de página actual (no el valor por defecto)
        current_page_size = self.get_page_size(self.request)
        
        return Response({
            'items': data,
            '_meta': {
                'totalCount': self.page.paginator.count,
                'perPage': current_page_size,  # Usar el tamaño actual
                'page': self.page.number,
                'pageCount': self.page.paginator.num_pages,
            }
        })
        
class PuertoFoPagination(PageNumberPagination):
    page_size_query_param = 'itemsPerPage'
    page_size = 10
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response({
            'items': data,
            '_meta': {
                'totalCount': self.page.paginator.count,
                'perPage': self.get_page_size(self.request),
                'page': self.page.number,
                'pageCount': self.page.paginator.num_pages,
            }
        })
        

class ModeloActivoPagination(PageNumberPagination):
    page_size_query_param = 'itemsPerPage'
    page_size = 10
    max_page_size = 100

    def get_paginated_response(self, data):
        # Obtener el tamaño de página actual
        current_page_size = self.get_page_size(self.request)
        
        return Response({
            'items': data,
            '_meta': {
                'totalCount': self.page.paginator.count,
                'perPage': current_page_size,
                'page': self.page.number,
                'pageCount': self.page.paginator.num_pages,
            }
        })

class MarcaActivoPagination(PageNumberPagination):
    page_size_query_param = 'itemsPerPage'
    page_size = 10
    max_page_size = 100

    def get_paginated_response(self, data):
        # Obtener el tamaño de página actual
        current_page_size = self.get_page_size(self.request)
        
        return Response({
            'items': data,
            '_meta': {
                'totalCount': self.page.paginator.count,
                'perPage': current_page_size,
                'page': self.page.number,
                'pageCount': self.page.paginator.num_pages,
            }
        })