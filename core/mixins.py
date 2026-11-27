# =====================================================================
# core/mixins.py · Componentes reutilizables para Vistas Basadas en Clases
# =====================================================================
from django.contrib import messages
from django.contrib.auth.mixins import UserPassesTestMixin
from django.utils import timezone

from .utils import exportar_excel, exportar_word, render_pdf, valor_campo


class UsuarioRegistroMixin:
    """Asigna automáticamente el usuario conectado al guardar un formulario."""

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class RolRequeridoMixin(UserPassesTestMixin):
    """Restringe el acceso según el rol del PerfilUsuario (admin siempre pasa)."""

    roles_permitidos = ()

    def test_func(self):
        user = self.request.user
        if user.is_superuser:
            return True
        perfil = getattr(user, "perfil", None)
        if not perfil:
            return False
        if perfil.rol == "administrador":
            return True
        return perfil.rol in self.roles_permitidos

    def handle_no_permission(self):
        messages.error(self.request, "No tienes permisos para acceder a esta sección.")
        return super().handle_no_permission()


class FiltroCamposMixin:
    """Componente 1: filtros combinables + selección dinámica de columnas."""

    filtro_form_class = None
    campos_disponibles = []
    campos_por_defecto = []

    def filtrar(self, queryset, datos):
        return queryset

    def get_queryset(self):
        queryset = super().get_queryset()
        self.filtro_form = (
            self.filtro_form_class(self.request.GET or None)
            if self.filtro_form_class
            else None
        )
        if self.filtro_form is not None and self.filtro_form.is_valid():
            queryset = self.filtrar(queryset, self.filtro_form.cleaned_data)
        return queryset

    def get_campos_seleccionados(self):
        titulos = dict(self.campos_disponibles)
        elegidos = [c for c in self.request.GET.getlist("campos") if c in titulos]
        elegidos = elegidos or self.campos_por_defecto or list(titulos)
        return [(c, titulos[c]) for c in elegidos]

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        campos = self.get_campos_seleccionados()
        contexto["filtro_form"] = self.filtro_form
        contexto["campos_disponibles"] = self.campos_disponibles
        contexto["campos_seleccionados"] = [c for c, _ in campos]
        contexto["encabezados"] = [t for _, t in campos]
        contexto["filas"] = [
            (obj, [valor_campo(obj, c) for c, _ in campos])
            for obj in contexto["object_list"]
        ]
        consulta = self.request.GET.copy()
        consulta.pop("page", None)
        consulta.pop("exportar", None)
        contexto["consulta"] = consulta.urlencode()
        return contexto


class ExportarMixin(FiltroCamposMixin):
    """Componente 2: exporta el listado filtrado a Excel, PDF o Word."""

    titulo_reporte = "Listado"
    nombre_archivo = "reporte"

    def get_nombre_archivo(self):
        return self.nombre_archivo

    def filtros_aplicados(self):
        if not getattr(self, "filtro_form", None) or not self.filtro_form.is_valid():
            return []
        resumen = []
        for nombre, valor in self.filtro_form.cleaned_data.items():
            if valor in (None, "", []):
                continue
            campo = self.filtro_form.fields.get(nombre)
            etiqueta = (campo.label if campo and campo.label else nombre.capitalize())
            if hasattr(campo, "choices") and campo.choices:
                mapa = dict(campo.choices)
                valor = mapa.get(valor, valor)
            resumen.append(f"{etiqueta}: {valor}")
        return resumen

    def get(self, request, *args, **kwargs):
        formato = request.GET.get("exportar")
        if formato not in ("excel", "pdf", "word"):
            return super().get(request, *args, **kwargs)

        queryset = self.get_queryset()
        campos = self.get_campos_seleccionados()
        encabezados = [t for _, t in campos]
        filas = [[valor_campo(obj, c) for c, _ in campos] for obj in queryset]
        archivo = self.get_nombre_archivo()

        if formato == "excel":
            return exportar_excel(self.titulo_reporte, encabezados, filas, archivo)
        if formato == "word":
            subtitulo = (
                f"Generado el {timezone.localtime().strftime('%d/%m/%Y %H:%M')} "
                f"por {request.user.username} · {len(filas)} registro(s)"
            )
            return exportar_word(self.titulo_reporte, subtitulo, encabezados, filas, archivo)
        return render_pdf(
            "core/pdf/listado.html",
            {
                "titulo": self.titulo_reporte,
                "fecha": timezone.localtime(),
                "usuario": request.user,
                "total": len(filas),
                "filtros": self.filtros_aplicados(),
                "encabezados": encabezados,
                "filas": filas,
            },
            archivo,
        )


class ComprobantePdfMixin:
    """Componente 3: convierte una DetailView en un comprobante PDF."""

    template_pdf = None
    nombre_archivo = "comprobante"

    def render_to_response(self, context, **response_kwargs):
        context["fecha"] = timezone.localtime()
        context["usuario"] = self.request.user
        return render_pdf(
            self.template_pdf,
            context,
            f"{self.nombre_archivo}-{self.object.pk}",
        )
