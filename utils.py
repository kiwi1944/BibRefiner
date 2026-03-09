import re
import json
from difflib import SequenceMatcher
from crossref.restful import Works
from bibtexparser.bwriter import BibTexWriter

class MyBibTexWriter(BibTexWriter):
    def _entry_to_bibtex(self, entry):
        bibtex_str = f"@{entry['ENTRYTYPE']}{{{entry['ID']},\n"

        # output fields in the order specified by display_order
        if self.display_order:
            for field in self.display_order:
                if field in entry:
                    bibtex_str += f"  {field}={{{entry[field]}}},\n"

        # then output any remaining fields
        for field, value in entry.items():
            if field in ["ENTRYTYPE", "ID"]:
                continue
            if self.display_order and field in self.display_order:
                continue
            bibtex_str += f"  {field}={{{value}}},\n"

        bibtex_str = bibtex_str.rstrip(",\n") + "\n}\n"
        return bibtex_str


def fix_title_case(text):
    # load abbreviations
    with open('config.txt', 'r', encoding='utf-8') as f:
        loaded_data = json.load(f)
        TITLE_ABBREVIATIONS = loaded_data["TITLE_ABBREVIATIONS"]

    # Step 1: protect the first word if it is followed by a colon
    def first_word_repl(m):
        word = m.group(1)
        return f"{{{word}}}:"
    text = re.sub(r'^(\b[\w\-]+\b):', first_word_repl, text)

    # Step 2: capitalize the first letter of the word following a colon
    def capitalize_after_colon(m):
        leading = m.group(1)
        word = m.group(2)
        return f"{leading}{word[0].upper()}{word[1:]}"
    text = re.sub(r'(:\s*)([a-zA-Z][\w\-]*)', capitalize_after_colon, text)

    # Step 3: process each word in the title, handling abbreviations and capitalization
    def repl(match):
        word = match.group(0)

        # process hyphenated words
        if '-' in word:
            parts = word.split('-')
            processed_parts = []
            for part in parts:
                lw = part.lower()
                if lw in TITLE_ABBREVIATIONS:
                    processed_parts.append(f"{{{TITLE_ABBREVIATIONS[lw]}}}")
                elif any(c.isupper() for c in part[1:]) or sum(1 for c in part if c.isupper()) >= 2:
                    processed_parts.append(f"{{{part}}}")
                else:
                    processed_parts.append(part)
            return '-'.join(processed_parts)

        # normal single word processing
        lw = word.lower()
        if lw in TITLE_ABBREVIATIONS:
            return f"{{{TITLE_ABBREVIATIONS[lw]}}}"
        if any(c.isupper() for c in word[1:]) or sum(1 for c in word if c.isupper()) >= 2:
            return f"{{{word}}}"
        return word

    result = re.sub(r'\b[\w\-]+\b', repl, text)

    # Step 4: process words that are already in {{}} to remove the extra layer of braces
    result = re.sub(r'\{\{([^{}]+)\}\}', r'{\1}', result)

    # Step 5: replace specific patterns for Cramér-Rao
    result = re.sub(r'\bCram(\{\\\'e\}r)-Rao\b', r'{C}ram\1-{R}ao', result)
    result = re.sub(r'\bCramer-Rao\b', r'{C}ramer-{R}ao', result)

    return result


def query_crossref_for_metadata(title):
    # retrieve abbreviations and other config data
    cleaned_title = clean_title_for_query(title)
    print(f"  [-] Retrieving metadata for: \"{cleaned_title[:60]}...\"")
    
    try:
        works = Works()
        results = works.query(bibliographic=cleaned_title)

        if results:
            # find the first item with title similarity > 0.95 among the top 5 results
            count = 0
            for item in results:
                similarity_score = simple_similarity(item['title'][0].lower(), cleaned_title.lower())
                # match the title with a high similarity score
                if similarity_score > 0.95:
                    aitem = item
                    break
                count += 1
                if count >= 5:
                    print("  [!] Cannot find a sufficiently similar title in the top 5 results from Crossref API.")
                    return None
            item = aitem

            # capture container type and title
            if item.get('type') and 'proceedings' in item['type'].lower():
                container_type = 'booktitle'
            else:
                container_type = 'journal'
            container_title = None
            if item.get('short-container-title'):
                container_title = item['short-container-title'][0]
            elif item.get('container-title'):
                container_title = item['container-title'][0]
                container_title = abbreviate_container_title(container_title, container_type)



            # process year, month information
            date_keys = ['published', 'created'] # define the list of fields to check in order of priority
            month_list = ['Jan. ', 'Feb. ', 'Mar. ', 'Apr. ', 'May ', 'Jun. ', 'Jul. ', 'Aug. ', 'Sep. ', 'Oct. ', 'Nov. ', 'Dec. '] # list of month abbreviations
            year = None  # initialize

            for key in date_keys:
                date_info = item.get(key)
                
                # examine if date_info is valid and contains date-parts
                if not date_info or not date_info.get('date-parts') or not date_info['date-parts'][0]:
                    continue
                parts = date_info['date-parts'][0]
                
                if len(parts) >= 2: # if it has both year and month, use the month-year format; if it only has year, use the year only
                    year = month_list[parts[1] - 1] + str(parts[0])  # like "Jan. 2023"
                    break  # break the loop once we get a valid date
                elif key == 'created' and len(parts) >= 1: # only use year from 'created' field
                    year = str(parts[0])
                    break

            if container_type == 'journal' and not item.get('volume') and not item.get('issue'):
                year = 'early access, ' + year  # mark it as early access if it's journal but does not have volume and issue information

            # process page and article number information
            del_page_flag = False
            pages = item.get('page')
            if not pages and item.get('article-number'):
                year = year + ', Art. no. ' + str(item['article-number'])
                del_page_flag = True # if no pages information is found and article number is available, mark for deletion if pages information existed originally


            result = {
                'container_title': container_title,
                'container_type': container_type,
                'year': year,
                'volume': item.get('volume'),
                'number': item.get('issue'),
                'pages': pages,
                'del_page_flag': del_page_flag
            }
            return result

        else:
            print("  [X] Crossref API does not return any results for this title")
            return None
        
    except Exception as e:
        print(f"  [!] Error occurred while querying: {e}")
        return None


def clean_title_for_query(title):
    # remove braces and extra spaces for better querying
    cleaned_title = title.replace('{', '').replace('}', '')
    cleaned_title = ' '.join(cleaned_title.split())
    return cleaned_title


def simple_similarity(str1, str2):
    # calculate similarity ratio between two strings
    return SequenceMatcher(None, str1, str2).ratio()


def abbreviate_container_title(text, container_type):
    # load abbreviations and other config data
    with open('config.txt', 'r', encoding='utf-8') as f:
        loaded_data = json.load(f)
        JOURNAL_ABBR = loaded_data["JOURNAL_ABBR"]
        EXPLICIT_SUFFIX_MAP = loaded_data["EXPLICIT_SUFFIX_MAP"]
        PRESERVE_PHRASES = set(loaded_data["PRESERVE_PHRASES"])
        STOPWORDS = set(loaded_data["STOPWORDS"])
    
    # Step 1: special handling for journal: remove parentheses and their content, and extra spaces; for booktitle, we will handle the parentheses content later to avoid affecting the abbreviations inside the parentheses
    if container_type == 'journal':
        text = re.sub(r'\([^)]*\)', '', text)
        text = re.sub(r'\s{2,}', ' ', text).strip()

    # Step 2: special handling for booktitle
    bracket_map = {}
    if container_type == 'booktitle':

        # Step 2.2: protect the content inside parentheses by replacing them with placeholders, and store the mapping in bracket_map for later restoration
        def replace_bracket(m):
            placeholder = f"__BRACKET{len(bracket_map)}__"
            bracket_map[placeholder] = m.group(0)
            return placeholder
        text = re.sub(r'\([^)]*\)', replace_bracket, text)

        # Step 2.3: delete year information in booktitle to avoid confusion
        text = re.sub(r'\b(19|20)\d{2}\b', '', text)
        text = re.sub(r'\s{2,}', ' ', text).strip()

    # Step 3: replace preserved phrases with placeholders, then restore them later to avoid accidental modification
    placeholder_map = {}
    sorted_phrases = sorted(PRESERVE_PHRASES, key=len, reverse=True)
    text_working = text
    for i, phrase in enumerate(sorted_phrases):
        placeholder = f"__PHRASE{i}__"
        if phrase in text_working:
            text_working = text_working.replace(phrase, placeholder)
            placeholder_map[placeholder] = phrase

    # Step 4: process each word in the text, handling abbreviations and capitalization
    words = text_working.split()
    abbr = []

    for w in words:
        # Step 4.1: use the placeholder if the word matches any preserved phrase or bracket content
        if w in bracket_map:
            abbr.append(bracket_map[w])
            continue
        if w in placeholder_map:
            abbr.append(placeholder_map[w])
            continue

        # Step 4.2: clean the word and force it to lowercase
        word_clean = re.sub(r'[^\w]', '', w)
        word_lower = word_clean.lower()

        # Step 4.3: adverbs, prepositions, and other meaningless words should not appear in the abbreviated journal/booktitle
        if word_lower in STOPWORDS:
            continue

        # Step 4.4: examine if the cleaned word matches any key in JOURNAL_ABBR (case-insensitive), and replace it with the corresponding abbreviation; if the cleaned word does not match, but its abbreviation matches, also replace it to avoid errors caused by already abbreviated words; if no match is found, keep the original word but capitalize the first letter
        matched = None
        for key in JOURNAL_ABBR:
            if key.lower() == word_lower:
                matched = JOURNAL_ABBR[key]
                break
            if re.sub(r'[^\w]', '', JOURNAL_ABBR[key]).lower() == word_lower:
                matched = JOURNAL_ABBR[key]
                break

        if matched:
            abbr.append(matched)
        else:
            if word_clean:
                abbr.append(word_clean.capitalize())

    # Step 5: add "Proc." at the beginning of booktitle
    if container_type == 'booktitle':
        first_word = next((w for w in abbr if w.strip()), None)
        if not first_word or re.sub(r'[^\w]', '', first_word) != "Proc":
            abbr.insert(0, "Proc.")

    result = ' '.join(abbr)

    # Step 6: add explicit suffixes for certain conferences
    if result[-1] != ')': # only add suffix if it is not already included in the parentheses
        for key, suffix in EXPLICIT_SUFFIX_MAP.items():
            if key in result and suffix not in result:
                result = f"{result} {suffix}"
                break  # only add one suffix

    return result

