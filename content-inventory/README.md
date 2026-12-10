# Current-site content inventory

Snapshot of https://temp.niravmachinesindia.com/ taken 10 Dec 2026, as the starting point for the redesign.

| File | What it is |
|---|---|
| `Nirav_Machines_India_Website_Inventory.xlsx` | The inventory workbook: products, spec tables, categories, images, navigation, page text, company info, site inventory, issues. Start with the **Overview** sheet. |
| `site-data.json` | The same data in structured form (products with spec tables as rows/cells, category tree, page content) for importing into the new site. |
| `scripts/` | `fetch.sh` downloads the site; `extract.py` turns it into `site-data.json`; `build_inventory.py` builds the workbook. |

Text is recorded exactly as published, including the site's own typos (notably "th" printed as "td" in 48 products). Corrections are suggested only in the notes and **Issues & Fixes** columns.

To regenerate:

```bash
scripts/fetch.sh /tmp/site
python3 -I scripts/extract.py /tmp/site /tmp/site-data.json
```

`build_inventory.py` also needs a tab-separated file of menu-link HTTP statuses (URL, status, empty-page flag).
