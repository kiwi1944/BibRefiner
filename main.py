import time
import bibtexparser
from bibtexparser.bparser import BibTexParser
from utils import MyBibTexWriter, fix_title_case, query_crossref_for_metadata


def process_bib_file(file_path, output_bib_file):
    # read the original bib file and parse it into bib_database
    print(f"\n--- Processing file: {file_path} ---")
    with open(file_path, 'r', encoding='utf-8') as bibfile:
        parser = BibTexParser(common_strings=True)
        bib_database = bibtexparser.load(bibfile, parser=parser)

    # process each entry in bib_database
    for entry in bib_database.entries:

        # process title
        title = entry.get('title')
        if not title:
            print(f"  [!] entry '{entry['ID']}' lacks title information and cannot be processed. Please check.")
            continue
        else:
            print(f"\n  [-] Processing entry '{entry['ID']}' (Original title: \"{title[:60]}...\")")
            entry['title'] = fix_title_case(title)
            print(f"  [✓] Successfully updated: title")
        
        # process volume, number, pages, year
        time.sleep(1)
        metadata = query_crossref_for_metadata(title)

        if metadata:
            updated_fields = []

            if metadata['container_type'] == 'booktitle' and metadata.get('container_title'):
                entry['booktitle'] = metadata['container_title']
                updated_fields.append('booktitle')
                if 'journal' in entry: del entry['journal']
                if 'organization' in entry: del entry['organization']
            elif metadata['container_type'] == 'journal' and metadata.get('container_title'):
                entry['journal'] = metadata['container_title']
                updated_fields.append('journal')

            if metadata.get('year'):
                entry['year'] = str(metadata['year'])
                updated_fields.append('year')
            if metadata.get('volume'):
                entry['volume'] = str(metadata['volume'])
                updated_fields.append('volume')
            if metadata.get('number'):
                entry['number'] = str(metadata['number'])
                updated_fields.append('number')

            if metadata.get('pages'):
                entry['pages'] = str(metadata['pages']).replace('-', '--')
                updated_fields.append('pages')
            elif 'pages' in entry and metadata['del_page_flag']:
                del entry['pages']
                # if it does not get page field, but get art. no field, then we can also delete the page field
            
            if updated_fields:
                print(f"  [✓] Successfully updated: {', '.join(updated_fields)}")
            else:
                print("  [!] No updates were made.")

    # after processing all entries, write back to output_bib_file
    writer = MyBibTexWriter()
    writer.display_order = ('title', 'author', 'journal', 'booktitle', 'volume', 'number', 'pages', 'year', 'publisher')
    writer.order_entries_by = None
    writer.indent = '  '
    writer.comma_first = False
    writer.align_values = False
    writer.entry_separator = '\n\n'
    with open(output_bib_file, 'w', encoding='utf-8') as bibfile:
        bibfile.write(writer.write(bib_database))
    print(f"\n--- [✓] Successfully wrote updated data to: {output_bib_file} ---")



if __name__ == "__main__":
    input_bib_file = './ref_example.bib'
    output_bib_file = './ref_example_modified.bib'
    process_bib_file(input_bib_file, output_bib_file)
    print(f"\n--- All operations completed! ---")
