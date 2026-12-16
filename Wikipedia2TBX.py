import sqlite3
import sys
from xml.sax.saxutils import escape

if len(sys.argv) < 4:
    print("Usage:   python Wikipedia2TBX.py subjects langs TBXFile")
    sys.exit()

subjects = sys.argv[1].split(":")
langs = sys.argv[2].split(":")
file_TBX = sys.argv[3]

conn = sqlite3.connect("wikipedia2tbx_database")
cur = conn.cursor()

with open(file_TBX, "w", encoding="utf-8") as TBXf:
    TBXf.write('<?xml version="1.0" encoding="UTF-8"?>\n')
    TBXf.write('<martif type="TBX" xml:lang="en">\n')
    TBXf.write("<text>\n")
    TBXf.write("<body>\n")
    
    cont2 = 0
    for subject in subjects:
        cur.execute("SELECT entry_id FROM category WHERE category = ?;", (subject,))
        for (eid,) in cur.fetchall():
            cont2 += 1
            TBXf.write(f'   <termEntry id="{cont2}">\n')
            TBXf.write(f'      <descrip type="subjectField">{escape(subject)}</descrip>\n')
            
            for lang in langs:
                translation = None
                
                # Accepta tant "en" com "eng" per a l'idioma base
                if lang in ("en", "eng"):
                    cur.execute("SELECT title FROM entry WHERE entry_id = ?;", (eid,))
                    row = cur.fetchone()
                    if row:
                        translation = row[0]
                else:
                    cur.execute(
                        "SELECT translation FROM translation WHERE entry_id = ? AND lang = ?;",
                        (eid, lang)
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
