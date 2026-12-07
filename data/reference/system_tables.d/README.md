Each plan step that adds a table or a column to the SQL files adds its descriptions here.
Use one file for each step, named `<step-id>.csv`, with the header `table,column,description`.
`scripts/gen_data_dictionary.py` reads `../system_tables.csv` and then all files in this folder.
A final sync step may fold these files into `system_tables.csv`.
