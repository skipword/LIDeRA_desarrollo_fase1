"""Catálogo visual de líneas. No implica asignar integrantes a una línea."""
AREAS = [
    {'code': 'clima', 'name': 'Clima espacial', 'short': 'Clima espacial', 'descripcion': 'Estudio de la actividad solar, la radiación cósmica y sus efectos sobre el entorno terrestre y espacial.'},
    {'code': 'muo', 'name': 'Muografía', 'short': 'Muografía', 'descripcion': 'Exploración de estructuras y materiales mediante el estudio de muones producidos en la atmósfera.'},
    {'code': 'suelo', 'name': 'Humedad del suelo', 'short': 'Humedad del suelo', 'descripcion': 'Métodos de medición y análisis del contenido de agua en el suelo mediante técnicas físicas.'},
    {'code': 'inst', 'name': 'Instrumentación y tecnologías de detección', 'short': 'Instrumentación', 'descripcion': 'Diseño, desarrollo y aplicación de instrumentos para registrar señales y fenómenos físicos.'},
    {'code': 'sim', 'name': 'Entornos de simulación de alto rendimiento', 'short': 'Simulación HPC', 'descripcion': 'Modelación de fenómenos físicos y análisis de resultados mediante herramientas computacionales de alto rendimiento.'},
]
LINEA_CHOICES = [(area['code'], area['name']) for area in AREAS]
