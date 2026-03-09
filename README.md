# ⚡ DV Inspector

**DV Inspector** es una herramienta de escritorio para **análisis forense e inspección de archivos digitales**.

Permite analizar archivos antes de abrirlos o compartirlos para detectar:

* metadata oculta
* contenido sospechoso
* macros
* scripts
* datos sensibles
* indicadores de phishing
* posibles riesgos de seguridad

El análisis es **100% estático**.
La aplicación **nunca ejecuta el archivo analizado**.

Este proyecto fue desarrollado como parte de mi **portafolio personal de ingeniería y ciberseguridad**.

---

# 🔎 Características Principales

## Análisis Forense de Archivos

DV Inspector puede detectar:

* metadata oculta
* comentarios y revisiones
* texto oculto
* objetos incrustados
* scripts o código embebido
* enlaces externos
* palabras clave sensibles

---

## Análisis de Ejecutables

Para archivos:

```
.exe
.dll
```

La herramienta analiza:

* entropía del binario
* APIs peligrosas importadas
* URLs embebidas
* indicadores anti-debug
* strings sospechosos

Todo el análisis se realiza **sin ejecutar el archivo**.

---

## Análisis de Emails

DV Inspector puede analizar archivos:

```
.eml
.msg
```

Detecta indicadores comunes de **phishing** como:

* Reply-To diferente al remitente
* URLs sospechosas
* adjuntos peligrosos
* IPs de origen
* cabeceras del email
* contenido HTML oculto

---

## Detección de Datos Sensibles

La herramienta busca patrones como:

* passwords
* API keys
* tokens
* JWT
* tarjetas de crédito
* números de seguro social
* claves privadas

Esto ayuda a detectar **fugas accidentales de información**.

---

# 🧰 Herramientas Forenses Incluidas

DV Inspector incluye varias utilidades integradas:

### 📝 Extractor de Strings

Extrae texto legible de archivos binarios:

* URLs
* emails
* direcciones IP
* rutas de archivos
* keywords sospechosas

---

### 🧬 Detector de Esteganografía

Detecta posibles datos ocultos en imágenes:

* análisis LSB
* prueba Chi-cuadrado
* datos después del final del archivo
* inconsistencias en tamaño/dimensión

---

### 🗂 Visor de Estructura

Permite explorar la estructura interna de archivos como:

```
DOCX
XLSX
PPTX
ZIP
```

---

### 🖼 Extractor de Imágenes

Extrae todas las imágenes incrustadas dentro de documentos.

---

### 🔍 Comparador de Archivos

Permite comparar dos versiones del mismo archivo para detectar cambios.

---

### 📋 Visor de Macros VBA

Extrae y muestra el código VBA de documentos Office con macros.

Resalta funciones peligrosas como:

```
Shell
CreateObject
URLDownloadToFile
AutoOpen
```

---

# 📁 Tipos de Archivo Soportados

| Categoría            | Formatos       |
| -------------------- | -------------- |
| Documentos           | PDF, DOCX, ODT |
| Hojas de cálculo     | XLSX           |
| Presentaciones       | PPTX           |
| Archivos comprimidos | ZIP, JAR       |
| Imágenes             | JPG, PNG       |
| Web                  | HTML           |
| Emails               | EML, MSG       |
| Ejecutables          | EXE, DLL       |
| Datos estructurados  | XML, JSON      |

---

# 🧠 Sistema de Riesgo

Cada archivo recibe un **puntaje de riesgo entre 0 y 100** basado en indicadores detectados.

Ejemplo de factores:

| Factor detectado      | Puntaje |
| --------------------- | ------- |
| Macros VBA            | +30     |
| Ejecutable en ZIP     | +25     |
| Entropía muy alta     | +25     |
| Scripts detectados    | +20     |
| Indicador de phishing | +20     |
| Keywords sensibles    | +12     |

Clasificación:

```
0 – 20   Bajo
21 – 55  Medio
56 – 100 Alto
```

---

# 🖥 Interfaz

La interfaz incluye:

* barra de herramientas principal
* panel de información del archivo
* tabla de hallazgos
* panel de detalles
* dashboard de estadísticas

Los paneles son **redimensionables** para ajustar el espacio de trabajo.

---

# 🧪 Capacidades de Análisis

DV Inspector puede realizar:

* análisis de documentos
* análisis de ejecutables
* inspección de emails
* detección de esteganografía
* análisis de metadata
* detección de datos sensibles
* generación de hashes

Todos los análisis se realizan **localmente**.

---

# 🧹 Limpieza de Metadata

La herramienta puede generar una **versión limpia de un archivo** eliminando:

* metadata del autor
* comentarios
* revisiones
* EXIF de imágenes

El archivo original **nunca se modifica**.

---

# 📊 Reportes

Los resultados del análisis pueden exportarse como:

* PDF
* TXT
* JSON

Los reportes incluyen:

* información del archivo
* nivel de riesgo
* hallazgos detectados
* metadata extraída

---

# 🧰 Instalación

Requisitos:

```
Python 3.10+
```

Instalar dependencias:

```bash
pip install -r requirements.txt
pip install tkinterdnd2 oletools
```

Ejecutar la aplicación:

```bash
python main.py
```

---

# ⚡ Uso desde Línea de Comandos

DV Inspector también puede usarse desde la terminal:

```bash
python main.py scan archivo.pdf
python main.py scan malware.exe
python main.py scan config.json --json
```

---

# 📦 Crear Ejecutable (.EXE)

Puedes empaquetar la aplicación como ejecutable portable.

Instalar PyInstaller:

```bash
pip install pyinstaller
```

Generar ejecutable:

```bash
pyinstaller build_exe.spec
```

El ejecutable se generará en:

```
dist/DVInspector.exe
```

---

# 🔐 Privacidad y Seguridad

DV Inspector:

* no ejecuta archivos
* no sube archivos a internet
* no transmite datos
* funciona completamente offline

Todo el análisis se realiza **localmente en el equipo del usuario**.

---

# 🛠 Tecnologías Utilizadas

* Python
* Tkinter / CustomTkinter
* oletools
* PyMuPDF
* Pillow
* NumPy
* ReportLab
* tkinterdnd2

---

# 👨‍💻 Autor

Daniel Vega

Proyecto personal de portafolio enfocado en:

* ciberseguridad
* análisis forense digital
* desarrollo de aplicaciones en Python

---

# ⚠ Aviso

Esta herramienta fue creada para:

* educación
* investigación
* análisis de archivos

No debe utilizarse para actividades ilegales o sin autorización.


