
# BibRefiner

**BibRefiner** is a specialized Python-based utility designed to automate the cleaning, updating, and standardization of BibTeX files. It is specifically optimized for researchers submitting to **IEEE Communications Society (ComSoc)** journals and conferences, where strict adherence to citation formatting is required.

## 🚀 The Problem
When exporting BibTeX entries from sources like IEEE Xplore, Google Scholar, or DBLP, the metadata is often inconsistent or incomplete. This script solves common issues such as:
* **Case Sensitivity:** Titles losing mandatory capitalization (e.g., "UAV", "ISAC", "6G", "RIS").
* **Missing Fields:** Lack of `volume`, `number`, `pages`, or `year/month` information.
* **Inconsistent Naming:** Non-standard journal abbreviations or publisher strings.

## 🎯 Target Venues
This tool is especially tailored for major **IEEE Communications Society** publications, including but not limited to:
* **Journals:** IEEE TWC, TCOM, JSAC, CL, WCL.
* **Conferences:** IEEE ICC, GLOBECOM, WCNC, PIMRC.

## ✨ Features
* **Crossref Integration:** Automatically fetches high-quality metadata using the official Crossref API.
* **Field Recovery:** Restores missing volume, issue, page numbers, and publication dates.
* **IEEE Optimization:** Tailored logic to help BibTeX entries meet the rigorous standards of IEEE transactions and magazines, saving hours of manual searching and editing.

## 🛠️ Installation
Ensure you have Python installed, then install the required dependencies:

```bash
pip install bibtexparser==1.4.3
pip install crossrefapi==1.7.0
```

## 📖 Usage
* Place your source .bib file into the project root folder.

* Open main.py and update the file configurations:

```bash
input_bib_file = "your_input.bib"
output_bib_file = "refined_output.bib"
```

* Run the script:

```bash
python main.py
```

Note: A sample file named `ref_example.bib` is included in this repository. You can use it to test the script and verify if the output meets your formatting requirements before processing your own files.

## ⚠️ Important Notes
* **Backup Your Data:** Always create a backup of your original `.bib` file before running the script. The author is not responsible for any data loss.

* **Verify Results:** All metadata is fetched via the Crossref platform. While highly reliable, some entries in their database may contain errors or non-standard formatting. It is strongly recommended to perform a final manual check of the output file.

## 🤝 Contributing
If you find a bug or have suggestions for new feature, feel free to open an Issue or submit a Pull Request.
