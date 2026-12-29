from django import template
from portal.projetos.retorno_documentos import url_documento_global

register = template.Library()
register.simple_tag(url_documento_global)
