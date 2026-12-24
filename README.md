# 🧺 Lavandería Exprés

**Aplicación de escritorio para la gestión de boletas y generación automatizada de notas de entrega.**

Lavandería Exprés es una aplicación desarrollada en Python que facilita el procesamiento de comprobantes electrónicos en PDF y la generación de notas complementarias de entrega para los clientes de una lavandería.

El sistema permite importar varias boletas, extraer automáticamente su información, verificar los importes y generar documentos PDF personalizados con una presentación profesional.

---

## ✨ Funcionalidades principales

- **Importación de boletas:** selección de uno o varios archivos PDF.
- **Lectura automatizada:** extracción de datos mediante procesamiento de documentos PDF.
- **Validación de información:** comprobación de cantidades, importes, subtotales y totales.
- **Consulta de boletas:** visualización de la información extraída antes de generar documentos.
- **Generación de notas de entrega:** creación de documentos PDF en formato A4.
- **Numeración correlativa:** asignación y conservación del número de cada nota.
- **Nombres automatizados:** generación de nombres de archivo organizados por cliente, fecha y número de boleta.
- **Control de duplicados:** prevención de la sobrescritura de notas existentes.
- **Procesamiento múltiple:** generación de notas para varias boletas seleccionadas.
- **Interfaz gráfica:** navegación mediante una aplicación de escritorio desarrollada con PySide6.

## 🛠️ Tecnologías utilizadas

| Tecnología | Aplicación |
|---|---|
| Python | Lenguaje de programación |
| PySide6 | Interfaz gráfica de escritorio |
| PyMuPDF | Lectura y extracción de información de PDF |
| ReportLab | Generación de documentos PDF |
| Pillow | Procesamiento de imágenes |
| PyInstaller | Empaquetado de la aplicación para Windows |
| Git y GitHub | Control de versiones y alojamiento del código |

## 📁 Estructura del proyecto

```text
LavanderiaExpress/
│
├── app/
│   ├── config/
│   │   └── paths.py
│   │
│   ├── models/
│   │   └── receipt.py
│   │
│   ├── resources/
│   │   ├── logo_lavanderia.webp
│   │   └── lavanderia.ico
│   │
│   ├── services/
│   │   ├── pdf_reader.py
│   │   ├── pdf_parser.py
│   │   └── pdf_generator.py
│   │
│   └── ui/
│       ├── import_view.py
│       └── main_window.py
│
├── tests/
│   └── resultados/
│
├── main.py
├── requirements.txt
├── requirements-build.txt
├── test_generator.py
├── test_parser.py
├── test_paths.py
├── .gitignore
└── README.md
```

**Nota:** `tests/resultados/` se utiliza para almacenar los PDF generados durante las pruebas. Los archivos de resultados no forman parte del código fuente publicado.

## ⚙️ Instalación y ejecución

### Requisitos

- Windows 10 u 11.
- Python compatible con las versiones de las dependencias especificadas.
- Git instalado.

### 1. Clonar el repositorio

```powershell
git clone https://github.com/codeaaron494/Lavanderia-Expres---Nota-de-entrega.git
```

### 2. Ingresar al proyecto

```powershell
cd Lavanderia-Expres---Nota-de-entrega
```

### 3. Crear un entorno virtual

```powershell
python -m venv .venv
```

### 4. Activar el entorno virtual

En PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 5. Actualizar pip

```powershell
python -m pip install --upgrade pip
```

### 6. Instalar las dependencias

```powershell
python -m pip install -r requirements.txt
```

### 7. Ejecutar la aplicación

```powershell
python main.py
```

## 📄 Generación de notas de entrega

Los documentos generados contienen:

- Identificación de la lavandería.
- Número correlativo de nota de entrega.
- Información del cliente.
- Fecha de emisión.
- Número de boleta asociada.
- Detalle de prendas y servicios.
- Cantidades, precios e importes.
- Subtotal, redondeo y total.
- Observaciones y condiciones aplicables al servicio de lavado al kilo.

Las notas de entrega son documentos complementarios y **no sustituyen los comprobantes electrónicos emitidos**.

## 📂 Almacenamiento de documentos

La aplicación utiliza las siguientes ubicaciones predeterminadas de Windows:

| Recurso | Ubicación |
|---|---|
| Importación de boletas | Carpeta Descargas |
| Notas generadas | Documentos/LavanderiaExpress/notas_generadas |
| Numeración correlativa | Documentos/LavanderiaExpress/note_counter.json |

Los archivos originales de las boletas se mantienen separados de las notas generadas.

## 🧪 Pruebas

El proyecto incluye scripts independientes para verificar la extracción de información y la generación de notas de entrega.

Los scripts reciben la ruta del PDF que se desea procesar.

### Prueba del lector y parser

```powershell
python test_parser.py "RUTA_DEL_ARCHIVO.pdf"
```

### Prueba del generador de notas

```powershell
python test_generator.py "RUTA_DEL_ARCHIVO.pdf"
```

Los documentos generados durante esta prueba se guardan en:

```text
tests/resultados/
```

Estas pruebas utilizan un número de nota de prueba y no modifican la numeración correlativa de producción.

## 📦 Generación del ejecutable

Para generar una versión ejecutable para Windows se utiliza PyInstaller.

### 1. Instalar las dependencias de compilación

```powershell
python -m pip install -r requirements-build.txt
```

### 2. Generar el ejecutable

```powershell
python -m PyInstaller --noconfirm --clean --onefile --windowed --name LavanderiaExpress --icon "app/resources/lavanderia.ico" --add-data "app/resources/logo_lavanderia.webp;app/resources" main.py
```

### 3. Ubicación del ejecutable

Una vez finalizado el proceso, el archivo estará disponible en:

```text
dist/LavanderiaExpress.exe
```

El ejecutable incorpora el icono de Lavandería Exprés y el recurso gráfico utilizado para generar las notas PDF.

## 🔒 Privacidad y seguridad

Los documentos de los clientes, las boletas originales y las notas de entrega generadas no deben publicarse en el repositorio.

El archivo `.gitignore` excluye los entornos virtuales, archivos temporales, documentos PDF, resultados de pruebas y otros archivos locales que no forman parte del código fuente.

Se recomienda utilizar comprobantes ficticios o anonimizados al compartir ejemplos y realizar pruebas públicas.

## 🚀 Estado del proyecto

**Versión inicial funcional.**

Actualmente se encuentran implementados y probados los módulos de lectura, extracción, validación y generación de notas de entrega, así como la interfaz gráfica y el empaquetado como ejecutable para Windows.

El proyecto continúa en desarrollo y podrá incorporar nuevas funcionalidades de gestión y seguimiento.

---

**Desarrollado para Lavandería Exprés.**

*Tecnología al servicio de una mejor gestión.*