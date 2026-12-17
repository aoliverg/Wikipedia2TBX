import argparse
import bz2
import gzip
import os
import re
import sqlite3
import sys
import xml.etree.ElementTree as ET

# Expressions regulars per a categories del wikitext i tuples SQL (admet espais opcionals)
RE_CATEGORY = re.compile(r"\[\[Category:([^|\]]+)(?:\|[^\]]*)?\]\]", re.IGNORECASE)
RE_PAGE = re.compile(r"\(\s*(\d+)\s*,\s*0\s*,\s*'((?:[^'\\]|\\.)*)'")
RE_LANGLINK = re.compile(r"\(\s*(\d+)\s*,\s*'([^']*)'\s*,\s*'((?:[^'\\]|\\.)*)'\s*\)")


def unescape_sql(text):
    return text.replace("\\'", "'").replace('\\"', '"').replace("\\\\", "\\")


def init_db(db_path):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Mida de pàgina gran (32 KB) per reduir sobrecàrrega i millorar compressió
    cur.execute("PRAGMA page_size = 32768;")
    cur.execute("PRAGMA synchronous = OFF;")
    cur.execute("PRAGMA journal_mode = MEMORY;")
    cur.execute("PRAGMA cache_size = -128000;")

    # Taula d'articles amb clau numèrica compacta
    cur.execute("""
        CREATE TABLE entry (
            id INTEGER PRIMARY KEY,
            slug TEXT UNIQUE,
            title TEXT
        );
    """)

    # Diccionari de categories per no repetir textos
    cur.execute("""
        CREATE TABLE cat_dict (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        );
    """)

    # Relació article <-> categoria només amb enters (sense id autoincrement)
    cur.execute("""
        CREATE TABLE category (
            entry_id INTEGER,
            cat_id INTEGER
        );
    """)

    # Traduccions apuntant a l'enter entry_id
    cur.execute("""
        CREATE TABLE translation (
            entry_id INTEGER,
            lang TEXT,
            translation TEXT
        );
    """)

    conn.commit()
    return conn


def process_all(articles_bz2, page_sql_gz, langlinks_sql_gz, db_path, target_langs):
    conn = init_db(db_path)
    cur = conn.cursor()

    slug_to_id = {}
    cat_to_id = {}
    next_entry_id = 1
    next_cat_id = 1

    batch_entries = []
    batch_cats_dict = []
    batch_cat_links = []
    batch_size = 20000

    # --- PAS 1: Articles i categories des de l'XML ---
    print(f"[1/3] Processant articles i categories des de {articles_bz2}...")
    with bz2.open(articles_bz2, "rb") as f:
        context = ET.iterparse(f, events=("end",))
        for event, elem in context:
            tag = elem.tag.split("}")[-1]
            if tag == "page":
                ns_elem = elem.find("./{*}ns")
                if ns_elem is not None and ns_elem.text == "0":
                    if elem.find("./{*}redirect") is None:
                        title_elem = elem.find("./{*}title")
                        text_elem = elem.find("./{*}revision/{*}text")

                        if title_elem is not None and text_elem is not None and text_elem.text:
                            raw_title = title_elem.text.strip()
                            slug = raw_title.replace(" ", "_")

                            # Evita duplicats que provoquen UNIQUE constraint failed: entry.slug
                            if slug in slug_to_id:
                                elem.clear()
                                continue

                            wikitext = text_elem.text
                            eid = next_entry_id
                            next_entry_id += 1
                            slug_to_id[slug] = eid

                            # Si title == slug, estalviem espai desant NULL
                            stored_title = None if raw_title == slug else raw_title
                            batch_entries.append((eid, slug, stored_title))

                            for cat in RE_CATEGORY.findall(wikitext):
                                clean_cat = cat.strip()
                                if clean_cat:
                                    cid = cat_to_id.get(clean_cat)
                                    if cid is None:
                                        cid = next_cat_id
                                        next_cat_id += 1
                                        cat_to_id[clean_cat] = cid
                                        batch_cats_dict.append((cid, clean_cat))
                                    batch_cat_links.append((eid, cid))

                            if len(batch_entries) >= batch_size:
                                cur.executemany(
                                    "INSERT OR IGNORE INTO entry (id, slug, title) VALUES (?, ?, ?)",
                                    batch_entries
                                )
                                if batch_cats_dict:
                                    cur.executemany(
                                        "INSERT OR IGNORE INTO cat_dict (id, name) VALUES (?, ?)",
                                        batch_cats_dict
                                    )
                                cur.executemany(
                                    "INSERT INTO category (entry_id, cat_id) VALUES (?, ?)",
                                    batch_cat_links
                                )
                                conn.commit()
                                batch_entries.clear()
                                batch_cats_dict.clear()
                                batch_cat_links.clear()
                                print(f"   Articles processats: {eid}", end="\r")
                elem.clear()

    if batch_entries:
        cur.executemany("INSERT OR IGNORE INTO entry (id, slug, title) VALUES (?, ?, ?)", batch_entries)
        if batch_cats_dict:
            cur.executemany("INSERT OR IGNORE INTO cat_dict (id, name) VALUES (?, ?)", batch_cats_dict)
        cur.executemany("INSERT INTO category (entry_id, cat_id) VALUES (?, ?)", batch_cat_links)
        conn.commit()
    print(f"\n   Total d'articles: {next_entry_id - 1} | Categories úniques: {next_cat_id - 1}")

    # --- PAS 2: Mapa page_id -> entry_id (amb suport multi-línia per a INSERT INTO) ---
    print(f"[2/3] Mapejant identificadors de pàgina des de {page_sql_gz}...")
    wiki_page_to_eid = {}
    in_insert = False
    with gzip.open(page_sql_gz, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("INSERT INTO `page`"):
                in_insert = True
                for match in RE_PAGE.finditer(line):
                    page_id = int(match.group(1))
                    slug = unescape_sql(match.group(2))
                    eid = slug_to_id.get(slug)
                    if eid is not None:
                        wiki_page_to_eid[page_id] = eid
                if line.rstrip().endswith(";"):
                    in_insert = False
                continue

            if in_insert:
                for match in RE_PAGE.finditer(line):
                    page_id = int(match.group(1))
                    slug = unescape_sql(match.group(2))
                    eid = slug_to_id.get(slug)
                    if eid is not None:
                        wiki_page_to_eid[page_id] = eid
                if line.rstrip().endswith(";"):
                    in_insert = False

    # Alliberem memòria abans del pas final
    slug_to_id.clear()
    cat_to_id.clear()
    print(f"   Pàgines mapejades: {len(wiki_page_to_eid)}")

    # --- PAS 3: Traduccions des de langlinks.sql.gz (amb suport multi-línia per a INSERT INTO) ---
    print(f"[3/3] Important traduccions des de {langlinks_sql_gz}...")
    batch_trans = []
    inserted = 0
    in_insert = False
    with gzip.open(langlinks_sql_gz, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("INSERT INTO `langlinks`"):
                in_insert = True
                for match in RE_LANGLINK.finditer(line):
                    page_id = int(match.group(1))
                    lang = match.group(2)
                    if target_langs and lang not in target_langs:
                        continue
                    eid = wiki_page_to_eid.get(page_id)
                    if eid is not None:
                        translation = unescape_sql(match.group(3)).strip()
                        if translation:
                            batch_trans.append((eid, lang, translation))
                if line.rstrip().endswith(";"):
                    in_insert = False
                continue

            if in_insert:
                for match in RE_LANGLINK.finditer(line):
                    page_id = int(match.group(1))
                    lang = match.group(2)
                    if target_langs and lang not in target_langs:
                        continue
                    eid = wiki_page_to_eid.get(page_id)
                    if eid is not None:
                        translation = unescape_sql(match.group(3)).strip()
                        if translation:
                            batch_trans.append((eid, lang, translation))

                if len(batch_trans) >= 50000:
                    cur.executemany(
                        "INSERT INTO translation (entry_id, lang, translation) VALUES (?, ?, ?)",
                        batch_trans
                    )
                    conn.commit()
                    inserted += len(batch_trans)
                    batch_trans.clear()
                    print(f"   Traduccions inserides: {inserted}", end="\r")

                if line.rstrip().endswith(";"):
                    in_insert = False

    if batch_trans:
        cur.executemany(
            "INSERT INTO translation (entry_id, lang, translation) VALUES (?, ?, ?)",
            batch_trans
        )
        conn.commit()
        inserted += len(batch_trans)
    print(f"\n   Total de traduccions: {inserted}")

    # --- PAS 4: Índexs i compactació ---
    print("Creant índexs i compactant (VACUUM)...")
    cur.execute("CREATE INDEX idx_cat_links ON category(cat_id);")
    cur.execute("CREATE INDEX idx_trans_eid_lang ON translation(entry_id, lang);")
    conn.commit()
    cur.execute("VACUUM;")
    conn.close()

    size_mb = os.path.getsize(db_path) / (1024 * 1024)
    print(f"Base de dades finalitzada: '{db_path}' ({size_mb:.1f} MB)")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Genera la base de dades SQLite optimitzada per a Wikipedia2TBX a partir dels dumps oficials de la Viquipèdia.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Exemples d'ús:
  # Importar tots els idiomes disponibles:
  python create_wikipedia2tbx_db.py enwiki-20261201-pages-articles.xml.bz2 enwiki-20261201-page.sql.gz enwiki-20261201-langlinks.sql.gz

  # Importar només els idiomes seleccionats (recomanat per reduir la mida):
  python create_wikipedia2tbx_db.py enwiki-20261201-pages-articles.xml.bz2 enwiki-20261201-page.sql.gz enwiki-20261201-langlinks.sql.gz -l ca:es:fr:de:it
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
        help="Codis d'idioma separats per dos punts a importar (ex: ca:es:fr:de). Si s'omet, s'importen tots."
    )
    parser.add_argument(
        "-o", "--output",
        default="wikipedia2tbx_database",
        help="Nom o camí de la base de dades SQLite de sortida (per defecte: wikipedia2tbx_database)"
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    for filepath in (args.articles_dump, args.page_dump, args.langlinks_dump):
        if not os.path.isfile(filepath):
            print(f"Error: No s'ha trobat el fitxer '{filepath}'.", file=sys.stderr)
            sys.exit(1)

    langs_filter = set(args.langs.split(":")) if args.langs else None
    process_all(args.articles_dump, args.page_dump, args.langlinks_dump, args.output, langs_filter)
