import pandas as pd


def load_mot_file_to_df(file_path):
    with open(file_path, 'r') as f:
        lines = f.readlines()

    # Find where the column headers start
    header_line_index = None
    for idx, line in enumerate(lines):
        if line.startswith('time') or line.startswith('time\t'):
            header_line_index = idx
            break

    if header_line_index is None:
        raise ValueError("Could not find column headers in .mot file.")

    df = pd.read_csv(file_path, sep='\t', comment='#',
                     skiprows=header_line_index)
    return df
