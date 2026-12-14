import pandas as pd


def example_data():
    """Return sample data for demonstrating the processing pipeline."""
    return pd.DataFrame({"x": range(1, 7), "value": [2, 5, 3, 7, 6, 9]})
