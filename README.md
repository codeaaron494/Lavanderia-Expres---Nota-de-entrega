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
- **Interfaz gráfica:** navegación sencilla mediante una aplicación de escritorio.

## 🛠️ Tecnologías utilizadas

| Tecnología | Aplicación |
|---|---|
| Python | Lenguaje de programación |
| PySide6 | Interfaz gráfica de escritorio |
| PyMuPDF | Lectura y extracción de texto de PDF |
| ReportLab | Generación de documentos PDF |
| Pillow | Procesamiento de imágenes e iconos |
| PyInstaller | Empaquetado de la aplicación para Windows |
| Git y GitHub | Control de versiones y almacenamiento del código |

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
├── main.py
├── requirements.txt
├── crear_icono.py
├── test_generator.py
├── test_parser.py
├── test_paths.py
└── .gitignore
```

## ⚙️ Instalación y ejecución

### Requisitos

- Windows 10 u 11.
- Python instalado.
- Git instalado.

### 1. Clonar el repositorio

```bash
git clone https://github.com/codeaaron494/Lavanderia-Expres---Nota-de-entrega.git
```

### 2. Ingresar al proyecto

```bash
cd Lavanderia-Expres---Nota-de-entrega
```

### 3. Crear un entorno virtual

```bash
python -m venv .venv
```

### 4. Activar el entorno virtual

En PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 5. Instalar dependencias

```bash
python -m pip install -r requirements.txt
```

### 6. Ejecutar la aplicación

```bash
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

La aplicación utiliza las carpetas predeterminadas de Windows:

| Recurso | Ubicación |
|---|---|
| Importación de boletas | Descargas |
| Notas generadas | Documentos/LavanderiaExpress/notas_generadas |
| Numeración correlativa | Documentos/LavanderiaExpress/note_counter.json |

Los archivos originales de las boletas se mantienen separados de las notas generadas.

## 📦 Generación del ejecutable

Para crear una versión ejecutable para Windows se utiliza PyInstaller:

```powershell
python -m PyInstaller --noconfirm --clean --onefile --windowed --name LavanderiaExpress --icon "app/resources/lavanderia.ico" --add-data "app/resources/logo_lavanderia.webp;app/resources" main.py
```

El ejecutable se encontrará en:

```text
dist/LavanderiaExpress.exe
```

## 🧪 Pruebas

El proyecto cuenta con scripts independientes para verificar:

- Extracción de información de boletas.
- Lectura y procesamiento de documentos PDF.
- Generación de notas de entrega.
- Configuración de las rutas de importación y exportación.

## 🔒 Privacidad y seguridad

Los documentos de los clientes, las boletas originales y las notas de entrega generadas no deben publicarse en el repositorio.

El archivo `.gitignore` excluye los entornos virtuales, archivos temporales, documentos PDF y otros archivos locales que no forman parte del código fuente.

## 🚀 Estado del proyecto

**Versión inicial funcional.**

Actualmente se encuentran implementados y probados los módulos de lectura, extracción, validación y generación de notas de entrega, así como la interfaz gráfica y el empaquetado como ejecutable para Windows.

El proyecto continúa en desarrollo y podrá incorporar nuevas funcionalidades de gestión y seguimiento.

---

**Desarrollado para Lavandería Exprés.**  
*Tecnología al servicio de una mejor gestión.*