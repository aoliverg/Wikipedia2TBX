import argparse
import bz2
import gzip
import os
import re
import sqlite3
import sys
import xml.etree.ElementTree as ET

# Expressions regulars per a categories del wikitext i tuples SQL
RE_CATEGORY = re.compile(r"\[\[Category:([^|\]]+)(?:\|[^\]]*)?\]\]", re.IGNORECASE)
RE_PAGE = re.compile(r"\((\d+),0,'((?:[^'\\]|\\.)*)'")
RE_LANGLINK = re.compile(r"\((\d+),'([^']*)','((?:[^'\\]|\\.)*)'\)")


def unescape_sql(text):
    return text.replace("\\'", "'").replace('\\"', '"').replace("\\\\", "\\")


def init_db(db_path):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Optimitzacions de velocitat per a insercions massives
    cur.execute("PRAGMA synchronous = OFF;")
    cur.execute("PRAGMA journal_mode = MEMORY;")
    cur.execute("PRAGMA cache_size = -64000;")  # 64 MB de memòria cau

    cur.execute("""
        CREATE TABLE entry (
            entry_id TEXT PRIMARY KEY,
            title TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE category (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_id TEXT,
            category TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE translation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_id TEXT,
            translation TEXT,
            lang TEXT
        )
    """)
    conn.commit()
    return conn


def process_articles_and_categories(dump_path, conn):
    cur = conn.cursor()
    batch_entries = []
    batch_categories = []
    batch_size = 10000
    total_articles = 0

    print(f"[1/3] Processant articles i categories des de {dump_path}...")

    with bz2.open(dump_path, "rb") as f:
        context = ET.iterparse(f, events=("end",))
        for event, elem in context:
            tag = elem.tag.split("}")[-1]

            if tag == "page":
                ns_elem = elem.find("./{*}ns")
                # Només espai de noms principal (0) i sense redireccions
                if ns_elem is not None and ns_elem.text == "0":
                    if elem.find("./{*}redirect") is None:
                        title_elem = elem.find("./{*}title")
                        text_elem = elem.find("./{*}revision/{*}text")

                        if title_elem is not None and text_elem is not None and text_elem.text:
                            raw_title = title_elem.text.strip()
                            entry_id = raw_title.replace(" ", "_")
                            wikitext = text_elem.text

                            batch_entries.append((entry_id, raw_title))

                            for cat in RE_CATEGORY.findall(wikitext):
                                clean_cat = cat.strip()
                                if clean_cat:
                                    batch_categories.append((entry_id, clean_cat))

                            total_articles += 1

                            if len(batch_entries) >= batch_size:
                                cur.executemany(
                                    "INSERT OR IGNORE INTO entry (entry_id, title) VALUES (?, ?)",
                                    batch_entries
                                )
                                cur.executemany(
                                    "INSERT INTO category (entry_id, category) VALUES (?, ?)",
                                    batch_categories
                                )
                                conn.commit()
                                batch_entries.clear()
                                batch_categories.clear()
                                print(f"   Articles processats: {total_articles}", end="\r")

                elem.clear()

    if batch_entries:
        cur.executemany("INSERT OR IGNORE INTO entry (entry_id, title) VALUES (?, ?)", batch_entries)
        cur.executemany("INSERT INTO category (entry_id, category) VALUES (?, ?)", batch_categories)
        conn.commit()

    print(f"\n   Total d'articles i categories inserits: {total_articles}")


def load_page_map(page_sql_gz):
    print(f"[2/3] Carregant mapa d'identificadors des de {page_sql_gz}...")
    page_map = {}
    with gzip.open(page_sql_gz, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("INSERT INTO `page`"):
                for match in RE_PAGE.finditer(line):
                    page_id = int(match.group(1))
                    page_title = unescape_sql(match.group(2))
                    page_map[page_id] = page_title
    print(f"   Total d'entrades carregades al mapa: {len(page_map)}")
    return page_map


def process_langlinks(langlinks_sql_gz, page_map, conn, target_langs=None):
    cur = conn.cursor()
    batch = []
    batch_size = 25000
    inserted = 0

    print(f"[3/3] Important enllaços interlingüístics des de {langlinks_sql_gz}...")
    with gzip.open(langlinks_sql_gz, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("INSERT INTO `langlinks`"):
                for match in RE_LANGLINK.finditer(line):
                    page_id = int(match.group(1))
                    lang = match.group(2)

                    if target_langs and lang not in target_langs:
                        continue

                    entry_id = page_map.get(page_id)
                    if entry_id:
                        translation = unescape_sql(match.group(3)).strip()
                        if translation:
                            batch.append((entry_id, translation, lang))

                if len(batch) >= batch_size:
                    cur.executemany(
                        "INSERT INTO translation (entry_id, translation, lang) VALUES (?, ?, ?)",
                        batch
                    )
                    conn.commit()
                    inserted += len(batch)
                    batch.clear()
                    print(f"   Traduccions inserides: {inserted}", end="\r")

    if batch:
        cur.executemany(
            "INSERT INTO translation (entry_id, translation, lang) VALUES (?, ?, ?)",
            batch
        )
        conn.commit()
        inserted += len(batch)

    print(f"\n   Total de traduccions inserides: {inserted}")


def build_database(articles_bz2, page_sql_gz, langlinks_sql_gz, db_path, target_langs):
    conn = init_db(db_path)

    # Pas 1: Articles i categories
    process_articles_and_categories(articles_bz2, conn)

    # Pas 2: Mapa page_id -> entry_id
    page_map = load_page_map(page_sql_gz)

    # Pas 3: Traduccions (enllaços interlingüístics)
    process_langlinks(langlinks_sql_gz, page_map, conn, target_langs)

    # Pas 4: Creació d'índexs
    print("Creant índexs per optimitzar les cerques...")
    cur = conn.cursor()
    cur.execute("CREATE INDEX idx_category ON category(category);")
    cur.execute("CREATE INDEX idx_translation_entry_lang ON translation(entry_id, lang);")
    conn.commit()
    conn.close()
    print(f"Procés finalitzat! Base de dades desada a '{db_path}'.")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Genera la base de dades SQLite per a Wikipedia2TBX a partir dels dumps oficials de la Viquipèdia.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Exemples d'ús:
  # Importar només els idiomes seleccionats (recomanat):
  python create_wikipedia2tbx_db.py enwiki-20261201-pages-articles.xml.bz2 enwiki-20261201-page.sql.gz enwiki-20261201-langlinks.sql.gz -l ca:es:fr:de:it

  # Importar tots els idiomes disponibles i desar amb un nom personalitzat:
  python create_wikipedia2tbx_db.py enwiki-20261201-pages-articles.xml.bz2 enwiki-20261201-page.sql.gz enwiki-20261201-langlinks.sql.gz -o wiki_2026.db
"""
    )

    parser.add_argument(
        "articles_dump",
        help="Camí al fitxer d'articles de la Viquipèdia (ex: enwiki-20261201-pages-articles.xml.bz2)"
    )
    parser.add_argument(
        "page_dump",
        help="Camí al fitxer SQL de pàgines (ex: enwiki-20261201-page.sql.gz)"
    )
    parser.add_argument(
        "langlinks_dump",
        help="Camí al fitxer SQL d'enllaços interlingüístics (ex: enwiki-20261201-langlinks.sql.gz)"
    )
    parser.add_argument(
        "-l", "--langs",
        default=None,
        help="Codis d'idioma separats per dos punts a importar (ex: ca:es:fr:de). Si s'omet, s'importen tots els idiomes."
    )
    parser.add_argument(
        "-o", "--output",
        default="wikipedia2tbx_database",
        help="Nom o camí de la base de dades SQLite de sortida (per defecte: wikipedia2tbx_database)"
    )

    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    # Comprovació prèvia que els fitxers d'entrada existeixen
    for filepath in (args.articles_dump, args.page_dump, args.langlinks_dump):
        if not os.path.isfile(filepath):
            print(f"Error: No s'ha trobat el fitxer '{filepath}'.", file=sys.stderr)
            sys.exit(1)

    langs_filter = set(args.langs.split(":")) if args.langs else None

    build_database(
        articles_bz2=args.articles_dump,
        page_sql_gz=args.page_dump,
        langlinks_sql_gz=args.langlinks_dump,
        db_path=args.output,
        target_langs=langs_filter
    )
