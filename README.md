# Wikipedia2TBX

[Català](#català) | [English](#english) | [Español](#español)

---

## Català

**Wikipedia2TBX** és una eina per extreure terminologia multilingüe de la Viquipèdia a partir d'una o diverses categories i exportar-la en format estàndard **TBX** (*TermBase eXchange*), llesta per importar a eines de traducció assistida per ordinador (TAO / CAT tools).

### 1. Descàrrega i execució ràpida

A l'apartat de **[Releases](../../releases)** d'aquest repositori trobaràs els **executables compilats (binaris)** per a **Windows**, **Linux** i **macOS** (no requereixen tenir Python instal·lat).

La **base de dades SQLite actualitzada** (`wikipedia2tbx_database`, ~3,6 GB) està allotjada a **[Hugging Face](https://huggingface.co/datasets/aoliverg/wikipedia2tbx/blob/main/wikipedia2tbx_database)** ([enllaç directe de descàrrega](https://huggingface.co/datasets/aoliverg/wikipedia2tbx/resolve/main/wikipedia2tbx_database)).

> **Descàrrega automàtica:** Si no tens el fitxer `wikipedia2tbx_database` a la mateixa carpeta quan executes el programa, **Wikipedia2TBX et preguntarà si vols descarregar-lo automàticament** des de Hugging Face. Només cal que confirmis (`y` / `yes`) i s'iniciarà la descàrrega amb una barra de progrés.

#### Passos per executar el programa:
1. Descarrega l'executable corresponent al teu sistema operatiu des de **[Releases](../../releases)**.
2. *(Opcional)* Si prefereixes descarregar la base de dades manualment, baixa `wikipedia2tbx_database` des de [Hugging Face](https://huggingface.co/datasets/aoliverg/wikipedia2tbx/resolve/main/wikipedia2tbx_database) i col·loca-la a la mateixa carpeta que l'executable.
3. Executa el programa des de la terminal indicant les temàtiques (categories), els codis d'idioma i el fitxer `.tbx` de sortida:

**Amb l'executable (Windows / Linux / macOS):**
```bash
# Windows
Wikipedia2TBX.exe "Linguistics" en:ca:es sortida.tbx

# Linux / macOS (dona permisos d'execució la primera vegada amb: chmod +x Wikipedia2TBX)
./Wikipedia2TBX "Linguistics" en:ca:es sortida.tbx
```

**Amb Python 3 (des del codi font):**
```bash
python Wikipedia2TBX.py "Linguistics" en:ca:es sortida.tbx
```

#### Paràmetres d'execució:
- **`subjects` (Temàtiques):** Corresponen exactament als noms de les **categories de la Viquipèdia en anglès** (sense el prefix `Category:`). Pots consultar i navegar per les categories disponibles a [Wikipedia:Contents/Categories](https://en.wikipedia.org/wiki/Wikipedia:Contents/Categories) o a [Special:CategoryTree](https://en.wikipedia.org/wiki/Special:CategoryTree). Si vols extreure múltiples categories alhora, separa-les per dos punts (`:`), per exemple: `"Linguistics:Phonetics:Semantics"`.
- **`langs`:** Codis d'idioma separats per dos punts (`:`). Admet codis de 2 lletres (`en`, `ca`, `es`, `fr`, `de`...) i de 3 lletres (`eng`, `cat`, `spa`...).
- **`TBXFile`:** Nom o ruta del fitxer TBX de sortida.

---

### 2. Creació de la base de dades des de zero

Si vols generar la teva pròpia base de dades actualitzada a partir dels bolcats (*dumps*) oficials de Wikimedia, utilitza l'script `create_wikipedia2tbx_db.py`.

#### Arxius necessaris
Descarrega aquests tres fitxers de la mateixa data des de [dumps.wikimedia.org/enwiki](https://dumps.wikimedia.org/enwiki/):
1. `enwiki-YYYYMMDD-pages-articles.xml.bz2` (articles i categories)
2. `enwiki-YYYYMMDD-page.sql.gz` (identificadors de pàgina)
3. `enwiki-YYYYMMDD-langlinks.sql.gz` (enllaços interlingüístics sincronitzats amb Wikidata)

#### Execució de l'script generador

```bash
# Exemple filtrant idiomes específics (recomanat per reduir la mida de la BD):
python create_wikipedia2tbx_db.py enwiki-20261201-pages-articles.xml.bz2 enwiki-20261201-page.sql.gz enwiki-20261201-langlinks.sql.gz -l ca:es:fr:de:it

# Exemple important tots els idiomes disponibles i especificant el nom de sortida:
python create_wikipedia2tbx_db.py enwiki-20261201-pages-articles.xml.bz2 enwiki-20261201-page.sql.gz enwiki-20261201-langlinks.sql.gz -o wikipedia2tbx_database
```

Consulta totes les opcions amb:
```bash
python create_wikipedia2tbx_db.py --help
```

---

## English

**Wikipedia2TBX** is a tool designed to extract multilingual terminology from Wikipedia based on one or more categories and export it into the standard **TBX** (*TermBase eXchange*) format, ready to be imported into Computer-Assisted Translation (CAT) tools.

### 1. Download and Quick Start

In the **[Releases](../../releases)** section of this repository, you will find **pre-compiled standalone binaries** for **Windows**, **Linux**, and **macOS** (no Python installation required).

The **up-to-date SQLite database** (`wikipedia2tbx_database`, ~3.6 GB) is hosted on **[Hugging Face](https://huggingface.co/datasets/aoliverg/wikipedia2tbx/blob/main/wikipedia2tbx_database)** ([direct download link](https://huggingface.co/datasets/aoliverg/wikipedia2tbx/resolve/main/wikipedia2tbx_database)).

> **Automatic download:** If the `wikipedia2tbx_database` file is not found in the same directory when you run the program, **Wikipedia2TBX will ask if you want to download it automatically** from Hugging Face. Simply confirm (`y` / `yes`) to start the download with a progress indicator.

#### How to run the program:
1. Download the binary for your operating system from **[Releases](../../releases)**.
2. *(Optional)* If you prefer to download the database manually, get `wikipedia2tbx_database` from [Hugging Face](https://huggingface.co/datasets/aoliverg/wikipedia2tbx/resolve/main/wikipedia2tbx_database) and place it in the same folder as the binary.
3. Run the program from your terminal specifying the target subjects (categories), language codes, and output `.tbx` file:

**Using the standalone binary (Windows / Linux / macOS):**
```bash
# Windows
Wikipedia2TBX.exe "Linguistics" en:ca:es output.tbx

# Linux / macOS (grant execution permissions the first time with: chmod +x Wikipedia2TBX)
./Wikipedia2TBX "Linguistics" en:ca:es output.tbx
```

**Using Python 3 (from source):**
```bash
python Wikipedia2TBX.py "Linguistics" en:ca:es output.tbx
```

#### Command-line arguments:
- **`subjects`:** Correspond directly to **English Wikipedia category names** (without the `Category:` prefix). You can browse and search available categories at [Wikipedia:Contents/Categories](https://en.wikipedia.org/wiki/Wikipedia:Contents/Categories) or [Special:CategoryTree](https://en.wikipedia.org/wiki/Special:CategoryTree). To extract multiple categories at once, separate them with colons (`:`), e.g., `"Linguistics:Phonetics:Semantics"`.
- **`langs`:** Language codes separated by colons (`:`). Supports both 2-letter (`en`, `ca`, `es`, `fr`, `de`...) and 3-letter (`eng`, `cat`, `spa`...) ISO codes.
- **`TBXFile`:** Path or filename for the generated TBX file.

---

### 2. Building the Database from Scratch

If you want to build your own custom or updated database directly from official Wikimedia dumps, use the `create_wikipedia2tbx_db.py` script.

#### Required Dump Files
Download the following three files from the same dump date at [dumps.wikimedia.org/enwiki](https://dumps.wikimedia.org/enwiki/):
1. `enwiki-YYYYMMDD-pages-articles.xml.bz2` (articles and categories)
2. `enwiki-YYYYMMDD-page.sql.gz` (page ID mappings)
3. `enwiki-YYYYMMDD-langlinks.sql.gz` (interlanguage links synced with Wikidata)

#### Running the Database Builder

```bash
# Filter specific languages (recommended to keep the database compact and fast):
python create_wikipedia2tbx_db.py enwiki-20261201-pages-articles.xml.bz2 enwiki-20261201-page.sql.gz enwiki-20261201-langlinks.sql.gz -l ca:es:fr:de:it

# Import all available languages and specify a custom output path:
python create_wikipedia2tbx_db.py enwiki-20261201-pages-articles.xml.bz2 enwiki-20261201-page.sql.gz enwiki-20261201-langlinks.sql.gz -o wikipedia2tbx_database
```

View all available options with:
```bash
python create_wikipedia2tbx_db.py --help
```

---

## Español

**Wikipedia2TBX** es una herramienta para extraer terminología multilingüe de Wikipedia a partir de una o varias categorías y exportarla en el formato estándar **TBX** (*TermBase eXchange*), lista para importarse en herramientas de traducción asistida por ordenador (TAO / CAT tools).

### 1. Descarga y ejecución rápida

En la sección de **[Releases](../../releases)** de este repositorio encontrarás los **ejecutables compilados (binarios)** para **Windows**, **Linux** y **macOS** (no requieren tener Python instalado).

La **base de datos SQLite actualizada** (`wikipedia2tbx_database`, ~3,6 GB) está alojada en **[Hugging Face](https://huggingface.co/datasets/aoliverg/wikipedia2tbx/blob/main/wikipedia2tbx_database)** ([enlace directo de descarga](https://huggingface.co/datasets/aoliverg/wikipedia2tbx/resolve/main/wikipedia2tbx_database)).

> **Descarga automática:** Si no tienes el archivo `wikipedia2tbx_database` en la misma carpeta al ejecutar el programa, **Wikipedia2TBX te preguntará si deseas descargarlo automáticamente** desde Hugging Face. Solo tienes que confirmar (`y` / `yes`) y se iniciará la descarga con una barra de progreso.

#### Pasos para ejecutar el programa:
1. Descarga el ejecutable correspondiente a tu sistema operativo desde **[Releases](../../releases)**.
2. *(Opcional)* Si prefieres descargar la base de datos manualmente, baja `wikipedia2tbx_database` desde [Hugging Face](https://huggingface.co/datasets/aoliverg/wikipedia2tbx/resolve/main/wikipedia2tbx_database) y colócala en la misma carpeta que el ejecutable.
3. Ejecuta el programa desde la terminal indicando las temáticas (categorías), los códigos de idioma y el archivo `.tbx` de salida:

**Con el ejecutable (Windows / Linux / macOS):**
```bash
# Windows
Wikipedia2TBX.exe "Linguistics" en:ca:es salida.tbx

# Linux / macOS (concede permisos de ejecución la primera vez con: chmod +x Wikipedia2TBX)
./Wikipedia2TBX "Linguistics" en:ca:es salida.tbx
```

**Con Python 3 (desde el código fuente):**
```bash
python Wikipedia2TBX.py "Linguistics" en:ca:es salida.tbx
```

#### Parámetros de ejecución:
- **`subjects` (Temáticas):** Corresponden exactamente a los nombres de las **categorías de Wikipedia en inglés** (sin el prefijo `Category:`). Puedes consultar y explorar las categorías disponibles en [Wikipedia:Contents/Categories](https://en.wikipedia.org/wiki/Wikipedia:Contents/Categories) o en [Special:CategoryTree](https://en.wikipedia.org/wiki/Special:CategoryTree). Para extraer varias categorías a la vez, sepáralas por dos puntos (`:`), por ejemplo: `"Linguistics:Phonetics:Semantics"`.
- **`langs`:** Códigos de idioma separados por dos puntos (`:`). Admite códigos de 2 letras (`en`, `ca`, `es`, `fr`, `de`...) y de 3 letras (`eng`, `cat`, `spa`...).
- **`TBXFile`:** Nombre o ruta del archivo TBX de salida.

---

### 2. Creación de la base de datos desde cero

Si deseas generar tu propia base de datos actualizada a partir de los volcados (*dumps*) oficiales de Wikimedia, utiliza el script `create_wikipedia2tbx_db.py`.

#### Archivos necesarios
Descarga estos tres archivos de la misma fecha desde [dumps.wikimedia.org/enwiki](https://dumps.wikimedia.org/enwiki/):
1. `enwiki-YYYYMMDD-pages-articles.xml.bz2` (artículos y categorías)
2. `enwiki-YYYYMMDD-page.sql.gz` (identificadores de página)
3. `enwiki-YYYYMMDD-langlinks.sql.gz` (enlaces interlingüísticos sincronizados con Wikidata)

#### Ejecución del script generador

```bash
# Ejemplo filtrando idiomas específicos (recomendado para reducir el tamaño de la BD):
python create_wikipedia2tbx_db.py enwiki-20261201-pages-articles.xml.bz2 enwiki-20261201-page.sql.gz enwiki-20261201-langlinks.sql.gz -l ca:es:fr:de:it

# Ejemplo importando todos los idiomas disponibles y especificando el nombre de salida:
python create_wikipedia2tbx_db.py enwiki-20261201-pages-articles.xml.bz2 enwiki-20261201-page.sql.gz enwiki-20261201-langlinks.sql.gz -o wikipedia2tbx_database
```

Consulta todas las opciones con:
```bash
python create_wikipedia2tbx_db.py --help
```
