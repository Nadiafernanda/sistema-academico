# =====================================================================
# academico/management/commands/poblar_datos.py
# =====================================================================
from datetime import date, time, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from academico.models import (
    Carrera,
    Curso,
    EstandarCalificacion,
    EstadoTutoria,
    Estudiante,
    Facultad,
    Jornada,
    Matricula,
    ModalidadTutoria,
    Nota,
    PerfilUsuario,
    Periodo,
    Profesor,
    RolUsuario,
    Seccion,
    Semestre,
    Tutoria,
    Universidad,
)


class Command(BaseCommand):
    help = "Puebla la base de datos con datos de prueba para el sistema académico."

    def handle(self, *args, **options):
        # Usuarios de prueba con roles
        admin_user, created = User.objects.get_or_create(
            username="admin",
            defaults={"email": "admin@unemi.edu.ec", "is_staff": True, "is_superuser": True},
        )
        if created:
            admin_user.set_password("admin1234")
            admin_user.save()
        PerfilUsuario.objects.get_or_create(usuario=admin_user, defaults={"rol": RolUsuario.ADMINISTRADOR})

        docente_user, created = User.objects.get_or_create(
            username="docente1",
            defaults={"email": "dverap@unemi.edu.ec", "first_name": "Daniel", "last_name": "Vera Paredes"},
        )
        if created:
            docente_user.set_password("docente1234")
            docente_user.save()
        PerfilUsuario.objects.get_or_create(usuario=docente_user, defaults={"rol": RolUsuario.DOCENTE})

        est_user, created = User.objects.get_or_create(
            username="estudiante1",
            defaults={"email": "ana.perez@unemi.edu.ec", "first_name": "Ana", "last_name": "Pérez"},
        )
        if created:
            est_user.set_password("estudiante1234")
            est_user.save()
        PerfilUsuario.objects.get_or_create(usuario=est_user, defaults={"rol": RolUsuario.ESTUDIANTE})

        # Universidades
        unemi, _ = Universidad.objects.get_or_create(
            nombre="Universidad Estatal de Milagro",
            defaults={"siglas": "UNEMI", "ciudad": "Milagro", "user": admin_user},
        )
        ug, _ = Universidad.objects.get_or_create(
            nombre="Universidad de Guayaquil",
            defaults={"siglas": "UG", "ciudad": "Guayaquil", "user": admin_user},
        )

        # Facultades
        fci, _ = Facultad.objects.get_or_create(
            universidad=unemi,
            nombre="Facultad Ciencias e Ingenierías",
            defaults={"decano": "Dr. Roberto Mendoza", "user": admin_user},
        )
        face, _ = Facultad.objects.get_or_create(
            universidad=unemi,
            nombre="Facultad Ciencias Sociales, Educación Comercial y Derecho",
            defaults={"decano": "Dra. Lucía Zambrano", "user": admin_user},
        )
        fcmf, _ = Facultad.objects.get_or_create(
            universidad=ug,
            nombre="Ciencias Matemáticas y Físicas",
            defaults={"decano": "Ing. Marcos Salcedo", "user": admin_user},
        )

        # Carreras
        c_sof, _ = Carrera.objects.get_or_create(
            codigo="SOF",
            defaults={"facultad": fci, "nombre": "Software en Modalidad Presencial", "duracion_semestres": 8, "user": admin_user},
        )
        c_ti, _ = Carrera.objects.get_or_create(
            codigo="TIC",
            defaults={"facultad": fci, "nombre": "Tecnologías de la Información", "duracion_semestres": 8, "user": admin_user},
        )
        c_adm, _ = Carrera.objects.get_or_create(
            codigo="ADM",
            defaults={"facultad": face, "nombre": "Administración de Empresas", "duracion_semestres": 8, "user": admin_user},
        )

        # Semestres
        s1, _ = Semestre.objects.get_or_create(numero=1, defaults={"nombre": "Primer Semestre", "user": admin_user})
        s2, _ = Semestre.objects.get_or_create(numero=2, defaults={"nombre": "Segundo Semestre", "user": admin_user})
        s3, _ = Semestre.objects.get_or_create(numero=3, defaults={"nombre": "Tercer Semestre", "user": admin_user})
        s4, _ = Semestre.objects.get_or_create(numero=4, defaults={"nombre": "Cuarto Semestre", "user": admin_user})

        # Periodo activo
        p_act, _ = Periodo.objects.get_or_create(
            nombre="2026-2",
            defaults={"fecha_inicio": date(2026, 9, 1), "fecha_fin": date(2027, 2, 28), "activo": True, "user": admin_user},
        )
        Periodo.objects.get_or_create(
            nombre="2026-1",
            defaults={"fecha_inicio": date(2026, 4, 1), "fecha_fin": date(2026, 8, 31), "activo": False, "user": admin_user},
        )

        # Cursos
        cursos_data = [
            ("SOF-101", "Programación Orientada a Objetos", c_sof, s4, 4),
            ("SOF-102", "Estructura de Datos", c_sof, s3, 4),
            ("SOF-103", "Base de Datos Relacionales", c_sof, s4, 3),
            ("TIC-101", "Redes y Telecomunicaciones", c_ti, s2, 4),
            ("TIC-102", "Sistemas Operativos", c_ti, s3, 3),
            ("ADM-101", "Contabilidad General", c_adm, s1, 3),
        ]
        cursos = []
        for cod, nom, car, sem, cred in cursos_data:
            c, _ = Curso.objects.get_or_create(
                codigo=cod,
                defaults={"nombre": nom, "carrera": car, "semestre": sem, "creditos": cred, "user": admin_user},
            )
            cursos.append(c)

        # Profesores
        prof1, _ = Profesor.objects.get_or_create(
            cedula="0911111111",
            defaults={
                "usuario": docente_user,
                "nombres": "Daniel Alexander",
                "apellidos": "Vera Paredes",
                "email": "dverap@unemi.edu.ec",
                "titulo": "Mg. en Ingeniería de Software",
                "user": admin_user,
            },
        )
        prof2, _ = Profesor.objects.get_or_create(
            cedula="0922222222",
            defaults={
                "nombres": "Wilmer José",
                "apellidos": "Gavilánez Rodríguez",
                "email": "wgavilanesr@unemi.edu.ec",
                "titulo": "Ing. en Sistemas Computacionales",
                "user": admin_user,
            },
        )
        prof3, _ = Profesor.objects.get_or_create(
            cedula="0933333333",
            defaults={
                "nombres": "Fernanda",
                "apellidos": "Guerrero Parra",
                "email": "fguerrero@unemi.edu.ec",
                "titulo": "Mg. en Administración",
                "user": admin_user,
            },
        )

        # Secciones
        sec1, _ = Seccion.objects.get_or_create(
            curso=cursos[0], periodo=p_act, paralelo="A1", jornada=Jornada.DIURNA,
            defaults={"profesor": prof1, "cupo": 30, "user": admin_user},
        )
        sec2, _ = Seccion.objects.get_or_create(
            curso=cursos[0], periodo=p_act, paralelo="B1", jornada=Jornada.NOCTURNA,
            defaults={"profesor": prof2, "cupo": 25, "user": admin_user},
        )
        sec3, _ = Seccion.objects.get_or_create(
            curso=cursos[1], periodo=p_act, paralelo="A1", jornada=Jornada.DIURNA,
            defaults={"profesor": prof1, "cupo": 30, "user": admin_user},
        )
        sec4, _ = Seccion.objects.get_or_create(
            curso=cursos[2], periodo=p_act, paralelo="A1", jornada=Jornada.NOCTURNA,
            defaults={"profesor": prof2, "cupo": 30, "user": admin_user},
        )
        sec5, _ = Seccion.objects.get_or_create(
            curso=cursos[3], periodo=p_act, paralelo="A1", jornada=Jornada.DIURNA,
            defaults={"profesor": prof2, "cupo": 28, "user": admin_user},
        )
        sec6, _ = Seccion.objects.get_or_create(
            curso=cursos[5], periodo=p_act, paralelo="A1", jornada=Jornada.DIURNA,
            defaults={"profesor": prof3, "cupo": 35, "user": admin_user},
        )

        # Estudiantes (15 estudiantes)
        est_lista = [
            ("0912345678", "Ana", "Pérez Gómez", c_sof, est_user),
            ("0923456789", "Luis", "Mora Castro", c_sof, None),
            ("0934567890", "Eva", "Ruiz Salazar", c_sof, None),
            ("0945678901", "Carlos", "Méndez Vega", c_sof, None),
            ("0956789012", "Sofía", "López Herrera", c_sof, None),
            ("0967890123", "Mateo", "García León", c_sof, None),
            ("0978901234", "Valentina", "Torres Díaz", c_sof, None),
            ("0989012345", "Diego", "Sánchez Mora", c_sof, None),
            ("0990123456", "Camila", "Ortega Cruz", c_ti, None),
            ("0901234567", "Andrés", "Reyes Flores", c_ti, None),
            ("0911223344", "Paula", "Vargas Silva", c_ti, None),
            ("0922334455", "Javier", "Jiménez Paz", c_adm, None),
            ("0933445566", "Lucía", "Navarro Ríos", c_adm, None),
            ("0944556677", "Gabriel", "Cordero Luna", c_adm, None),
            ("0955667788", "Mariana", "Benítez Solís", c_sof, None),
        ]
        estudiantes = []
        for idx, (ced, nom, ape, car, usr) in enumerate(est_lista):
            est, _ = Estudiante.objects.get_or_create(
                cedula=ced,
                defaults={
                    "usuario": usr,
                    "nombres": nom,
                    "apellidos": ape,
                    "email": f"{nom.lower()}.{ape.split()[0].lower()}@unemi.edu.ec",
                    "telefono": f"099{1000000 + idx}",
                    "fecha_nacimiento": date(2003, (idx % 12) + 1, (idx % 25) + 1),
                    "carrera": car,
                    "user": admin_user,
                },
            )
            estudiantes.append(est)

        # Matrículas y Notas variadas
        matriculas_notas = [
            (estudiantes[0], sec1, (95, 92, 98)),  # Mejor promedio
            (estudiantes[0], sec3, (90, 94, 91)),
            (estudiantes[0], sec4, (88, 92, 90)),
            (estudiantes[1], sec2, (60, 65, 58)),  # Reprobado
            (estudiantes[1], sec3, (72, 70, 75)),
            (estudiantes[2], sec1, (82, 85, 80)),
            (estudiantes[2], sec4, (78, 76, 84)),
            (estudiantes[3], sec1, (55, 60, 50)),  # Reprobado
            (estudiantes[3], sec3, (68, 70, 69)),  # Reprobado (69.00)
            (estudiantes[4], sec2, (88, 84, 86)),
            (estudiantes[4], sec4, (91, 89, 87)),
            (estudiantes[5], sec1, (75, 72, 74)),
            (estudiantes[6], sec2, (80, 78, 82)),
            (estudiantes[7], sec3, (45, 52, 50)),  # Nota más baja
            (estudiantes[8], sec5, (85, 88, 84)),
            (estudiantes[9], sec5, (70, 71, 69)),
            (estudiantes[10], sec5, (92, 90, 89)),
            (estudiantes[11], sec6, (76, 78, 74)),
            (estudiantes[12], sec6, (84, 86, 82)),
            (estudiantes[13], sec6, (62, 64, 60)),
            (estudiantes[14], sec1, (89, 87, 91)),
        ]
        for est, sec, (n1, n2, n3) in matriculas_notas:
            mat, created_m = Matricula.objects.get_or_create(
                estudiante=est,
                seccion=sec,
                defaults={"fecha": date.today() - timedelta(days=5), "user": admin_user},
            )
            if created_m or not hasattr(mat, "nota"):
                Nota.objects.get_or_create(
                    matricula=mat,
                    defaults={"n1": Decimal(n1), "n2": Decimal(n2), "n3": Decimal(n3), "user": admin_user},
                )

        # Estándares de calificación
        estandares = [
            ("Excelente", "A", Decimal("90.00"), Decimal("100.00"), True, "Rendimiento sobresaliente"),
            ("Muy Bueno", "B", Decimal("80.00"), Decimal("89.99"), True, "Dominio sólido de la asignatura"),
            ("Bueno", "C", Decimal("70.00"), Decimal("79.99"), True, "Cumple con el mínimo de aprobación"),
            ("Regular / Supletorio", "D", Decimal("50.00"), Decimal("69.99"), False, "No alcanza el mínimo requerido (70)"),
            ("Deficiente", "F", Decimal("0.00"), Decimal("49.99"), False, "Reprobación directa"),
        ]
        for nom, eq, nmin, nmax, apr, desc in estandares:
            EstandarCalificacion.objects.get_or_create(
                nombre=nom,
                defaults={
                    "equivalencia": eq,
                    "nota_minima": nmin,
                    "nota_maxima": nmax,
                    "aprueba": apr,
                    "descripcion": desc,
                    "user": admin_user,
                },
            )

        # Tutorías
        tutorias_data = [
            (estudiantes[1], prof1, cursos[0], "Refuerzo en Herencia y Polimorfismo en Python/Django", date.today(), time(15, 0), ModalidadTutoria.PRESENCIAL, EstadoTutoria.PROGRAMADA),
            (estudiantes[3], prof2, cursos[0], "Resolución de ejercicios CRUD con Vistas Basadas en Clases", date.today() + timedelta(days=1), time(17, 30), ModalidadTutoria.VIRTUAL, EstadoTutoria.PROGRAMADA),
            (estudiantes[0], prof1, cursos[1], "Revisión de proyecto integrador y optimización ORM", date.today() - timedelta(days=2), time(10, 0), ModalidadTutoria.PRESENCIAL, EstadoTutoria.REALIZADA),
        ]
        for est, prof, cur, tema, fec, hor, mod, estado in tutorias_data:
            Tutoria.objects.get_or_create(
                estudiante=est,
                profesor=prof,
                tema=tema,
                defaults={
                    "curso": cur,
                    "fecha": fec,
                    "hora": hor,
                    "modalidad": mod,
                    "estado": estado,
                    "observaciones": "Sesión registrada en el plan de acompañamiento académico.",
                    "user": admin_user,
                },
            )

        self.stdout.write(self.style.SUCCESS("¡Datos de prueba poblados correctamente!"))
