# =====================================================================
# academico/models.py · Sistema Académico UNEMI
# =====================================================================
import uuid
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from core.models import ModeloBase

NOTA_MINIMA_APROBACION = Decimal("70")
NOTA_MAXIMA = Decimal("100")
VALIDAR_NOTA = [MinValueValidator(Decimal("0")), MaxValueValidator(NOTA_MAXIMA)]


class Jornada(models.TextChoices):
    DIURNA = "diurna", "Diurna"
    NOCTURNA = "nocturna", "Nocturna"


class EstadoNota(models.TextChoices):
    APROBADO = "aprobado", "Aprobado"
    REPROBADO = "reprobado", "Reprobado"


class RolUsuario(models.TextChoices):
    ADMINISTRADOR = "administrador", "Administrador"
    DOCENTE = "docente", "Docente"
    ESTUDIANTE = "estudiante", "Estudiante"


class ModalidadTutoria(models.TextChoices):
    PRESENCIAL = "presencial", "Presencial"
    VIRTUAL = "virtual", "Virtual"


class EstadoTutoria(models.TextChoices):
    PROGRAMADA = "programada", "Programada"
    REALIZADA = "realizada", "Realizada"
    CANCELADA = "cancelada", "Cancelada"


class PerfilUsuario(ModeloBase):
    """Rol del usuario para control de acceso (Administrador, Docente, Estudiante)."""

    usuario = models.OneToOneField(User, on_delete=models.CASCADE, related_name="perfil")
    rol = models.CharField("Rol", max_length=20, choices=RolUsuario.choices, default=RolUsuario.ADMINISTRADOR)

    class Meta:
        verbose_name = "Perfil de usuario"
        verbose_name_plural = "Perfiles de usuario"

    def __str__(self):
        return f"{self.usuario.username} ({self.get_rol_display()})"


# =====================================================================
# 1. ESTRUCTURA: Universidad 1:N Facultad 1:N Carrera
# =====================================================================
class Universidad(ModeloBase):
    nombre = models.CharField("Nombre", max_length=150, unique=True)
    siglas = models.CharField("Siglas", max_length=20)
    ciudad = models.CharField("Ciudad", max_length=80)
    logo = models.ImageField("Logo", upload_to="universidades/", blank=True)

    class Meta:
        verbose_name = "Universidad"
        verbose_name_plural = "Universidades"
        ordering = ["nombre"]

    def __str__(self):
        return self.siglas

    @property
    def total_facultades(self):
        return self.facultades.count()


class Facultad(ModeloBase):
    universidad = models.ForeignKey(
        Universidad, on_delete=models.PROTECT, related_name="facultades", verbose_name="Universidad"
    )
    nombre = models.CharField("Nombre", max_length=150)
    decano = models.CharField("Decano/a", max_length=150, blank=True)

    class Meta:
        verbose_name = "Facultad"
        verbose_name_plural = "Facultades"
        ordering = ["nombre"]
        constraints = [
            models.UniqueConstraint(fields=["universidad", "nombre"], name="facultad_unica_por_universidad"),
        ]

    def __str__(self):
        return self.nombre


class Carrera(ModeloBase):
    facultad = models.ForeignKey(
        Facultad, on_delete=models.PROTECT, related_name="carreras", verbose_name="Facultad"
    )
    codigo = models.CharField("Código", max_length=10, unique=True)
    nombre = models.CharField("Nombre", max_length=150)
    duracion_semestres = models.PositiveSmallIntegerField("Duración (semestres)", default=8)

    class Meta:
        verbose_name = "Carrera"
        verbose_name_plural = "Carreras"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


# =====================================================================
# 2. CATÁLOGO: Semestre, Periodo y Curso
# =====================================================================
class Semestre(ModeloBase):
    numero = models.PositiveSmallIntegerField(
        "Número", unique=True, validators=[MinValueValidator(1), MaxValueValidator(12)]
    )
    nombre = models.CharField("Nombre", max_length=30)

    class Meta:
        verbose_name = "Semestre"
        verbose_name_plural = "Semestres"
        ordering = ["numero"]

    def __str__(self):
        return self.nombre


class Periodo(ModeloBase):
    nombre = models.CharField("Nombre", max_length=20, unique=True)
    fecha_inicio = models.DateField("Fecha de inicio")
    fecha_fin = models.DateField("Fecha de fin")
    activo = models.BooleanField("Activo", default=False)

    class Meta:
        verbose_name = "Periodo"
        verbose_name_plural = "Periodos"
        ordering = ["-fecha_inicio"]

    def __str__(self):
        return self.nombre

    def clean(self):
        if self.fecha_inicio and self.fecha_fin and self.fecha_fin <= self.fecha_inicio:
            raise ValidationError({"fecha_fin": "La fecha de fin debe ser posterior a la de inicio."})


class Curso(ModeloBase):
    carrera = models.ForeignKey(Carrera, on_delete=models.PROTECT, related_name="cursos", verbose_name="Carrera")
    semestre = models.ForeignKey(Semestre, on_delete=models.PROTECT, related_name="cursos", verbose_name="Semestre")
    codigo = models.CharField("Código", max_length=12, unique=True)
    nombre = models.CharField("Nombre", max_length=150)
    creditos = models.PositiveSmallIntegerField("Créditos", default=3)

    class Meta:
        verbose_name = "Curso"
        verbose_name_plural = "Cursos"
        ordering = ["carrera", "semestre__numero", "nombre"]

    def __str__(self):
        return f"{self.codigo} · {self.nombre}"


# =====================================================================
# 3. PERSONAS: Profesor y Estudiante
# =====================================================================
class Profesor(ModeloBase):
    usuario = models.OneToOneField(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="profesor", verbose_name="Usuario"
    )
    cedula = models.CharField("Cédula", max_length=10, unique=True)
    nombres = models.CharField("Nombres", max_length=80)
    apellidos = models.CharField("Apellidos", max_length=80)
    email = models.EmailField("Correo", blank=True)
    titulo = models.CharField("Título", max_length=120, blank=True)

    class Meta:
        verbose_name = "Profesor"
        verbose_name_plural = "Profesores"
        ordering = ["apellidos", "nombres"]

    def __str__(self):
        return f"{self.apellidos} {self.nombres}"


class Estudiante(ModeloBase):
    usuario = models.OneToOneField(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="estudiante", verbose_name="Usuario"
    )
    cedula = models.CharField("Cédula", max_length=10, unique=True)
    nombres = models.CharField("Nombres", max_length=80)
    apellidos = models.CharField("Apellidos", max_length=80)
    email = models.EmailField("Correo", blank=True)
    telefono = models.CharField("Teléfono", max_length=15, blank=True)
    fecha_nacimiento = models.DateField("Fecha de nacimiento", null=True, blank=True)
    carrera = models.ForeignKey(Carrera, on_delete=models.PROTECT, related_name="estudiantes", verbose_name="Carrera")
    foto = models.ImageField("Foto", upload_to="estudiantes/", blank=True)
    codigo_certificado = models.UUIDField("Código verificador QR", default=uuid.uuid4, editable=False, unique=True)

    class Meta:
        verbose_name = "Estudiante"
        verbose_name_plural = "Estudiantes"
        ordering = ["apellidos", "nombres"]

    def __str__(self):
        return f"{self.apellidos} {self.nombres}"

    @property
    def nombre_completo(self):
        return f"{self.nombres} {self.apellidos}"


# =====================================================================
# 4. OFERTA: Sección
# =====================================================================
class Seccion(ModeloBase):
    curso = models.ForeignKey(Curso, on_delete=models.PROTECT, related_name="secciones", verbose_name="Curso")
    periodo = models.ForeignKey(Periodo, on_delete=models.PROTECT, related_name="secciones", verbose_name="Periodo")
    profesor = models.ForeignKey(Profesor, on_delete=models.PROTECT, related_name="secciones", verbose_name="Profesor")
    paralelo = models.CharField("Paralelo", max_length=2, default="A")
    jornada = models.CharField("Jornada", max_length=10, choices=Jornada.choices, default=Jornada.DIURNA)
    cupo = models.PositiveSmallIntegerField("Cupo máximo", default=30)
    estudiantes = models.ManyToManyField("Estudiante", through="Matricula", related_name="secciones")

    class Meta:
        verbose_name = "Sección"
        verbose_name_plural = "Secciones"
        ordering = ["periodo", "curso", "paralelo"]
        constraints = [
            models.UniqueConstraint(fields=["curso", "periodo", "paralelo", "jornada"], name="seccion_unica"),
        ]

    def __str__(self):
        return f"{self.curso.codigo} {self.paralelo} · {self.get_jornada_display()} · {self.periodo}"

    @property
    def inscritos(self):
        return self.matriculas.count()


# =====================================================================
# 5. PROCESO: Matrícula y Nota
# =====================================================================
class Matricula(ModeloBase):
    estudiante = models.ForeignKey(
        Estudiante, on_delete=models.PROTECT, related_name="matriculas", verbose_name="Estudiante"
    )
    seccion = models.ForeignKey(Seccion, on_delete=models.PROTECT, related_name="matriculas", verbose_name="Sección")
    fecha = models.DateField("Fecha de matrícula", default=timezone.localdate)

    class Meta:
        verbose_name = "Matrícula"
        verbose_name_plural = "Matrículas"
        ordering = ["-fecha"]
        constraints = [
            models.UniqueConstraint(fields=["estudiante", "seccion"], name="matricula_unica"),
        ]

    def __str__(self):
        return f"{self.estudiante} → {self.seccion}"

    def clean(self):
        """Valida que el curso pertenezca a la carrera del estudiante y haya cupo."""
        if not self.estudiante_id or not self.seccion_id:
            return
        if self.seccion.curso.carrera_id != self.estudiante.carrera_id:
            raise ValidationError("El curso no pertenece a la carrera del estudiante.")
        ocupados = self.seccion.matriculas.exclude(pk=self.pk).count()
        if ocupados >= self.seccion.cupo:
            raise ValidationError(f"La sección no tiene cupo disponible ({self.seccion.cupo} estudiantes).")


class Nota(ModeloBase):
    matricula = models.OneToOneField(
        Matricula, on_delete=models.CASCADE, related_name="nota", verbose_name="Matrícula"
    )
    n1 = models.DecimalField("Nota 1", max_digits=5, decimal_places=2, default=0, validators=VALIDAR_NOTA)
    n2 = models.DecimalField("Nota 2", max_digits=5, decimal_places=2, default=0, validators=VALIDAR_NOTA)
    n3 = models.DecimalField("Nota 3", max_digits=5, decimal_places=2, default=0, validators=VALIDAR_NOTA)
    promedio = models.DecimalField("Promedio", max_digits=5, decimal_places=2, default=0, editable=False)
    estado = models.CharField(
        "Estado", max_length=10, choices=EstadoNota.choices, default=EstadoNota.REPROBADO, editable=False
    )

    class Meta:
        verbose_name = "Nota"
        verbose_name_plural = "Notas"

    def __str__(self):
        return f"{self.matricula.estudiante} · {self.promedio} ({self.get_estado_display()})"

    def save(self, *args, **kwargs):
        """Calcula el promedio y asigna estado aprobado/reprobado antes de guardar."""
        self.promedio = ((self.n1 + self.n2 + self.n3) / 3).quantize(Decimal("0.01"))
        self.estado = EstadoNota.APROBADO if self.promedio >= NOTA_MINIMA_APROBACION else EstadoNota.REPROBADO
        super().save(*args, **kwargs)


# =====================================================================
# 6. TUTORÍAS Y ESTÁNDAR DE CALIFICACIONES
# =====================================================================
class Tutoria(ModeloBase):
    estudiante = models.ForeignKey(
        Estudiante, on_delete=models.PROTECT, related_name="tutorias", verbose_name="Estudiante"
    )
    profesor = models.ForeignKey(
        Profesor, on_delete=models.PROTECT, related_name="tutorias", verbose_name="Docente"
    )
    curso = models.ForeignKey(
        Curso, on_delete=models.PROTECT, related_name="tutorias", verbose_name="Asignatura", null=True, blank=True
    )
    tema = models.CharField("Tema de consulta", max_length=200)
    fecha = models.DateField("Fecha", default=timezone.localdate)
    hora = models.TimeField("Hora", null=True, blank=True)
    modalidad = models.CharField(
        "Modalidad", max_length=15, choices=ModalidadTutoria.choices, default=ModalidadTutoria.PRESENCIAL
    )
    estado = models.CharField(
        "Estado", max_length=15, choices=EstadoTutoria.choices, default=EstadoTutoria.PROGRAMADA
    )
    observaciones = models.TextField("Observaciones / Acuerdos", blank=True)

    class Meta:
        verbose_name = "Tutoría"
        verbose_name_plural = "Tutorías"
        ordering = ["-fecha", "-id"]

    def __str__(self):
        return f"{self.tema} · {self.estudiante} ({self.get_estado_display()})"


class EstandarCalificacion(ModeloBase):
    """Escala estándar de calificaciones (ej. Excelente, Muy Bueno, Bueno, Reprobado)."""

    nombre = models.CharField("Categoría", max_length=50, unique=True)
    equivalencia = models.CharField("Equivalencia", max_length=20)
    nota_minima = models.DecimalField("Nota mínima", max_digits=5, decimal_places=2, validators=VALIDAR_NOTA)
    nota_maxima = models.DecimalField("Nota máxima", max_digits=5, decimal_places=2, validators=VALIDAR_NOTA)
    aprueba = models.BooleanField("Aprueba", default=True)
    descripcion = models.CharField("Descripción", max_length=200, blank=True)

    class Meta:
        verbose_name = "Estándar de calificación"
        verbose_name_plural = "Estándares de calificación"
        ordering = ["-nota_maxima"]

    def __str__(self):
        return f"{self.nombre} ({self.equivalencia}): {self.nota_minima} - {self.nota_maxima}"

    def clean(self):
        if self.nota_minima is not None and self.nota_maxima is not None and self.nota_minima > self.nota_maxima:
            raise ValidationError({"nota_maxima": "La nota máxima debe ser mayor o igual a la nota mínima."})
