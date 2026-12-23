
# Input Data and Google Drive Setup

The project files and input datasets are stored in the following Google Drive folder. This folder is used to access datasets, store Python code, and manage project files when running the notebook in Google Colab.

**Google Drive Project Folder:**  
[Space Liability Knowledge Graph – Project Drive](https://drive.google.com/drive/folders/17JdQLghXx-KbmWHfYY-ddaTgn6o5APsc?usp=sharing)

## Required Input Files

Put the following files in the project data directory before running the notebook from the beginning.

| File | Source |
|---|---|
| `satcat.tsv` | https://planet4589.org/space/gcat/tsv/cat/ |
| `auxcat.tsv` | https://planet4589.org/space/gcat/tsv/cat/ |
| `psatcat.tsv` | https://planet4589.org/space/gcat/tsv/cat/ |
| `launch.tsv` | https://planet4589.org/space/gcat/tsv/launch/ |
| `sites.tsv` | https://planet4589.org/space/gcat/tsv/tables/ |
| `orgs.tsv` | https://planet4589.org/space/gcat/tsv/tables/ |
| `treatyy.pdf` | UNOOSA document A/AC.105/C.2/2026/CRP.9/Rev.1 (Status of Space Treaties, 1 January 2026) |

## Important Notes

- `psatcat.tsv` is required for UN registration documents (CQ9) and satellite categories.
- The treaty PDF is optional because treaty statuses have already been manually reviewed and entered into the notebook.
- Ensure Google Drive is mounted in Google Colab and the notebook points to the correct project directory before execution.
- These input datasets are not stored in the GitHub repository. They are accessed separately through Google Drive or their original sources.

## Dataset Acknowledgement

GCAT: J. McDowell, *General Catalog of Artificial Space Objects*.

https://planet4589.org/space/gcat

Please check the GCAT website for its applicable licence and required citation text.
