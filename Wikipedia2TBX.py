import os
import sqlite3
import sys
import urllib.request
from xml.sax.saxutils import escape

DB_NAME = "wikipedia2tbx_database"
DB_URL = "https://huggingface.co/datasets/aoliverg/wikipedia2tbx/resolve/main/wikipedia2tbx_database"

# Equivalences between 2-letter and 3-letter ISO codes
LANG_MAP = {
    "en": "eng",
    "ca": "cat",
    "es": "spa",
    "fr": "fra",
    "de": "deu",
    "it": "ita",
    "pt": "por",
    "gl": "glg",
    "eu": "eus",
}


def download_database(url, dest_path):
    print(f"\nDownloading database from Hugging Face:\n{url}")
    temp_path = dest_path + ".part"

    def progress_hook(block_num, block_size, total_size):
        downloaded = block_num * block_size
        if total_size > 0:
            percent = min(downloaded * 100 / total_size, 100)
            mb_down = downloaded / (1024 * 1024)
            mb_total = total_size / (1024 * 1024)
            print(f"\rProgress: {percent:5.1f}% ({mb_down:,.1f} / {mb_total:,.1f} MB)", end="", flush=True)
        else:
            mb_down = downloaded / (1024 * 1024)
            print(f"\rDownloaded: {mb_down:,.1f} MB", end="", flush=True)

    try:
        urllib.request.urlretrieve(url, temp_path, reporthook=progress_hook)
        os.replace(temp_path, dest_path)
        print(f"\nDatabase successfully downloaded to '{dest_path}'.\n")
    except Exception as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        print(f"\nError downloading the database: {e}", file=sys.stderr)
        sys.exit(1)


def ensure_database():
    if not os.path.isfile(DB_NAME):
        print(f"Database file '{DB_NAME}' was not found in the current directory.")
        answer = input(
            "Do you want to download it now from Hugging Face? (~3.6 GB) [y/N]: "
        ).strip().lower()

        if answer in ("y", "yes"):
            download_database(DB_URL, DB_NAME)
        else:
            print(
                "Aborted. You can manually download the database from:\n"
                f"  {DB_URL}\n"
                f"and place it in the same folder as this program as '{DB_NAME}'."
            )
            sys.exit(0)


def main():
    if len(sys.argv) < 4:
        print("Usage:   python Wikipedia2TBX.py subjects langs TBXFile")
        print("Example: python Wikipedia2TBX.py Linguistics:Phonetics en:ca:es output.tbx")
        sys.exit(1)

    ensure_database()

    subjects = sys.argv[1].split(":")
    langs = sys.argv[2].split(":")
    file_TBX = sys.argv[3]

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    with open(file_TBX, "w", encoding="utf-8") as TBXf:
        TBXf.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        TBXf.write('<martif type="TBX" xml:lang="en">\n')
        TBXf.write("<text>\n")
        TBXf.write("<body>\n")

        cont2 = 0
        for subject in subjects:
            cur.execute("""
                SELECT c.entry_id 
                FROM category c
                JOIN cat_dict d ON c.cat_id = d.id
                WHERE d.name = ?;
            """, (subject,))

            for (eid,) in cur.fetchall():
                cont2 += 1
                TBXf.write(f'   <termEntry id="{cont2}">\n')
                TBXf.write(f'      <descrip type="subjectField">{escape(subject)}</descrip>\n')

                for lang in langs:
                    translation = None
                    db_lang = LANG_MAP.get(lang, lang)

                    if db_lang == "eng":
                        cur.execute(
                            "SELECT COALESCE(title, REPLACE(slug, '_', ' ')) FROM entry WHERE id = ?;",
                            (eid,)
                        )
                        row = cur.fetchone()
                        if row:
                            translation = row[0]
                    else:
                        cur.execute(
                            "SELECT translation FROM translation WHERE entry_id = ? AND lang IN (?, ?);",
                            (eid, db_lang, lang)
                        )
                        row = cur.fetchone()
                        if row:
                            translation = row[0]

                    if translation:
                        print(translation, lang, subject)
                        TBXf.write(f'      <langSet xml:lang="{escape(lang)}">\n')
                        TBXf.write("         <tig>\n")
                        TBXf.write(f"            <term>{escape(translation)}</term>\n")
                        TBXf.write("         </tig>\n")
                        TBXf.write("      </langSet>\n")

                TBXf.write("   </termEntry>\n")

        TBXf.write("</body>\n")
        TBXf.write("</text>\n")
        TBXf.write("</martif>\n")

    conn.close()


if __name__ == "__main__":
    main()
